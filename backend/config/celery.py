"""
[Celery 앱] 10회차 비동기 AI 검사

- Worker 실행 : backend/ 에서 `celery -A config worker -l info`
- 설정은 Django settings 에서 CELERY_ 로 시작하는 값을 읽음 (예: CELERY_BROKER_URL)
- 각 앱의 tasks.py 를 자동으로 찾아 등록
"""
import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("config")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
