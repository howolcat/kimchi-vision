# Kimchi Vision — 김치 이물 검사 웹 서비스

김치 사진을 올리면 교과 7 · 8에서 학습한 **YOLO11 모델**이 이물(나뭇잎 · 플라스틱 · 벌레 등)을 찾고, Django가 **정상(OK) / 불량(NG)** 을 판정해 기록과 통계로 보여 주는 웹 서비스입니다.

![검사 화면](docs/images/screen_inspection_ng_boxes.png)

> 김치 사진과 모델 가중치는 NDA 자료라 저장소에 포함하지 않습니다. 화면 사진의 김치 이미지는 흐리게 처리했습니다.

---

## 주요 기능

| 기능 | 내용 |
| --- | --- |
| 회원가입 · 로그인 | JWT (access 10분 · refresh 7일), 만료되면 자동 재발급 |
| AI 검사 | 이미지 업로드 → 접수(202) → Celery Worker 가 FastAPI 추론 · Django 판정 · 저장 → 화면이 상태를 조회해 결과 · 검출 박스 표시 (비동기) |
| 검사 기록 | 성공 · 실패 모두 저장 (추론 시도 · 결과 · 박스 · 원본 · 마트) |
| 내 검사 이력 | 본인 기록만 목록 · 상세 · 원본 사진 + 박스 |
| 관리자 통계 | 검사 수 · 불량 판정률 · 작업 실패율 · 평균 추론 시간, 일별 · 이물 종류별 (관리자만) |
| 관리자 화면 | 디바이스 · AI 모델 등록, 검사 기록은 보기 전용 (`/admin/`) |

---

## 시스템 구성

```mermaid
flowchart LR
    A["사용자 화면<br/>HTML · JS"] <-->|"업무 API · JWT<br/>접수 202 · 상태 조회"| B["Django · DRF :8000<br/>인증 · 접수 · 조회"]
    B -->|"작업 번호"| R[("Redis :6379<br/>작업 큐")]
    R --> W["Celery Worker<br/>추론 요청 · OK/NG 판정 · 저장"]
    W <-->|"이미지 · 추론 JSON"| C["FastAPI :8001<br/>모델 로딩 · AI 추론"]
    B <-->|"저장 · 조회"| D[(PostgreSQL 18)]
    W -->|"결과 저장"| D
    E["학습 완료 모델<br/>final_best.pt"] --> C
```

| 서버 | 하는 일 | 하지 않는 일 |
| --- | --- | --- |
| Django (`backend/`) | 화면, 회원 · JWT, 권한, 검사 접수 · 조회, DB 저장 · 조회 | 모델 추론, 추론 기다리기 |
| Celery Worker (`backend/` 같은 코드) | 큐의 작업을 꺼내 FastAPI 호출 · **OK/NG 판정**(`ai_gateway`) · 저장 (동시 2개) | 화면 응답 |
| Redis | AI 검사 작업 번호를 줄 세움 | 데이터 저장 |
| FastAPI (`ai-server/`) | 이미지 검증, 모델 추론, 검출 결과(클래스 · 확신도 · 박스) 반환 | 인증, 판정, DB, 화면 |

브라우저는 FastAPI를 직접 부르지 않습니다. Worker 가 같은 PC 안에서 `127.0.0.1:8001` 로 호출합니다. Docker 로 실행하면 같은 구성이 컨테이너 5개로 돕니다 (06-3 5장).

---

## 폴더 구조

```text
kimchi-vision/
├── AI/                     교과 7 · 8 라벨링 · 학습 코드와 결과 (detection-model, labeling-qa-tool)
├── backend/                Django + DRF
│   ├── accounts/           회원 · JWT · 관리자 화면 등록(admin.py)
│   ├── inspections/        검사 화면 · 추론 접수 API · Worker 작업(tasks.py) · 검사 기록
│   ├── ai_gateway/         FastAPI 호출 · 응답 검증 · OK/NG 판정
│   ├── dashboard/          레이크하우스 원본 · 검사 마트 · 관리자 통계
│   ├── config/             settings · urls · celery
│   ├── templates/  static/
│   ├── pyproject.toml  uv.lock  requirements.txt
│   ├── Dockerfile  .dockerignore
│   └── (.env, media/, .venv/ — Git 제외)
├── ai-server/              FastAPI 추론 서버
│   ├── app/                main.py (health · predict) · model.py · config.py
│   ├── models/             final_best.pt (Git 제외, 아래 "모델 준비")
│   ├── pyproject.toml  uv.lock  requirements.txt
│   └── Dockerfile  .dockerignore
├── compose.yaml            Docker 실행 (컨테이너 5개, 11회차)
├── docs/                   설계 · 검증 문서 (아래 "문서")
└── README.md
```

