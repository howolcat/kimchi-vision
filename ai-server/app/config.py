import os
from pathlib import Path


# ------------------------------------------------------------
# 경로
# ai-server/
# ├── app/config.py          ← 여기
# └── models/final_best.pt   ← 교과 8 최종 모델
#                              (AI/detection-model/models/final/ 에서 복사, Git 제외)
# ------------------------------------------------------------
SERVER_DIR = Path(__file__).resolve().parent.parent   # ai-server/

DEFAULT_MODEL_PATH = SERVER_DIR / "models" / "final_best.pt"

# 환경변수 MODEL_PATH 가 있으면 그 경로를 사용 (나중에 k8s 배포할 때 편함)
MODEL_PATH = Path(os.getenv("MODEL_PATH", DEFAULT_MODEL_PATH))

# 화면/응답에 보여줄 모델 이름
MODEL_NAME = "kimchi-yolo11-exp001"

# ------------------------------------------------------------
# 추론 설정 (detection-model README 의 Final Model 기준)
# ------------------------------------------------------------
IMGSZ = 1280   # exp001 은 1280 으로 학습 · 평가했으므로 반드시 같은 값
CONF = 0.25    # 팀 평가 기준 conf

# 업로드 최대 용량 (DRF 와 같은 10MB)
MAX_UPLOAD_BYTES = 10 * 1024 * 1024