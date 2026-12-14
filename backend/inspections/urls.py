from django.urls import path
from . import views

urlpatterns = [
    path('', views.insp_page, name='insp_page'),   # 메인 화면 (= 검사 화면)
    # POST /insp/api/inference/ → AI 추론
    path("api/inference/", views.insp_inference_api, name="insp_inference_api"),
    # POST /insp/api/inference/async/ → AI 추론 접수 (10회차 비동기, 202)
    path("api/inference/async/", views.insp_inference_async_api, name="insp_inference_async_api"),
    # GET /insp/api/attempts/ → 내 검사 목록
    path("api/attempts/", views.insp_attempt_list_api, name="insp_attempt_list_api"),
    # GET /insp/api/attempts/<번호>/ → 검사 상세
    path("api/attempts/<int:attempt_id>/", views.insp_attempt_detail_api, name="insp_attempt_detail_api"),
    # GET /insp/api/attempts/<번호>/image/ → 검사 원본 사진
    path("api/attempts/<int:attempt_id>/image/", views.insp_attempt_image_api, name="insp_attempt_image_api")
]