from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from dashboard.models import InspectionMart, LakehouseRaw
from inspections.models import AIModel, DetectionBox, Device, InferenceAttempt, InferenceResult

from .models import User


# ==============================
# 관리자 페이지(/admin/) 등록 — 모든 앱의 관리자 화면을 여기서 관리
# ==============================

# ------------------------------
# accounts : 회원 · 관리자 권한(is_staff) 부여
# ------------------------------
admin.site.register(User, UserAdmin)


# ------------------------------
# inspections : 장치 · AI 모델 (기준 정보), 추론 시도 · 결과 · 박스
# ------------------------------
@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ("id", "code", "name", "type", "created_at")


@admin.register(AIModel)
class AIModelAdmin(admin.ModelAdmin):
    list_display = ("id", "model_key", "name", "imgsz", "conf", "created_at")


@admin.register(InferenceAttempt)
class InferenceAttemptAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "device", "ai_model", "file_name", "status", "requested_at")
    list_filter = ("status", "device", "ai_model")


class DetectionBoxInline(admin.TabularInline):
    model = DetectionBox
    extra = 0


@admin.register(InferenceResult)
class InferenceResultAdmin(admin.ModelAdmin):
    list_display = ("id", "attempt", "decision", "confidence", "box_count", "inference_ms")
    list_filter = ("decision",)
    inlines = [DetectionBoxInline]


# ------------------------------
# dashboard : 레이크하우스 원본 · 검사 마트
# ------------------------------
@admin.register(LakehouseRaw)
class LakehouseRawAdmin(admin.ModelAdmin):
    list_display = ("id", "attempt", "object_uri", "file_sha256")


@admin.register(InspectionMart)
class InspectionMartAdmin(admin.ModelAdmin):
    list_display = (
        "id", "attempt", "requested_at", "username", "device_code",
        "model_key", "status", "decision", "box_count", "top_label",
    )
    list_filter = ("status", "decision", "device_code", "model_key")