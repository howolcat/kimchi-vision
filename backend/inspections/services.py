import hashlib
import logging
import time
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import transaction
from django.utils import timezone

from dashboard.models import DashLakehouseRaw
from dashboard.services import dash_build_mart

from .models import InspAIModel, InspDetectionBox, InspDevice, InspInferenceAttempt, InspInferenceResult

logger = logging.getLogger(__name__)


def _insp_save_raw_image(image_file):
    """
    [원본 저장] 업로드 이미지 → media/raw/YYYY/MM/DD/해시.확장자

    - 파일 이름을 해시로 지어서, 이름이 같은 다른 사진이 와도 덮어쓰지 않습니다.
    - 같은 날 똑같은 사진(같은 해시)이 다시 오면 새로 저장하지 않고 기존 파일을 씁니다.

    반환 : (object_uri, file_sha256)
    """

    # 1️⃣ 파일 내용 읽기 (serializer 검사 때 읽은 위치를 처음으로 되돌림)
    image_file.seek(0)
    data = image_file.read()

    # 2️⃣ SHA-256 해시 (16진수 64자)
    file_sha256 = hashlib.sha256(data).hexdigest()

    # 3️⃣ 저장 경로 : raw/2026/12/04/해시.jpg (날짜는 settings.TIME_ZONE 기준)
    ext = Path(image_file.name).suffix.lower() or ".jpg"
    today = timezone.localdate().strftime("%Y/%m/%d")
    path = f"raw/{today}/{file_sha256}{ext}"

    # 4️⃣ MEDIA_ROOT 아래에 저장 (이미 있으면 건너뜀)
    if not default_storage.exists(path):
        default_storage.save(path, ContentFile(data))

    # DB에는 위치만 기록 → media/raw/2026/12/04/해시.jpg
    object_uri = f"media/{path}"
    return object_uri, file_sha256


def insp_create_attempt(user, image_file):
    """
    [접수 저장] 검사 요청 1회 → 원본 파일 · 추론 시도(QUEUED) · 레이크하우스 원본

    - 10회차 비동기 : 이 함수가 끝나면 DB 커밋까지 끝난 상태 → 그다음에 작업 큐에 등록
    - 결과 · 박스 · 마트는 insp_save_result() 가 저장

    반환 : 저장된 추론 시도 (id = 작업 ID)
    """

    # 기준 정보 찾기 (migration 0003 이 만들어 둠). 없으면 파일을 만들기 전에 여기서 멈춤
    device = InspDevice.objects.get(code=settings.UPLOAD_DEVICE_CODE)
    ai_model = InspAIModel.objects.get(model_key=settings.AI_MODEL_KEY)

    # 원본 파일은 DB 묶음 밖에서 먼저 저장 (파일은 transaction 으로 되돌릴 수 없음)
    start = time.perf_counter()   # 로그 : 파일 저장 + DB 저장 시간
    object_uri, file_sha256 = _insp_save_raw_image(image_file)

    with transaction.atomic():
        # 1️⃣ 추론 시도 (접수 상태)
        attempt = InspInferenceAttempt.objects.create(
            user=user,
            device=device,
            ai_model=ai_model,
            file_name=image_file.name,
            status=InspInferenceAttempt.Status.QUEUED,
        )

        # 2️⃣ 레이크하우스 원본 (이미지는 파일, DB에는 위치 · 해시 · 업로드 정보)
        DashLakehouseRaw.objects.create(
            attempt=attempt,
            object_uri=object_uri,
            file_sha256=file_sha256,
            raw_payload={
                "file_name": image_file.name,
                "size": image_file.size,
                "content_type": image_file.content_type,
            },
        )

    logger.info("job_id=%s component=django event=attempt_created status=%s duration_ms=%.1f",
                attempt.id, attempt.status, (time.perf_counter() - start) * 1000)
    return attempt


def insp_save_result(attempt, result=None, error_message=None):
    """
    [완료 저장] 추론 결과 → 결과 · 박스 · 마트 + 상태(SUCCESS / FAILED) · 완료 시간

    - result 가 있으면 성공(SUCCESS), 없으면 실패(FAILED)로 기록
    - result 모양은 ai_gateway.aig_analyze_image() 의 반환값과 같음
    - DB 저장은 한 묶음(transaction)이라 중간에 에러가 나면 전부 취소됩니다.
    - 이미 끝난 시도(SUCCESS · FAILED)면 다시 저장하지 않음 → 같은 작업이 두 번 실행돼도 중복 저장 없음

    반환 : 저장된 추론 시도
    """

    start = time.perf_counter()   # 로그 : DB 저장 시간

    with transaction.atomic():
        # 같은 작업이 동시에 두 번 저장하지 않도록 이 줄을 잠그고 최신 상태를 다시 읽음
        attempt = InspInferenceAttempt.objects.select_for_update().get(pk=attempt.pk)
        if attempt.status in (InspInferenceAttempt.Status.SUCCESS, InspInferenceAttempt.Status.FAILED):
            logger.warning("job_id=%s component=django event=save_skipped status=%s reason=already_finished",
                           attempt.id, attempt.status)
            return attempt

        # 1️⃣ 추론 시도 : 상태 · 실패 이유 · 완료 시간
        attempt.status = InspInferenceAttempt.Status.SUCCESS if result else InspInferenceAttempt.Status.FAILED
        attempt.error_message = error_message
        attempt.finished_at = timezone.now()
        attempt.save(update_fields=["status", "error_message", "finished_at"])

        # 2️⃣ 성공했을 때만 결과 1줄 + 박스 N줄
        if result:
            detections = result["detections"]

            inference_result = InspInferenceResult.objects.create(
                attempt=attempt,
                decision=InspInferenceResult.Decision.NG if result["is_defect"] else InspInferenceResult.Decision.OK,
                # OK 면 ai_gateway 는 0.0 을 주지만, DB 기준은 NULL (03-3 데이터정의)
                confidence=result["confidence"] if result["is_defect"] else None,
                box_count=len(detections),
                inference_ms=result["inference_ms"],
            )

            # bbox [x1, y1, x2, y2] → 칸 4개로 나눠서 한 번에 저장
            InspDetectionBox.objects.bulk_create([
                InspDetectionBox(
                    result=inference_result,
                    label=d["label"],
                    confidence=d["confidence"],
                    x1=d["bbox"][0],
                    y1=d["bbox"][1],
                    x2=d["bbox"][2],
                    y2=d["bbox"][3],
                )
                for d in detections
            ])

        # 3️⃣ 검사 마트 1줄 (시도 · 결과 · 박스 값을 한 줄로 펼침). 끝난 검사만 통계에 들어감
        dash_build_mart(attempt)

    logger.info("job_id=%s component=django event=db_saved status=%s box_count=%s duration_ms=%.1f",
                attempt.id, attempt.status, len(result["detections"]) if result else 0, (time.perf_counter() - start) * 1000)
    return attempt


def insp_record_inference(user, image_file, result=None, error_message=None):
    """
    [검사 기록 저장] 동기 API(insp_inference_api) 용 : 접수 저장 + 완료 저장을 한 번에

    반환 : 저장된 추론 시도
    """
    attempt = insp_create_attempt(user, image_file)
    return insp_save_result(attempt, result=result, error_message=error_message)
