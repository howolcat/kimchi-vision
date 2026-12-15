# ------------------------------------------------------------
# Backend 이미지 : Django 와 Celery Worker 가 같이 사용 (11회차)
# - 실행 명령만 compose.yaml 에서 다르게 지정
# ------------------------------------------------------------
FROM python:3.12-slim

# 컨테이너 안 작업 폴더 (manage.py 가 있는 곳)
WORKDIR /app

# 라이브러리 먼저 설치 → 소스만 바뀌면 이 단계는 캐시를 재사용해서 빌드가 빠름
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 소스 복사 (.dockerignore 에 적은 .venv · .env · media 등은 빠짐)
COPY . .

EXPOSE 8000

# 기본 실행 = Django (컨테이너 밖에서 접속하려면 0.0.0.0 으로 열어야 함)
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
