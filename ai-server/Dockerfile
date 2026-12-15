# ------------------------------------------------------------
# AI 이미지 : FastAPI + YOLO 추론 서버 (11회차)
# - CPU 전용 torch (requirements.txt 의 pytorch-cpu 주소에서 설치)
# - 모델 파일(.pt)은 이미지에 넣지 않고 compose.yaml 의 volumes 로 연결 (NDA)
# ------------------------------------------------------------
FROM python:3.12-slim

# OpenCV(ultralytics 가 사용)가 필요로 하는 시스템 라이브러리
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# 컨테이너 안 작업 폴더 (app/ 이 있는 곳)
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

EXPOSE 8001

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
