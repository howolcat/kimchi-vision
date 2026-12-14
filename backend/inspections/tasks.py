"""
[Celery Task] 10회차 비동기 AI 검사

- Worker 가 Redis 큐에서 꺼내 실행하는 함수
- 큐에는 추론 시도 번호(attempt_id = job_id)만 넣고, 나머지는 Worker 가 DB 에서 직접 읽음
- STEP 02 : 큐 → Worker 실행 확인용. 기록을 읽기만 하고 바꾸지 않음
"""
import logging
import time

from celery import shared_task

from .models import InspInferenceAttempt

logger = logging.getLogger(__name__)


@shared_task(bind=True)
def insp_inference_task(self, attempt_id):
    start = time.perf_counter()
    logger.info("job_id=%s task_id=%s component=worker event=task_started", attempt_id, self.request.id)

    attempt = InspInferenceAttempt.objects.get(id=attempt_id)

    logger.info("job_id=%s task_id=%s component=worker event=task_finished status=%s duration_ms=%.1f",
                attempt_id, self.request.id, attempt.status, (time.perf_counter() - start) * 1000)
