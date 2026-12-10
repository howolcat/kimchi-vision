# Kimchi Vision — 김치 이물 검사 웹 서비스

김치 사진을 올리면 교과 7 · 8에서 학습한 **YOLO11 모델**이 이물(나뭇잎 · 플라스틱 · 벌레 등)을 찾고, Django가 **정상(OK) / 불량(NG)** 을 판정해 기록과 통계로 보여 주는 웹 서비스입니다.

![검사 화면](docs/images/screen_inspection_ng_boxes.png)

> 김치 사진과 모델 가중치는 NDA 자료라 저장소에 포함하지 않습니다. 화면 사진의 김치 이미지는 흐리게 처리했습니다.

---

## 주요 기능

| 기능 | 내용 |
| --- | --- |
| 회원가입 · 로그인 | JWT (access 10분 · refresh 7일), 만료되면 자동 재발급 |
| AI 검사 | 이미지 업로드 → FastAPI 추론 → Django 판정 → 결과 · 검출 박스 표시 |
| 검사 기록 | 성공 · 실패 모두 저장 (추론 시도 · 결과 · 박스 · 원본 · 마트) |
| 내 검사 이력 | 본인 기록만 목록 · 상세 · 원본 사진 + 박스 |
| 관리자 통계 | 검사 수 · 불량 판정률 · 작업 실패율 · 평균 추론 시간, 일별 · 이물 종류별 (관리자만) |
| 관리자 화면 | 디바이스 · AI 모델 등록, 검사 기록은 보기 전용 (`/admin/`) |

---

## 시스템 구성

```mermaid
flowchart LR
    A["사용자 화면<br/>HTML · JS"] <-->|"업무 API · JWT"| B["Django · DRF :8000<br/>인증 · OK/NG 판정 · ORM"]
    B <-->|"이미지 · 추론 JSON"| C["FastAPI :8001<br/>모델 로딩 · AI 추론"]
    B <-->|"저장 · 조회"| D[(SQLite)]
    E["학습 완료 모델<br/>final_best.pt"] --> C
```

| 서버 | 하는 일 | 하지 않는 일 |
| --- | --- | --- |
| Django (`backend/`) | 화면, 회원 · JWT, 권한, 검사 요청, **OK/NG 판정**, DB 저장 · 조회 | 모델 추론 |
| FastAPI (`ai-server/`) | 이미지 검증, 모델 추론, 검출 결과(클래스 · 확신도 · 박스) 반환 | 인증, 판정, DB, 화면 |

브라우저는 FastAPI를 직접 부르지 않습니다. Django가 같은 PC 안에서 `127.0.0.1:8001` 로 호출합니다.

---

## 폴더 구조

```text
kimchi-vision/
├── AI/                     교과 7 · 8 라벨링 · 학습 코드와 결과 (detection-model, labeling-qa-tool)
├── backend/                Django + DRF
│   ├── accounts/           회원 · JWT · 관리자 화면 등록(admin.py)
│   ├── inspections/        검사 화면 · 추론 API · 검사 기록
│   ├── ai_gateway/         FastAPI 호출 · 응답 검증 · OK/NG 판정
│   ├── dashboard/          레이크하우스 원본 · 검사 마트 · 관리자 통계
│   ├── config/             settings · urls
│   ├── templates/  static/
│   ├── pyproject.toml  uv.lock  requirements.txt
│   └── (db.sqlite3, media/, .venv/ — Git 제외)
├── ai-server/              FastAPI 추론 서버
│   ├── app/                main.py (health · predict) · model.py · config.py
│   ├── models/             final_best.pt (Git 제외, 아래 "모델 준비")
│   └── pyproject.toml  uv.lock  requirements.txt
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
| DB | SQLite (개발) |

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

### 1. 설치 (처음 한 번)

```bash
# AI 서버
cd ai-server
uv sync                                  # 또는 python -m venv .venv && pip install -r requirements.txt

# Django
cd ../backend
uv sync
source .venv/bin/activate
cp .env.example .env                     # 비밀 키 파일 만들기
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
                                         # ↑ 나온 키를 .env 의 DJANGO_SECRET_KEY= 뒤에 붙여넣기
