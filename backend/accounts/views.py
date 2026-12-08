from django.shortcuts import render

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .serializers import SignupSerializer

def login_page(request):
    """
    [로그인 화면]
    GET /accounts/login/

    - 화면만 돌려줌. 로그인은 login.js → POST /accounts/api/token/ (JWT 발급)
    """
    return render(request, "accounts/login.html")


def signup_page(request):
    """
    [회원가입 화면]
    GET /accounts/signup/

    - 화면만 돌려줌. 회원가입은 signup.js → POST /accounts/api/signup/
    """
    return render(request, "accounts/signup.html")

@api_view(["POST"])
@permission_classes([AllowAny])
def signup_api(request):
    """
    [회원가입] 피그마 ③
    POST /accounts/api/signup/

    요청 예시:
    {
        "username": "user01",
        "password": "1234"
    }

    흐름:
    1. ID / PW 검사 (ID 중복이면 400)
    2. 회원 생성
    3. 비밀번호를 뺀 회원 정보 반환
    """

    # 1️⃣ 요청 검사
    serializer = SignupSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    # 2️⃣ 회원 생성
    user = serializer.save()

    # 3️⃣ 응답 (비밀번호는 절대 응답에 넣지 않음)
    return Response(
        {
            "id": user.pk,
            "username": user.username,
            "message": "회원가입이 완료되었습니다.",
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me_api(request):
    """
    [내 정보] JWT 확인용
    GET /accounts/api/me/

    - Authorization: Bearer <access> 가 있어야 함 (없거나 만료 · 위조면 401)
    - request.user : JWTAuthentication 이 토큰을 검증하고 넣어준 회원
    - is_staff : 화면에서 관리자 메뉴를 보여줄지 정할 때 사용
    """
    return Response({
        "id": request.user.id,
        "username": request.user.username,
        "is_staff": request.user.is_staff,
    })