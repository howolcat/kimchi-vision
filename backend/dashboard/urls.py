from django.urls import path

from . import views

urlpatterns = [
    # GET /dash/ → 관리자 통계 화면
    path("", views.dash_page, name="dash_page"),
    # GET /dash/api/stats/ → 통계 숫자
    path("api/stats/", views.dash_stats_api, name="dash_stats_api"),
]