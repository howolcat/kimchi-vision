"""
[이름 규칙 (07 11장)] 모델 이름에 앱 약어 Insp 를 붙이고, 테이블 이름을 insp_낱말 로 바꿈
- RenameModel : 모델(클래스) 이름 변경. 다른 테이블의 FK 도 함께 따라감
- AlterModelTable : 테이블 이름 변경. 데이터는 그대로
"""
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("inspections", "0003_seed_upload_device_and_model"),
        ("dashboard", "0002_remove_unused_columns"),
    ]

    operations = [
        migrations.RenameModel("Device", "InspDevice"),
        migrations.RenameModel("AIModel", "InspAIModel"),
        migrations.RenameModel("InferenceAttempt", "InspInferenceAttempt"),
        migrations.RenameModel("InferenceResult", "InspInferenceResult"),
        migrations.RenameModel("DetectionBox", "InspDetectionBox"),
        migrations.AlterModelTable("InspDevice", "insp_device"),
        migrations.AlterModelTable("InspAIModel", "insp_ai_model"),
        migrations.AlterModelTable("InspInferenceAttempt", "insp_inference_attempt"),
        migrations.AlterModelTable("InspInferenceResult", "insp_inference_result"),
        migrations.AlterModelTable("InspDetectionBox", "insp_detection_box"),
    ]
