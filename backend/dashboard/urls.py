from django.urls import path

from . import views

urlpatterns = [
    # GET /dashboard/ → 관리자 통계 화면
    path("", views.dashboard_page, name="dashboard-page"),
    # GET /dashboard/api/stats/ → 통계 숫자
    path("api/stats/", views.stats_api, name="stats-api"),
]