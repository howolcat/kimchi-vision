from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path('', RedirectView.as_view(pattern_name='login-page', permanent=False)),
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),               # 회원가입 / 로그인
    path('inspections/', include('inspections.urls')),         # 검사 API
    path('dashboard/', include('dashboard.urls')),             # 관리자 통계
]