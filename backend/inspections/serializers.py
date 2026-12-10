from rest_framework import serializers
from .models import InspDetectionBox, InspInferenceAttempt, InspInferenceResult

# 업로드 최대 용량 (10MB)
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


class InspInferenceSerializer(serializers.Serializer):
    """
    AI 추론 요청 형식

    - image : 이미지 파일 (필수)
      → ImageField 가 Pillow 로 실제로 열어서 이미지가 맞는지 검사
    """

    image = serializers.ImageField()

    def validate_image(self, value):
        """
        용량 검사
        """
        if value.size > MAX_UPLOAD_BYTES:
            raise serializers.ValidationError("이미지는 10MB 이하만 올릴 수 있습니다.")

        return value


class InspDetectionBoxSerializer(serializers.ModelSerializer):
    """
    상세 결과(박스) 1개
    """

    class Meta:
        model = InspDetectionBox
        fields = ["label", "confidence", "x1", "y1", "x2", "y2"]


class InspInferenceResultSerializer(serializers.ModelSerializer):
    """
    추론 결과 1건 + 딸린 박스 목록
    - boxes : InspInferenceResult 의 related_name="boxes" 로 박스들을 가져옴 (중첩 Serializer)
    """

    boxes = InspDetectionBoxSerializer(many=True, read_only=True)

    class Meta:
        model = InspInferenceResult
        fields = ["decision", "confidence", "inference_ms", "boxes"]


class InspAttemptListSerializer(serializers.ModelSerializer):
    """
    검사 목록의 한 줄
    - decision, box_count 는 추론 결과에서 꺼냄
    - 실패한 시도는 결과가 없으므로 null
    """

    decision = serializers.CharField(source="result.decision", default=None, read_only=True)
    box_count = serializers.IntegerField(source="result.box_count", default=None, read_only=True)

    class Meta:
        model = InspInferenceAttempt
        fields = ["id", "requested_at", "file_name", "status", "decision", "box_count"]


class InspAttemptDetailSerializer(serializers.ModelSerializer):
    """
    검사 1건 상세
    - result : 추론 결과 + 박스 (실패한 시도는 null)
    """

    result = InspInferenceResultSerializer(read_only=True)

    class Meta:
        model = InspInferenceAttempt
        fields = ["id", "requested_at", "file_name", "status", "result"]