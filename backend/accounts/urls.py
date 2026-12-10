from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from . import views

urlpatterns = [
    # 화면
    path("login/", views.acc_login_page, name="acc_login_page"),        # GET 로그인 화면
    path("signup/", views.acc_signup_page, name="acc_signup_page"),     # GET 회원가입 화면

    # API
    path("api/signup/", views.acc_signup_api, name="acc_signup_api"),   # POST 회원가입
    path("api/me/", views.acc_me_api, name="acc_me_api"),               # GET  내 정보 (JWT 확인)

    # JWT (Simple JWT 가 제공하는 View 를 그대로 연결)
    path("api/token/", TokenObtainPairView.as_view(), name="acc_token_api"),                  # POST ID · PW → access · refresh
    path("api/token/refresh/", TokenRefreshView.as_view(), name="acc_token_refresh_api"),     # POST refresh → 새 access
]