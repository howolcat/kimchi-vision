from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path('', RedirectView.as_view(pattern_name='acc_login_page', permanent=False)),
    path('admin/', admin.site.urls),
    path('acc/', include('accounts.urls')),               # 회원가입 / 로그인
    path('insp/', include('inspections.urls')),         # 검사 API
    path('dash/', include('dashboard.urls')),             # 관리자 통계
]