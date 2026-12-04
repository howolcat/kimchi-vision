from django.urls import path
from . import views

urlpatterns = [
    path('', views.main_page, name='main-page'),   # 메인 화면 (= 검사 화면)
    # POST /inspections/api/inference/ → AI 추론
    path("api/inference/", views.inference_api, name="inference-api"),
]