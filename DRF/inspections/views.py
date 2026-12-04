from django.http import FileResponse
from django.core.files.storage import default_storage
from django.shortcuts import get_object_or_404, render
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from dashboard.models import LakehouseRaw 
from ai_gateway.services import AIServerError, analyze_image, load_image   # AI 서버 호출은 통로(ai_gateway)에 맡김

from .models import InferenceAttempt                          
from .serializers import AttemptDetailSerializer, AttemptListSerializer, InferenceRequestSerializer
from .services import record_inference

@ensure_csrf_cookie
def main_page(request):
    """
    [메인 화면] = 검사 화면 (피그마 Desktop - 1)
    GET /inspections/

    - ensure_csrf_cookie : 화면이 열릴 때 csrftoken 쿠키를 브라우저에 심어줍니다.
    → JS(api.js)가 POST 요청할 때 이 값을 X-CSRFToken 헤더로 보냅니다.
    """
    return render(request, "inspections/main.html")


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def inference_api(request):
    """
    [AI 추론] 피그마 ②
    POST /inspections/api/inference/

    - 로그인 후 사용 가능
    - image : ⑤ 파일 불러오기로 선택한 이미지
    - 실제 추론은 FastAPI AI 서버(AI/, :8001)가 담당 → ai_gateway 를 통해 호출
    """

    # 1️⃣ 요청 검사
    serializer = InferenceRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    image_file = serializer.validated_data["image"]

    # 2️⃣ 이미지 읽기
    image = load_image(image_file)

    # 3️⃣ AI 분석 (ai_gateway → FastAPI 서버)
    # AI 서버가 꺼져 있거나 응답이 없으면 503
    try:
        result = analyze_image(image)
    except AIServerError as error:
        # 실패도 기록 (추론 시도 FAILED + 실패 이유)
        record_inference(request.user, image_file, error_message=str(error))
        return Response(
            {"detail": "AI 서버에 연결할 수 없습니다. 잠시 후 다시 시도해주세요."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    # 4️⃣ 검사 기록 저장 (시도 · 원본 · 결과 · 박스 · 마트)
    attempt = record_inference(request.user, image_file, result=result)

    # 5️⃣ 결과 반환 (attempt_id : 저장된 추론 시도 번호)
    return Response(
        {
            "attempt_id": attempt.id,
            "file_name": image_file.name,
            "width": image.width,
            "height": image.height,
            **result,
        },
        status=status.HTTP_200_OK,
    )

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def attempt_list_api(request):
    """
    [내 검사 목록] F-09
    GET /inspections/api/attempts/

    - 로그인한 사람 본인의 기록만, 최신순(Meta.ordering) 50개
    - select_related("result") : 결과를 JOIN 으로 한 번에 가져옴 (N+1 방지)
    """
    attempts = InferenceAttempt.objects.filter(user=request.user).select_related("result")[:50]
    return Response(AttemptListSerializer(attempts, many=True).data)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def attempt_detail_api(request, attempt_id):
    """
    [검사 상세] F-09
    GET /inspections/api/attempts/<attempt_id>/

    - 본인 기록이 아니면 404 (다른 사람 기록이 있다는 사실도 숨김)
    """
    attempt = get_object_or_404(InferenceAttempt, id=attempt_id, user=request.user)
    return Response(AttemptDetailSerializer(attempt).data)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def attempt_image_api(request, attempt_id):
    """
    [검사 원본 사진] F-10
    GET /inspections/api/attempts/<attempt_id>/image/

    - 본인 기록만 (아니면 404) → 김치 이미지는 NDA 라서 /media/ 를 통째로 열지 않음
    - object_uri "media/raw/..." 에서 "media/" 를 떼면 MEDIA_ROOT 기준 경로
    """
    raw = get_object_or_404(LakehouseRaw, attempt_id=attempt_id, attempt__user=request.user)
    return FileResponse(default_storage.open(raw.object_uri.removeprefix("media/")))