python manage.py migrate
python manage.py createsuperuser         # 관리자 계정
```

### 2. 기준 정보 등록 (처음 한 번)

검사 기록은 디바이스 `upload` 와 AI 모델 `kimchi-yolo11-exp001` 에 연결됩니다. 관리자 화면(`/admin/`)에서 등록하거나 아래 명령으로 등록합니다.

```bash
python manage.py shell -c "
from inspections.models import Device, AIModel
Device.objects.get_or_create(code='upload', defaults={'name': '웹 업로드', 'type': 'upload'})
AIModel.objects.get_or_create(model_key='kimchi-yolo11-exp001', defaults={'name': 'YOLO11 exp001', 'imgsz': 1280, 'conf': 0.25})
"
```

### 3. 실행 (터미널 2개)

```bash
# 터미널 ① AI 서버 (:8001)
cd ai-server
uv run uvicorn app.main:app --port 8001

# 터미널 ② Django (:8000)
cd backend
source .venv/bin/activate
python manage.py runserver
```

| 주소 | 확인 |
| --- | --- |
| `http://127.0.0.1:8001/health` | `{"status": "ok", ...}` → 모델 로딩 완료 |
| `http://127.0.0.1:8001/docs` | FastAPI 단독 추론 테스트 (Swagger) |
| `http://127.0.0.1:8000/` | 로그인 화면 → 검사 화면 |
| `http://127.0.0.1:8000/admin/` | 관리자 화면 |

AI 서버를 켜지 않고 추론하면 503과 함께 **실패로 기록**됩니다.

### 4. 자동 테스트

```bash
cd backend
python manage.py test        # 11개 · AI 서버 없이 실행 (가짜 AI 응답 · 임시 폴더 사용)
```

---

## 문서

| 문서 | 내용 |
| --- | --- |
| [01 기능정의서](docs/01_기능정의서.md) | 기능 ID, 사용자, 비기능 요구사항 |
| [02 ERD](docs/02_ERD.md) | 테이블 관계, 저장 단위 |
| [03 테이블명세서](docs/03_테이블명세서.md) | 컬럼 · 자료형 · 제약 조건 |
| [04 API명세서](docs/04_API명세서.md) | 업무 API, JWT 흐름, FastAPI 내부 API |
| [05 화면설계서](docs/05_화면설계서.md) | 화면 요소 · 동작 · 상태별 처리 |
| [06 실행검증및연결도](docs/06_실행검증및연결도.md) | 실제 실행 검증 결과 · 증거 사진, 기능구현 파이프라인 |
| [07 공통개발규약](docs/07_공통개발규약.md) | 코드 · 네이밍 · 버전 · AI 서빙 규약 |
| [08 데이터기준정의서](docs/08_데이터기준정의서.md) | 판정 기준, 저장 정책 |
| [09 데이터정의서](docs/09_데이터정의서.md) | 데이터 항목 의미 · 허용값 |
| [10 KPI정의서](docs/10_KPI정의서.md) | 통계 계산 규칙 |
| [11 DataMart설계서](docs/11_DataMart설계서.md) | 검사 마트 |
| [12 데이터매핑정의서](docs/12_데이터매핑정의서.md) | 응답 → 테이블 → 마트 변환 규칙 |
| [13 데이터검증시나리오](docs/13_데이터검증시나리오.md) | 마트 · KPI 정합성 검증 |
| [14 설계변경이력](docs/14_설계변경이력.md) | 변경 내용 · 이유 · 영향 범위 |

---

## 데이터 · 보안 주의

- `*.pt`, `*.jpg`, `db.sqlite3`, `media/`, `.venv/`, `.env` 는 `.gitignore` 로 제외합니다.
- `SECRET_KEY` 는 코드에 두지 않고 `backend/.env` 의 `DJANGO_SECRET_KEY` 로 읽습니다. (JWT 서명 키라 공개되면 토큰을 위조할 수 있음)
- 원본 김치 사진은 `/media/` 로 공개하지 않고, 로그인한 본인만 `/inspections/api/attempts/<id>/image/` 로 볼 수 있습니다.
- 커밋 전에 `git status --ignored` 로 모델 · DB · 사진이 무시되고 있는지 확인합니다.
