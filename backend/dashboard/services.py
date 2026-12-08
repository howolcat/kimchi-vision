from collections import Counter

from django.db.models import Avg, Count, Q
from django.db.models.functions import TruncDate 
from inspections.models import DetectionBox, InferenceAttempt, InferenceResult

from .models import InspectionMart


def build_mart(attempt: InferenceAttempt) -> InspectionMart:
    """
    [마트 만들기] 추론 시도 1건 → 검사 마트 1줄

    - 여러 테이블(추론 시도 · User · Device · AI · 추론 결과 · 상세 결과)의 값을
      한 줄로 펼쳐서 저장합니다.
    - 같은 시도로 다시 부르면 새로 만들지 않고 덮어씁니다. (update_or_create)
    - 실패한 시도는 결과 쪽 컬럼이 전부 NULL 입니다.
    """

    # 추론 결과 (실패한 시도에는 없음)
    result = getattr(attempt, "result", None)

    label_counts = None
    top_label = None
    if result is not None:
        counts = Counter(result.boxes.values_list("label", flat=True))
        label_counts = dict(counts)
        top_label = counts.most_common(1)[0][0] if counts else None  # 박스 0개면 NULL

    mart, _ = InspectionMart.objects.update_or_create(
        attempt=attempt,
        defaults={
            "requested_at": attempt.requested_at,
            "username": attempt.user.username,
            "device_code": attempt.device.code,
            "device_type": attempt.device.type,
            "model_key": attempt.ai_model.model_key,
            "conf_threshold": attempt.ai_model.conf,
            "status": attempt.status,
            "error_message": attempt.error_message,
            "decision": result.decision if result else None,
            "max_confidence": result.confidence if result else None,
            "box_count": result.box_count if result else None,
            "inference_ms": result.inference_ms if result else None,
            "label_counts": label_counts,
            "top_label": top_label,
        },
    )
    return mart

def get_stats():
    """
    [관리자 통계] F-13 ~ F-15 (05 KPI정의서 기준)

    - summary : 전체 검사 수, 불량 판정률, 작업 실패율, 평균 추론 시간
    - daily   : 한국 날짜별 전체 · OK · NG · 실패 (settings.TIME_ZONE = Asia/Seoul)
    - labels  : 이물 종류별 검출 수 (상세 결과를 label 로 GROUP BY)
    - 분모가 0 이면 비율은 None (화면에서 N/A)
    """

    marts = InspectionMart.objects.all()

    # 요약 · 일별에서 똑같이 쓰는 건수 계산
    counts = {
        "total": Count("id"),
        "ok": Count("id", filter=Q(decision=InferenceResult.Decision.OK)),
        "ng": Count("id", filter=Q(decision=InferenceResult.Decision.NG)),
        "failed": Count("id", filter=Q(status=InferenceAttempt.Status.FAILED)),
    }

    # 1️⃣ 요약 (F-14) : SQL 한 번으로 건수 + 평균 (Avg 는 실패 건 NULL 을 자동으로 뺌)
    s = marts.aggregate(**counts, avg_ms=Avg("inference_ms"))
    judged = s["ok"] + s["ng"]      # 불량률 분모 : 판정이 난 건수

    summary = {
        "total": s["total"],
        "ng_rate": round(s["ng"] / judged * 100, 2) if judged else None,
        "fail_rate": round(s["failed"] / s["total"] * 100, 2) if s["total"] else None,
        "avg_inference_ms": round(s["avg_ms"], 1) if s["avg_ms"] is not None else None,
    }

    # 2️⃣ 일별 (F-13) : 날짜로 자르고 → 묶고 → 날짜마다 건수 (최신 날짜 먼저)
    daily = marts.annotate(day=TruncDate("requested_at")).values("day").annotate(**counts).order_by("-day")

    # 3️⃣ 이물 종류별 (F-15) : DB 가 바로 세서 빠름
    labels = DetectionBox.objects.values("label").annotate(count=Count("id")).order_by("-count")

    return {"summary": summary, "daily": list(daily), "labels": list(labels)}