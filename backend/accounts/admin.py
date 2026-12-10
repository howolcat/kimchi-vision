from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from dashboard.models import DashInspectionMart, DashLakehouseRaw
from inspections.models import InspAIModel, InspDetectionBox, InspDevice, InspInferenceAttempt, InspInferenceResult

from .models import User


# ==============================
# 관리자 페이지(/admin/) 등록 — 모든 앱의 관리자 화면을 여기서 관리
# ==============================

# ------------------------------
# accounts : 회원 · 관리자 권한(is_staff) 부여
# ------------------------------
admin.site.register(User, UserAdmin)


# ------------------------------
# 기록 테이블 공통 : 보기만 가능 (추가 · 수정 · 삭제 불가)
# 추론 기록 · 원본 · 마트는 서비스 코드(insp_record_inference, dash_build_mart)가 만든 값이라
# 관리자가 손으로 고치면 원본과 통계가 서로 어긋남
# ------------------------------
class AccReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# ------------------------------
# inspections : 장치 · AI 모델 (기준 정보, 수정 가능), 추론 시도 · 결과 · 박스 (보기 전용)
# ------------------------------
@admin.register(InspDevice)
class AccDeviceAdmin(admin.ModelAdmin):
    list_display = ("id", "code", "name", "type", "created_at")


@admin.register(InspAIModel)
class AccAIModelAdmin(admin.ModelAdmin):
    list_display = ("id", "model_key", "name", "created_at")


@admin.register(InspInferenceAttempt)
class AccInferenceAttemptAdmin(AccReadOnlyAdmin):
    list_display = ("id", "user", "device", "ai_model", "file_name", "status", "requested_at")
    list_filter = ("status", "device", "ai_model")


class AccDetectionBoxInline(admin.TabularInline):
    model = InspDetectionBox
    extra = 0


@admin.register(InspInferenceResult)
class AccInferenceResultAdmin(AccReadOnlyAdmin):
    list_display = ("id", "attempt", "decision", "confidence", "box_count", "inference_ms")
    list_filter = ("decision",)
    inlines = [AccDetectionBoxInline]


# ------------------------------
# dashboard : 레이크하우스 원본 · 검사 마트 (보기 전용)
# ------------------------------
@admin.register(DashLakehouseRaw)
class AccLakehouseRawAdmin(AccReadOnlyAdmin):
    list_display = ("id", "attempt", "object_uri", "file_sha256")


@admin.register(DashInspectionMart)
class AccInspectionMartAdmin(AccReadOnlyAdmin):
    list_display = (
        "id", "attempt", "requested_at", "username", "device_code",
        "model_key", "status", "decision", "box_count",
    )
    list_filter = ("status", "decision", "device_code", "model_key")