from django.db import models

from inspections.models import InspInferenceAttempt


# ─────────────────────────────────────────────
# 데이터 레이어 (원본 · 마트)
# - 검사 기록(inspections)의 추론 시도 1건에 1:1 로 붙습니다.
# ─────────────────────────────────────────────
class DashLakehouseRaw(models.Model):
    """
    [레이크하우스 원본] 업로드된 원본 1장당 1줄
    - 이미지 자체는 파일로 두고, DB에는 위치(object_uri)만 저장합니다.
    - raw_payload : 업로드 요청 정보(파일명, 크기, 형식 등) 그대로
    """

    attempt = models.OneToOneField(
        InspInferenceAttempt,
        on_delete=models.CASCADE,
        related_name="raw",
        verbose_name="추론 시도",
    )
    object_uri = models.CharField("원본 저장 위치", max_length=500)
    file_sha256 = models.CharField("원본 해시", max_length=64, db_index=True)
    raw_payload = models.JSONField("업로드 요청 정보")

    class Meta:
        verbose_name = "레이크하우스 원본"
        verbose_name_plural = "레이크하우스 원본"
        db_table = "dash_lakehouse_raw"

    attempt_id: int  # attempt 의 실제 컬럼 (Django 가 자동 생성, 편집기 타입 표시용)

    def __str__(self):
        return f"원본 #{self.pk} (시도 #{self.attempt_id})"


class DashInspectionMart(models.Model):
    """
    [검사 마트] 검사 요청 1회당 1줄 (실패 포함)
    - 통계 화면용으로 여러 테이블 값을 한 줄에 펼쳐 둔 테이블
    - 결과 쪽 컬럼은 실패하면 전부 NULL, max_confidence 는 OK 일 때도 NULL
    """

    attempt = models.OneToOneField(
        InspInferenceAttempt,
        on_delete=models.CASCADE,
        related_name="mart",
        verbose_name="추론 시도",
    )
    requested_at = models.DateTimeField("요청 날짜, 시간", db_index=True)          # ← 추론 시도
    username = models.CharField("요청자 ID", max_length=150)                      # ← User
    device_code = models.CharField("디바이스 코드", max_length=50)                 # ← InspDevice
    model_key = models.CharField("모델 키", max_length=100)                        # ← AI
    status = models.CharField("성공/실패", max_length=10)                          # ← 추론 시도
    error_message = models.TextField("실패 이유", null=True, blank=True)           # ← 추론 시도
    # ← 추론 결과
    decision = models.CharField("판정 (OK/NG)", max_length=2, null=True, blank=True)
    max_confidence = models.FloatField("최고 확신도", null=True, blank=True)
    box_count = models.PositiveIntegerField("박스 개수", null=True, blank=True)
    inference_ms = models.FloatField("추론 걸린 시간 (ms)", null=True, blank=True)
    # ← 상세 결과
    label_counts = models.JSONField("클래스별 개수", null=True, blank=True)

    class Meta:
        verbose_name = "검사 마트"
        verbose_name_plural = "검사 마트"
        db_table = "dash_inspection_mart"
        ordering = ["-requested_at"]

    attempt_id: int  # attempt 의 실제 컬럼 (Django 가 자동 생성, 편집기 타입 표시용)
    
    def __str__(self):
        return f"마트 #{self.pk} (시도 #{self.attempt_id})"