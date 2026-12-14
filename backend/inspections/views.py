import logging
import time
import uuid

from django.http import FileResponse, Http404
from django.core.files.storage import default_storage
from django.shortcuts import get_object_or_404, render
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from dashboard.models import DashLakehouseRaw
from ai_gateway.services import AigServerError, aig_analyze_image   # AI 서버 호출 · 판정은 통로(ai_gateway)에 맡김

from .models import InspInferenceAttempt
from .serializers import InspAttemptDetailSerializer, InspAttemptListSerializer, InspInferenceSerializer
from .services import insp_record_inference

logger = logging.getLogger(__name__)

def insp_page(request):
    """
    [메인 화면] = 검사 화면 (피그마 Desktop - 1)
    GET /insp/

    - 화면(HTML)만 돌려줌. 로그인 확인은 auth.js, 데이터 보호는 각 API 권한이 함
    """
    return render(request, "inspections/main.html")


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def insp_inference_api(request):
    """
    [AI 추론] 피그마 ②
    POST /insp/api/inference/

    - 로그인 후 사용 가능
    - image : ⑤ 파일 불러오기로 선택한 이미지
    - 실제 추론은 FastAPI AI 서버(ai-server/, :8001)가 담당 → ai_gateway 를 통해 호출
    """

    # 0️⃣ 로그 : 기록(job_id)이 생기기 전까지는 요청 번호(req_id)로 이 요청을 구분
    req_id = uuid.uuid4().hex[:8]
    start = time.perf_counter()
    logger.info("req_id=%s component=django event=request_received user_id=%s", req_id, request.user.id)

    # 1️⃣ 요청 검사
    serializer = InspInferenceSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    image_file = serializer.validated_data["image"]

    # 2️⃣ AI 분석 (ai_gateway → FastAPI 서버, 원본 파일 그대로 전송)
    # AI 서버가 꺼져 있거나 · 응답이 없거나 · 응답이 잘못되면 503
    try:
        result = aig_analyze_image(image_file, request_id=req_id)
    except AigServerError as error:
        # 실패도 기록 (추론 시도 FAILED + 실패 이유)
        attempt = insp_record_inference(request.user, image_file, error_message=str(error))
        logger.error("job_id=%s req_id=%s component=django event=response_sent status=FAILED http_status=503 duration_ms=%.1f",
                     attempt.id, req_id, (time.perf_counter() - start) * 1000)
        return Response(
            {"detail": "AI 서버에 연결할 수 없습니다. 잠시 후 다시 시도해주세요."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    # 3️⃣ 검사 기록 저장 (시도 · 원본 · 결과 · 박스 · 마트)
    attempt = insp_record_inference(request.user, image_file, result=result)
    logger.info("job_id=%s req_id=%s component=django event=response_sent status=SUCCESS http_status=200 duration_ms=%.1f",
                attempt.id, req_id, (time.perf_counter() - start) * 1000)

    # 4️⃣ 결과 반환 (attempt_id : 저장된 추론 시도 번호, width · height 는 AI 서버가 알려준 원본 크기)
    return Response(
        {
            "attempt_id": attempt.id,
            "file_name": image_file.name,
            **result,
        },
        status=status.HTTP_200_OK,
    )

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def insp_attempt_list_api(request):
    """
    [내 검사 목록] F-3-09
    GET /insp/api/attempts/

    - 로그인한 사람 본인의 기록만, 최신순(Meta.ordering) 50개
    - select_related("result") : 결과를 JOIN 으로 한 번에 가져옴 (N+1 방지)
    """
    attempts = InspInferenceAttempt.objects.filter(user=request.user).select_related("result")[:50]
    return Response(InspAttemptListSerializer(attempts, many=True).data)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def insp_attempt_detail_api(request, attempt_id):
    """
    [검사 상세] F-3-09
    GET /insp/api/attempts/<attempt_id>/

    - 본인 기록이 아니면 404 (다른 사람 기록이 있다는 사실도 숨김)
    """
    attempt = get_object_or_404(InspInferenceAttempt, id=attempt_id, user=request.user)
    return Response(InspAttemptDetailSerializer(attempt).data)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def insp_attempt_image_api(request, attempt_id):
    """
    [검사 원본 사진] F-3-10
    GET /insp/api/attempts/<attempt_id>/image/

    - 본인 기록만 (아니면 404) → 김치 이미지는 NDA 라서 /media/ 를 통째로 열지 않음
    - object_uri "media/raw/..." 에서 "media/" 를 떼면 MEDIA_ROOT 기준 경로
    - 기록은 있는데 파일이 없으면 404 (500 이 아니라 "없음")
    """
    raw = get_object_or_404(DashLakehouseRaw, attempt_id=attempt_id, attempt__user=request.user)
    path = raw.object_uri.removeprefix("media/")
    if not default_storage.exists(path):
        raise Http404
    return FileResponse(default_storage.open(path))