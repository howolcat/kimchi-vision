from django.shortcuts import render
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response

from .services import dash_get_stats


def dash_page(request):
    """
    [관리자 통계 화면] F-3-13 ~ F-3-15
    GET /dash/

    - 화면(HTML)만 돌려줌. 로그인 확인은 auth.js, 관리자 확인은 dash_stats_api(IsAdminUser) 가 함
    - 숫자는 dashboard.js 가 dash_stats_api 에서 불러옴
    """
    return render(request, "dashboard/index.html")


@api_view(["GET"])
@permission_classes([IsAdminUser])
def dash_stats_api(request):
    """
    [관리자 통계 API]
    GET /dash/api/stats/

    - 관리자만 (아니면 403)
    - 계산은 services.dash_get_stats() (03-4 KPI정의 기준)
    """
    return Response(dash_get_stats())