import logging
import time

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


class AigServerError(Exception):
    """
    AI 서버(FastAPI) 호출 실패
    - 서버가 꺼져 있음, 시간 초과, 오류 응답(4xx · 5xx), 형식이 잘못된 응답
    """


def aig_analyze_image(image_file, request_id=None):
    """
    [AI 분석] FastAPI 서버(ai-server/)에 이미지를 보내고, 받은 검출 결과로 OK/NG 를 판정

    입력 : 업로드 파일 (serializer 가 이미지인지 검사한 파일),
           request_id (로그용 요청 번호. FastAPI 에도 X-Request-ID 헤더로 전달 → 같은 번호로 로그 연결)
    출력 :
    {
        "is_defect": bool,
        "detections": [{"label": str, "confidence": float, "bbox": [x1, y1, x2, y2]}],
        "confidence": float,     # 이물 중 가장 높은 신뢰도
        "model_name": str,
        "inference_ms": float,
        "width": int,            # 원본 이미지 크기 (AI 서버가 열어 본 값)
        "height": int,
    }
    """

    # 1️⃣ 원본 파일을 그대로 전송 (다시 압축하지 않음 → 교과 8 추론과 같은 입력)
    # serializer 검사 때 읽은 위치를 처음으로 되돌림
    image_file.seek(0)
    logger.info("req_id=%s component=django event=fastapi_request target=/predict", request_id)
    start = time.perf_counter()
    try:
        response = requests.post(
            f"{settings.AI_SERVER_URL}/predict",
            files={"image": (image_file.name, image_file, image_file.content_type)},
            headers={"X-Request-ID": request_id},
            timeout=settings.AI_SERVER_TIMEOUT,
        )
        response.raise_for_status()
    except requests.RequestException as error:
        # 연결 실패 · 시간 초과 · 오류 응답(4xx · 5xx)
        logger.error("req_id=%s component=django event=fastapi_error duration_ms=%.1f error=%s",
                     request_id, (time.perf_counter() - start) * 1000, error)
        raise AigServerError(str(error)) from error

    logger.info("req_id=%s component=django event=fastapi_response http_status=%s duration_ms=%.1f",
                request_id, response.status_code, (time.perf_counter() - start) * 1000)

    # 2️⃣ 응답 검증 · 변환 (필드가 없거나 모양이 다르면 실패로 처리)
    try:
        data = response.json()
        detections = []
        for d in data["detections"]:
            x1, y1, x2, y2 = d["bbox"]
            confidence = float(d["confidence"])
            if not 0 <= confidence <= 1:            # 범위 밖이면 DB CHECK 에서 500 이 나므로 여기서 실패 처리
                raise ValueError(f"confidence {confidence}")
            detections.append({
                "label": str(d["label"]),
                "confidence": confidence,
                "bbox": [float(x1), float(y1), float(x2), float(y2)],
            })
        model_name = str(data["model_name"])
        inference_ms = float(data["inference_ms"])
        width = int(data["width"])
        height = int(data["height"])
    except (ValueError, KeyError, TypeError) as error:
        raise AigServerError(f"AI 서버 응답 형식이 올바르지 않습니다: {error!r}") from error

    # 기록에는 settings.AI_MODEL_KEY 모델로 저장되므로, 다른 모델이 답했으면 실패로 처리
    if model_name != settings.AI_MODEL_KEY:
        raise AigServerError(f"AI 서버 모델이 설정과 다릅니다: {model_name} (AI_MODEL_KEY = {settings.AI_MODEL_KEY})")

    # 3️⃣ 업무 판정 (OK/NG) : 이물로 볼 검출만 골라서 판정
    defects = [d for d in detections if d["label"] not in settings.NOT_DEFECT_CLASSES]

    return {
        "is_defect": len(defects) > 0,
        "detections": detections,
        "confidence": max((d["confidence"] for d in defects), default=0.0),
        "model_name": model_name,
        "inference_ms": inference_ms,
        "width": width,
        "height": height,
    }
