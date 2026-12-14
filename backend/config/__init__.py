# Django 가 켜질 때 Celery 앱도 함께 불러옴 → views 에서 작업을 큐에 넣을 수 있음
from .celery import app as celery_app

__all__ = ("celery_app",)
