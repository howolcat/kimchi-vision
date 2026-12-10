"""
[이름 규칙 (07 11장)] 모델 이름에 앱 약어 Dash 를 붙이고, 테이블 이름을 dash_낱말 로 바꿈 (데이터는 그대로)
"""
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("dashboard", "0002_remove_unused_columns"),
        ("inspections", "0004_rename_models_and_tables"),
    ]

    operations = [
        migrations.RenameModel("LakehouseRaw", "DashLakehouseRaw"),
        migrations.RenameModel("InspectionMart", "DashInspectionMart"),
        migrations.AlterModelTable("DashLakehouseRaw", "dash_lakehouse_raw"),
        migrations.AlterModelTable("DashInspectionMart", "dash_inspection_mart"),
    ]
