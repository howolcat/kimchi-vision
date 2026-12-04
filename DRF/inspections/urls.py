from django.urls import path
from . import views

urlpatterns = [
    path('', views.main_page, name='main-page'),   # 메인 화면 (= 검사 화면)
    # POST /inspections/api/inference/ → AI 추론
    path("api/inference/", views.inference_api, name="inference-api"),
    # GET /inspections/api/attempts/ → 내 검사 목록
    path("api/attempts/", views.attempt_list_api, name="attempt-list-api"),
    # GET /inspections/api/attempts/<번호>/ → 검사 상세
    path("api/attempts/<int:attempt_id>/", views.attempt_detail_api, name="attempt-detail-api"),
    # GET /inspections/api/attempts/<번호>/ → 검사 상세
    path("api/attempts/<int:attempt_id>/", views.attempt_detail_api, name="attempt-detail-api"),
    # GET /inspections/api/attempts/<번호>/image/ → 검사 원본 사진                       ← 추가
    path("api/attempts/<int:attempt_id>/image/", views.attempt_image_api, name="attempt-image-api")
]