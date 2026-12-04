from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response

from .services import get_stats


@staff_member_required
def dashboard_page(request):
    """
    [관리자 통계 화면] F-13 ~ F-15
    GET /dashboard/

    - 관리자(is_staff)가 아니면 관리자 로그인 화면으로 이동
    - 숫자는 dashboard.js 가 stats_api 에서 불러옴
    """
    return render(request, "dashboard/index.html")


@api_view(["GET"])
@permission_classes([IsAdminUser])
def stats_api(request):
    """
    [관리자 통계 API]
    GET /dashboard/api/stats/

    - 관리자만 (아니면 403)
    - 계산은 services.get_stats() (05 KPI정의서 기준)
    """
    return Response(get_stats())