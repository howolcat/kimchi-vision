from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView   # ← 추가

from . import views

urlpatterns = [
     # 화면
    path("login/", views.login_page, name="login-page"),        # GET 로그인 화면
    path("signup/", views.signup_page, name="signup-page"),     # GET 회원가입 화면
     # API
    path("api/signup/", views.signup_api, name="signup-api"),   # POST 회원가입
    path("api/login/", views.login_api, name="login-api"),      # POST 로그인
    path("api/logout/", views.logout_api, name="logout-api"),   # POST 로그아웃
    path("api/me/", views.me_api, name="me-api"),               # GET  로그인 상태 확인

    # JWT (Simple JWT 가 제공하는 View 를 그대로 연결)                                      ← 추가
    path("api/token/", TokenObtainPairView.as_view(), name="token-api"),                  # POST ID · PW → access · refresh
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token-refresh-api"),     # POST refresh → 새 access
]