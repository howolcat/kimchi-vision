"""
[Celery Task] 10회차 비동기 AI 검사

- Worker 가 Redis 큐에서 꺼내 실행하는 함수
- 큐에는 추론 시도 번호(attempt_id = job_id)만 넣고, 나머지는 Worker 가 DB · 저장된 원본에서 직접 읽음
- 흐름 : QUEUED → RUNNING → (FastAPI 추론) → SUCCESS / FAILED
- FastAPI 호출 · 판정은 ai_gateway.aig_analyze_image(), 저장은 services.insp_save_result() 를 그대로 사용
"""
import logging
import time

from celery import shared_task
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import UploadedFile
from django.utils import timezone

from ai_gateway.services import AigServerError, aig_analyze_image

from .models import InspInferenceAttempt
from .services import insp_save_result

logger = logging.getLogger(__name__)


@shared_task(bind=True)
def insp_inference_task(self, attempt_id):
    start = time.perf_counter()

    # 1️⃣ QUEUED → RUNNING (조건부 UPDATE 한 번 → 같은 작업이 두 번 와도 한 Worker 만 통과)
    now = timezone.now()
    taken = InspInferenceAttempt.objects.filter(id=attempt_id, status=InspInferenceAttempt.Status.QUEUED).update(
        status=InspInferenceAttempt.Status.RUNNING, started_at=now,
    )
    attempt = InspInferenceAttempt.objects.select_related("raw").get(id=attempt_id)
    if not taken:
        logger.warning("job_id=%s task_id=%s component=worker event=task_skipped status=%s reason=not_queued",
                       attempt_id, self.request.id, attempt.status)
        return

    logger.info("job_id=%s task_id=%s component=worker event=task_started queue_wait_ms=%.1f",
                attempt_id, self.request.id, (now - attempt.requested_at).total_seconds() * 1000)

    # 2️⃣ 접수 때 저장한 원본을 열어 FastAPI 로 추론 (요청 번호 자리에 job_id 를 넘겨 FastAPI 로그와 연결)
    raw = attempt.raw
    try:
        with default_storage.open(raw.object_uri.removeprefix("media/")) as file:
            image_file = UploadedFile(file, name=attempt.file_name, content_type=raw.raw_payload["content_type"])
            result = aig_analyze_image(image_file, request_id=str(attempt_id))
    except (AigServerError, OSError) as error:
        # AI 서버 장애 · 원본 파일 없음 → 실패로 기록 (가짜 OK/NG 를 만들지 않음)
        attempt = insp_save_result(attempt, error_message=str(error))
    else:
        # 3️⃣ 결과 · 박스 · 마트 저장 + SUCCESS
        attempt = insp_save_result(attempt, result=result)

    log = logger.info if attempt.status == InspInferenceAttempt.Status.SUCCESS else logger.error
    log("job_id=%s task_id=%s component=worker event=task_finished status=%s duration_ms=%.1f%s",
        attempt_id, self.request.id, attempt.status, (time.perf_counter() - start) * 1000,
        f" error={attempt.error_message}" if attempt.error_message else "")   # 실패일 때만 error 를 붙임