---

## 실행 환경

| 항목 | 버전 |
| --- | --- |
| OS | Windows + WSL Ubuntu (로컬 개발) |
| Python | **3.12** (`backend/.python-version`, `ai-server/.python-version`) |
| 패키지 관리 | [uv](https://docs.astral.sh/uv/) (`uv.lock`). pip 를 쓸 때는 각 폴더의 `requirements.txt` |
| 주요 라이브러리 | Django 6.1 · DRF 3.18 · Simple JWT 5.5 / FastAPI 0.165 · Ultralytics 8.4 · PyTorch 2.15 (CPU) |
| DB | **PostgreSQL 18** (WSL Ubuntu 26.04 기본 패키지) · 드라이버 psycopg 3.3. Django 6.1 은 PostgreSQL 15 이상이 필요 |
| 작업 큐 | Redis 8.0 · Celery 5.7 (10회차 비동기) |
| Docker (선택) | Docker Desktop 4.97 (Engine 29.9) · Compose v5.6, WSL 연동 (11회차) |

두 서버의 가상환경은 따로 만듭니다.

---

## 모델 준비

모델 파일은 저장소에 없습니다. 교과 8에서 확정한 최종 모델을 복사합니다.

| 항목 | 값 |
| --- | --- |
| 원래 위치 | `AI/detection-model/models/final/final_best.pt` (교과 8 산출물, Git 제외) |
| 서빙 위치 | `ai-server/models/final_best.pt` |
| 모델 | YOLO11 exp001 (`kimchi-yolo11-exp001`), imgsz 1280, conf 0.25 |
| 확인 | SHA-256 앞자리 `029c0e92e594` (`AI/detection-model/reports/final_model_selection.md`) |

```bash
mkdir -p ai-server/models
cp AI/detection-model/models/final/final_best.pt ai-server/models/
sha256sum ai-server/models/final_best.pt      # 029c0e92e594... 로 시작하는지 확인
```

다른 위치의 모델을 쓰려면 환경변수 `MODEL_PATH` 로 경로를 지정합니다.

---

## 설치 · 실행

### 1. PostgreSQL 준비 (처음 한 번)

앱은 전용 계정 `kimchi_user` 로 접속합니다 (`postgres` 슈퍼유저는 쓰지 않음).

```bash
sudo apt update
sudo apt install -y postgresql            # PostgreSQL 18 + 클러스터 18/main
sudo service postgresql start
pg_lsclusters                             # 18  main  5432  online

sudo -u postgres psql                     # 아래 3줄은 psql 안에서 (붙여넣기 대신 직접 입력)
#   CREATE ROLE kimchi_user LOGIN CREATEDB;           -- CREATEDB : 테스트가 test_kimchi_vision 을 만들었다 지움
#   \password kimchi_user                             -- 비밀번호 (기록에 안 남음)
#   CREATE DATABASE kimchi_vision OWNER kimchi_user;
#   \q

psql -h 127.0.0.1 -U kimchi_user -d kimchi_vision -c "select current_user, current_database(), version();"
```

Redis (10회차, AI 검사 작업 큐):

```bash
sudo apt install -y redis-server
sudo service redis-server start
redis-cli ping                            # PONG
```

### 2. 설치 (처음 한 번)

```bash
# AI 서버
cd ai-server
uv sync                                  # 또는 python -m venv .venv && pip install -r requirements.txt

# Django
cd ../backend
uv sync
source .venv/bin/activate
cp .env.example .env                     # 비밀값 파일 만들기
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
                                         # ↑ 나온 키를 .env 의 DJANGO_SECRET_KEY= 뒤에,
                                         #   DB_PASSWORD= 뒤에는 1번에서 정한 비밀번호
python manage.py migrate                 # 테이블 + 기준 정보(upload 장치 · AI 모델) 자동 등록
python manage.py shell -c "from django.db import connection as c; print(c.vendor, c.settings_dict['NAME'])"
                                         # postgresql kimchi_vision 이면 PostgreSQL 에 연결된 것
python manage.py createsuperuser         # 관리자 계정
```

### 3. 실행 (터미널 3개, PostgreSQL · Redis 는 켜져 있어야 함)

```bash
# 터미널 ① AI 서버 (:8001)
cd ai-server
uv run uvicorn app.main:app --port 8001

# 터미널 ② Django (:8000)
cd backend
source .venv/bin/activate
python manage.py runserver

# 터미널 ③ Celery Worker (Redis 큐의 작업을 꺼내 실행, 동시에 2개까지 → AI 추론은 어차피 1건씩이라 충분)
cd backend
source .venv/bin/activate
celery -A config worker -l info --concurrency 2
```

| 주소 | 확인 |
| --- | --- |
| `http://127.0.0.1:8001/health` | `{"status": "ok", ...}` → 모델 로딩 완료 |
| `http://127.0.0.1:8001/docs` | FastAPI 단독 추론 테스트 (Swagger) |
| `http://127.0.0.1:8000/` | 로그인 화면 → 검사 화면 |
| `http://127.0.0.1:8000/admin/` | 관리자 화면 |

AI 서버를 켜지 않고 추론하면 작업이 **실패(FAILED)로 기록**되고 화면에 실패 안내가 나옵니다. Redis 가 꺼져 있으면 접수 단계에서 503 입니다. Worker 가 꺼져 있으면 `QUEUED` 로 기다리다가 Worker 를 켜면 처리됩니다.

### 4. 자동 테스트

```bash
cd backend
python manage.py test        # 18개 · AI 서버 · Redis · Worker 없이 실행 (가짜 AI 응답 · Task 바로 실행 · 임시 폴더)
```

PostgreSQL 에 테스트용 DB `test_kimchi_vision` 을 잠깐 만들었다 지웁니다. 계정에 `CREATEDB` 권한이 없으면 실패합니다.

### 5. 데이터 초기화 · 백업

- 9회차에 SQLite → PostgreSQL 로 바꿀 때 **기존 데이터는 옮기지 않고 새로 시작**했습니다 (실습 · 테스트 데이터). 06-2 변경검증 1-4 · 2장
- 옮기기 전 SQLite DB 와 사진은 Git 밖에 보관합니다: `~/backup/kimchi-날짜-버전/` (`db.sqlite3` · `.env` · `media/`). 검증이 끝나도 지우지 않습니다.
- DB 를 처음부터 다시 만들 때 (데이터가 모두 지워짐): `dropdb -h 127.0.0.1 -U kimchi_user kimchi_vision` → `createdb -h 127.0.0.1 -U kimchi_user kimchi_vision` → `python manage.py migrate` → `createsuperuser`
- 큰 작업 전 백업 (서버를 끈 뒤, `.env` · `media/` 도 같은 폴더에 복사):

  ```bash
  mkdir -p ~/backup/kimchi-날짜-버전
  pg_dump -h 127.0.0.1 -U kimchi_user -Fc kimchi_vision > ~/backup/kimchi-날짜-버전/kimchi_vision.dump
  ```

- 백업으로 되돌릴 때: `dropdb` → `createdb` (위와 같음) → `pg_restore -h 127.0.0.1 -U kimchi_user -d kimchi_vision ~/backup/kimchi-날짜-버전/kimchi_vision.dump`. 백업 안에 테이블 · migration 기록이 들어 있어서 `migrate` 는 하지 않습니다.


### 6. Docker 로 실행 (11회차)

PC 실행(3번)과 같은 기능을 컨테이너 5개로 실행합니다. 둘을 동시에 켜지 않습니다 (8000 포트). 규칙은 07 13장, 검증은 06-2 4장.

```bash
# ① backend/.env 맨 아래에 Docker PostgreSQL 관리자 비밀번호 1줄 (편집기로 직접, 캡처 금지)
#    POSTGRES_PASSWORD=...
docker compose config --quiet             # 출력 없으면 통과
docker compose build                      # kimchi-backend:1.0 · kimchi-ai:1.0

# ② DB · 큐만 먼저 켜고 앱 계정 · DB 만들기 (1번과 같은 SQL, 비밀번호는 .env 의 DB_PASSWORD)
docker compose up -d postgres redis
docker compose exec postgres psql -U postgres
#   CREATE ROLE kimchi_user LOGIN CREATEDB;
#   \password kimchi_user
#   CREATE DATABASE kimchi_vision OWNER kimchi_user;
#   \q

# ③-A 새로 시작
docker compose run --rm django python manage.py migrate
docker compose run --rm django python manage.py createsuperuser
# ③-B PC DB 를 이어 쓰기 (5번의 백업 파일을 Docker DB(5433)에 복원)
pg_restore -h 127.0.0.1 -p 5433 -U kimchi_user -d kimchi_vision ~/backup/kimchi-날짜-버전/kimchi_vision.dump

# ④ 전체 실행 · 확인
docker compose up -d
docker compose ps                         # 5개 Up
docker compose exec django python manage.py migrate --check   # 출력 없으면 정상
docker compose logs -f django worker fastapi | grep "event="  # job_id 로 흐름 보기
```

| 할 일 | 명령 |
| --- | --- |
| 멈춤 · 다시 켜기 (데이터 그대로) | `docker compose stop` · `docker compose start` |
| 코드를 바꾼 뒤 | `docker compose up -d --build django worker` (JS · Python), `fastapi` (AI 서버) |
| DBeaver | `127.0.0.1:5433` · `kimchi_vision` · `kimchi_user` |
| 쓰지 않음 | `docker compose down -v` (DB 볼륨까지 지워짐) |

---

## 문서

전체 목차와 버전 표는 [docs/README](docs/README.md) 에 있습니다. 400줄이 넘는 묶음은 폴더로 나눴습니다.

| 문서 | 내용 |
| --- | --- |
| [01 기능정의서](docs/01_기능정의서.md) | 기능 ID, 사용자, 비기능 요구사항 |
| [02 ERD](docs/02_ERD.md) | 테이블 관계, 저장 단위 |
| [03 테이블명세서](docs/03_테이블명세서/) | 컬럼 · 제약 조건, 데이터 기준 · 정의, KPI, 마트, 매핑 (03-1 ~ 03-6) |
| [04 API명세서](docs/04_API명세서.md) | 업무 API, JWT 흐름, FastAPI 내부 API |
| [05 화면설계서](docs/05_화면설계서.md) | 화면 요소 · 동작 · 상태별 처리 |
| [06 실행검증및연결도](docs/06_실행검증및연결도/) | 기능 검증, 회차별 변경 검증, 기능구현 파이프라인, 데이터 검증 (06-1 ~ 06-4) |
| [07 공통개발규약](docs/07_공통개발규약.md) | 코드 · 네이밍 · 버전 · AI 서빙 · 리팩토링 · PostgreSQL · 비동기 · 로그 · Docker 규약 |

---

## 데이터 · 보안 주의

- `*.pt`, `*.jpg`, `db.sqlite3`, `media/`, `.venv/`, `.env` 는 `.gitignore` 로 제외합니다. Docker 이미지에도 `.dockerignore` 로 넣지 않습니다 (모델 · 사진은 볼륨으로 연결).
- DB 비밀번호는 `backend/.env` 의 `DB_PASSWORD` 로만 둡니다 (변수 이름은 `.env.example`). 생성형 AI · 캡처에 비밀번호를 넣지 않습니다.
- `SECRET_KEY` 는 코드에 두지 않고 `backend/.env` 의 `DJANGO_SECRET_KEY` 로 읽습니다. (JWT 서명 키라 공개되면 토큰을 위조할 수 있음)
- 원본 김치 사진은 `/media/` 로 공개하지 않고, 로그인한 본인만 `/insp/api/attempts/<id>/image/` 로 볼 수 있습니다.
- 커밋 전에 `git status --ignored` 로 모델 · DB · 사진이 무시되고 있는지 확인합니다.
