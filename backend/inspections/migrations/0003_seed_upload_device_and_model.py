"""
[기준 정보 자동 등록] migrate 할 때 웹 업로드 장치 · AI 모델을 만들어 둠
- 검사 기록은 이 두 줄에 연결되므로(FK, NULL 불가) 없으면 검사할 수 없음
- 이미 있으면 새로 만들지 않음 (get_or_create) → 기존 DB 에 적용해도 중복 없음
- 되돌릴 때는 지우지 않음 (검사 기록이 연결돼 있으면 PROTECT 로 지울 수 없음)
"""
from django.conf import settings
from django.db import migrations


def create_seed(apps, schema_editor):
    Device = apps.get_model("inspections", "Device")
    AIModel = apps.get_model("inspections", "AIModel")
    Device.objects.get_or_create(code=settings.UPLOAD_DEVICE_CODE, defaults={"name": "웹 업로드", "type": "upload"})
    AIModel.objects.get_or_create(model_key=settings.AI_MODEL_KEY, defaults={"name": "YOLO11 exp001"})


class Migration(migrations.Migration):

    dependencies = [
        ("inspections", "0002_remove_unused_columns"),
    ]

    operations = [
        migrations.RunPython(create_seed, migrations.RunPython.noop),
    ]
