# docs — 문서 목차 · 버전

| 항목 | 내용 |
| --- | --- |
| 현재 기준선 | v2.20 (2026-12-16) |
| 규칙 | 기준선 확정 후에는 컬럼을 마음대로 바꾸지 않고, 변경 이유와 영향 범위를 2장 버전 표에 먼저 적습니다. |

---

## 1. 문서 목차

문서는 01 ~ 07 로 나누고, 400줄이 넘으면 폴더로 나눕니다. 파일 이름 · 표 규칙은 07 8-7 · 8-8 에 있습니다.

| 번호 | 문서 | 내용 |
| --- | --- | --- |
| 01 | [기능정의서](01_기능정의서.md) | 기능 ID, 사용자, 판정 규칙, 비기능 요구사항 |
| 02 | [ERD](02_ERD.md) | 테이블 관계, 저장 단위 |
| 03-1 | [테이블명세](03_테이블명세서/03-1_테이블명세.md) | 컬럼 · 자료형 · 제약 조건 |
| 03-2 | [데이터기준](03_테이블명세서/03-2_데이터기준.md) | 검사 흐름, 저장 단위, 판정 기준, 저장 정책 |
| 03-3 | [데이터정의](03_테이블명세서/03-3_데이터정의.md) | 데이터 항목 의미 · 허용값 · NULL |
| 03-4 | [KPI정의](03_테이블명세서/03-4_KPI정의.md) | 통계 계산 규칙 |
| 03-5 | [DataMart설계](03_테이블명세서/03-5_DataMart설계.md) | 검사 마트 |
| 03-6 | [데이터매핑](03_테이블명세서/03-6_데이터매핑.md) | 응답 → 테이블 → 마트 변환 규칙 |
| 04 | [API명세서](04_API명세서.md) | 업무 API, JWT 흐름, FastAPI 내부 API |
| 05 | [화면설계서](05_화면설계서.md) | 화면 요소 · 동작 · 상태별 처리 |
| 06-1 | [기능검증](06_실행검증및연결도/06-1_기능검증.md) | AI 서빙 · JWT · 보안 · 통합 테스트 실행 결과와 증거 사진 |
| 06-2 | [변경검증](06_실행검증및연결도/06-2_변경검증.md) | 회차별 변경 뒤 검증 (8회차 리팩토링, 9회차 PostgreSQL, 10회차 비동기, 11회차 Docker) |
| 06-3 | [기능구현파이프라인](06_실행검증및연결도/06-3_기능구현파이프라인.md) | 기능별 파일 · 함수 연결도 |
| 06-4 | [데이터검증시나리오](06_실행검증및연결도/06-4_데이터검증시나리오.md) | 샘플 데이터로 마트 · KPI · 제약조건 검증 |
| 07 | [공통개발규약](07_공통개발규약.md) | 코드 · 네이밍 · 버전 · AI 서빙 · 리팩토링 · PostgreSQL · 비동기 · 로그 · Docker 규약 |

---

## 2. 버전 표

| 버전 | 변경 내용 | 변경 이유 | 영향 범위 |
| --- | --- | --- | --- |
| v0.1 | Figma에 ERD 초안 작성: User, Device, AI, 추론 시도, 추론 결과, 상세 결과 6개 테이블 | 최초 설계 | ERD |
| v0.2 | 관계선을 테이블(박스) 단위에서 **PK 행 → FK 행** 단위로 변경 | 교수님 피드백: 어떤 컬럼끼리 연결되는지 보여야 함 | ERD |
| v0.3 | Lucidchart로 옮겨 다시 작성. 테이블 성격별 색 구분, crow's foot 표기 | 관계 · 카디널리티를 정확히 표현 | ERD |
| v0.4 | **Lakehouse Raw**(원본), **Inspection Mart**(마트) 테이블 추가. 마트 컬럼에 "← 출처" 표기 | 교수님 피드백: 원본을 모으는 레이크하우스와, 모든 테이블의 필요한 값을 뽑은 마트가 필요 | ERD · 매핑 |
| v0.5 | 점선 관계선을 모두 실선으로 통일 | 표기 통일 | ERD |
| v0.6 | Lakehouse 단순화: `source` → `device_id`(FK)로 대체, `record_type` · `schema_version` · `partition_date` 삭제 | 우리 프로젝트에서 쓰지 않는 값. 출처는 Device 테이블로 알 수 있음 | ERD |
| v0.7 | NULL 기준 정리: 추론 시도 `device_id` NOT NULL(웹 업로드도 "upload" 디바이스로 등록), Lakehouse `attempt_id` · `device_id` NOT NULL, `file_sha256` char(64) NOT NULL, 추론 결과 `confidence` NULL 허용, 마트 `built_at` 삭제, 마트 `requested_at` date → datetime | 현재 흐름에서 NULL이 생길 수 없는 컬럼은 NOT NULL로. 이물 0개일 때는 최고 확신도가 없으므로 NULL. 마트 생성 시각은 배치(ETL)를 쓰지 않아 불필요 | ERD · 테이블명세서 |
| v0.8 | Lakehouse `device_id` · `created_at` 삭제, `attempt_id` 를 FK + UK(1:1)로 변경, `raw_payload` = 업로드 요청 정보로 정의, PK 이름을 `ID` 로 통일 | 업로드 1번에 이미지 1장. 디바이스 · 시각은 추론 시도를 거쳐 알 수 있어 중복 | ERD · 데이터정의서 |
| v0.9 | **앱 분리**: `mainpage` · `kimchi` 삭제, `inspections`(검사 화면 · 추론 API · 검사 기록) · `dashboard`(원본 · 마트 · 통계) 신규, `ai_gateway` 는 FastAPI 호출(`services.py`)만 남김. 추론 API 주소 `/ai_gateway/api/inference/` → `/inspections/api/inference/` | 교수님 피드백: 앱을 역할별로 먼저 나누고, 모델은 그 앱이 쓰는 곳에 둔다. `mainpage` 는 모델 없이 화면 1개뿐, `kimchi` 는 비어 있고 루트 `AI/` 와 이름이 겹침 | 앱 구조 · URL · JS · 템플릿 |
| v1.0 | **Django 모델 구현 (기준선 확정)**: `inspections` 에 모델 5개(Device · AIModel · InferenceAttempt · InferenceResult · DetectionBox), `dashboard` 에 모델 2개(LakehouseRaw · InspectionMart), User `created_at` 삭제, CHECK 제약 · 인덱스 추가, `status` = SUCCESS / FAILED, `requested_at` = 요청 받은 시각 | ERD → ORM 구현. User의 `created_at` 은 `date_joined` 와 중복. `choices` 만으로는 DB가 값을 막지 않음 | models.py · Migration · 테이블명세서 |
| v1.1 | **검사 기록 저장 연결** (F-07 · F-08): 추론 1회마다 시도 · 원본 · 결과 · 박스 · 마트 저장(`record_inference()`), 원본은 `media/raw/YYYY/MM/DD/<SHA-256>.<확장자>` 로 저장(같은 사진 1개), 응답에 `attempt_id` 추가, 설정 `AI_MODEL_KEY` · `UPLOAD_DEVICE_CODE` · `MEDIA_*` 추가 | 실패도 기록해야 실패율을 계산할 수 있음. 파일명이 겹치거나 같은 사진이 중복 저장되지 않게 해시 이름 사용 | inspections · dashboard services · settings · 09 · 12 |
| v1.2 | **내 검사 이력 · 원본 사진 · 박스** (F-09 · F-10): 목록 · 상세 · 사진 API, 본인 기록만(남의 번호는 404), 사진은 `/media/` 공개 없이 API(`FileResponse`)로만, 박스는 사진 위 % 위치로 그림, 사진 칸 16:9 | NDA 사진을 공개 주소로 노출하지 않기 위해. 403 대신 404로 기록 존재 여부도 숨김 | inspections API · history.js · boxes.js · 05 |
| v1.3 | **관리자 통계** (F-13 ~ F-15): 요약 4개 · 일별 · 이물 종류별, 분모 0이면 N/A. 장치 · 모델 · 회원별은 화면에서 제외 | 장치 · 모델이 각 1개라 의미 없음. 마트에 값은 있어 필요하면 바로 집계 가능 | dashboard · 10 |
| v1.4 | 관리자 화면 등록을 모두 `accounts/admin.py` 로 통합, 다른 앱 admin.py 는 비움 | 교수님 지침 | admin |
| v1.5 | **JWT 인증** (STEP 04 ~ 10): Simple JWT 토큰 발급 · 재발급 API, `JWTAuthentication` 만 사용(세션 인증 제거, `/admin/` 은 세션 유지), 로그인 · 회원가입 · 검사 화면 분리(`/` → 로그인), 요청마다 Bearer 자동 첨부, 401이면 1번 재발급 후 재요청, 관리자 통계는 JWT + `IsAdminUser`, 로그아웃은 토큰 삭제 | 교과 5 · 6회차 회원가입 · JWT 가이드. 화면 제어와 API 권한을 분리 | accounts · settings · 모든 JS · 템플릿 · 04 · 05 |
| v1.6 | **보안 보완**: 파일명 XSS 방지(`escapeHtml()`), 검사 기록 4개 테이블 관리자 보기 전용(`ReadOnlyAdmin`), 이력 상세는 마지막으로 누른 줄만 표시 | 토큰을 localStorage 에 두므로 XSS 위험. 기록을 손으로 고치면 원본 · 마트 · 통계가 어긋남 | api.js · history.js · inference.js · admin · 06 |
| v1.7 | **JS 정리**: 세션 시절 CSRF 쿠키 · 헤더 코드, 로그인 전 화면 분기 삭제, 사진 가장자리 이름표가 잘리지 않게 수정 | JWT 헤더 방식은 CSRF 토큰 불필요 (미들웨어는 `/admin/` 때문에 유지) | static/js · views · 07 |
| v1.8 | **AI 서빙 보완** (7회차): OK/NG 판정을 FastAPI → Django(`ai_gateway`)로 이동, `NOT_DEFECT_CLASSES` 를 Django 설정으로 이동, FastAPI 응답 검증(잘못된 응답도 FAILED), 업로드 원본을 다시 압축하지 않고 그대로 전송, 정상일 때 화면 신뢰도 `-` | 7회차 규약: FastAPI는 추론만, 업무 판정은 Django. 다시 압축하면 교과 8 입력과 달라지고 10MB 경계를 넘을 수 있음 | ai-server · ai_gateway · views · settings · 01 · 04 · 08 · 09 · 12 |
| v1.9 | **폴더 구조** (7회차): `AI` → `ai-server`, `kimchi` → `AI`, `DRF` → `backend`, 모델은 `ai-server/models/final_best.pt`, `requirements.txt` 를 `uv.lock` 기준으로 생성 (backend 쪽은 JWT 패키지가 빠져 있던 것 보완) | 7회차 가이드 구조. 학습(`AI/`)과 서빙(`ai-server/`) 분리 | 폴더 · config.py · README |
| **v2.0** | **문서 체계 (기준선)**: 7회차 문서 번호로 변경(01 ~ 07 가이드 문서 + 08 ~ 14 데이터 문서), README · 04 API명세서 · 06 실행검증및연결도 · 07 공통개발규약 신규, 05 화면설계서를 화면별 6단계 양식으로 재작성, 남아 있던 세션 로그인 코드(`login_api` · `logout_api` · `LoginSerializer`) 삭제 | 7회차 산출물 기준(기존 문서 보완, 새 독립 문서 최소화). 문서와 코드가 다른 곳을 맞춤 | docs 전체 · accounts |
| v2.1 | **정리**: 문서와 코드가 다른 곳 수정(`last_login` 은 JWT 로그인에서 갱신 안 됨, OK 판정 · NULL 기준, `TruncDate` 시간대, 코드 주석의 옛 문서 번호), 문서 사이 중복을 한 곳(01 4장 판정 규칙 · 05 화면 목록 · 04 AI-02 · 13)으로 모음, 13 검증 코드를 문서 안에 넣음, 교과 8 저장소에 섞였던 다른 프로젝트 파일(`AI/reports` · `AI/assets` · `AI/README.en.md`) 삭제 · `AI/README.md` 복원, uv 예제 코드(`src/`) 삭제 · 패키지 이름 `kimchi-backend` · `kimchi-ai-server`, 작업공간 파일 이름 `kimchi-vision.code-workspace` | 감사에서 발견. 같은 내용이 여러 문서에 있으면 하나만 고쳐져 어긋남 | docs · AI · pyproject · uv.lock · 주석 |
| v2.2 | **비밀 키 분리**: `SECRET_KEY` 를 코드에서 빼고 `backend/.env` 의 `DJANGO_SECRET_KEY` 로 읽음(`python-dotenv`), 없으면 실행 시 바로 안내 오류, `.env.example` 추가, 키 새로 발급 | 공개 저장소에 키가 올라가 있었음. 이 키로 JWT 를 서명하므로 공개되면 토큰 위조 가능. 키가 바뀌어 기존 토큰은 무효 → 다시 로그인 | settings · pyproject · README · 07 |
| v2.3 | **값 불일치 수정**: 화면 추론 요청 시간 제한 10초 → 35초 (Django 가 AI 서버를 30초 기다리므로 그보다 길게), FastAPI 응답의 `model_name` 이 `AI_MODEL_KEY` 와 다르면 실패 처리 | 10초를 넘으면 화면은 실패인데 서버는 SUCCESS 로 저장될 수 있었음. 문서(09 · 12)는 모델 이름을 확인한다고 했지만 코드는 확인하지 않아, 모델을 바꿔도 기록은 예전 모델로 남을 수 있었음 | inference.js · ai_gateway · 04 · 05 · 06 · 09 · 12 |
| v2.4 | **8회차 시작 (리팩토링 전 기준선)**: 자동 테스트 11개(`accounts` · `inspections` 의 `tests.py`), 07 10장 코드 리뷰 · 리팩토링 규칙, 06 1-7 기준선, README 테스트 실행 방법 | PostgreSQL 전환 전 리뷰 · 수정 뒤에 같은 기준으로 다시 확인하기 위해. 테스트가 0개면 검증이 끝난 게 아님 (8회차 가이드) | tests.py · 06 · 07 · README |
| v2.5 | **8회차 리뷰 5-1 (models)**: 안 쓰는 컬럼 5개 삭제 — AI 모델 `imgsz` · `conf`(+ CHECK `aimodel_conf_0_1`), 검사 마트 `device_type` · `conf_threshold` · `top_label` (migration `0002_remove_unused_columns` 2개). `file_sha256` 인덱스는 유지하고 03 의 목적 문장만 고침. 마트 주석 수정 | 추론 설정은 `ai-server/app/config.py` 값만 쓰여서 DB 값이 오해를 만듦. 나머지는 저장만 하고 읽는 곳이 없음. 기존 데이터가 있는 DB 에 적용해도 건수 · KPI 그대로 | models · admin · build_mart · 01 · 02 · 03 · 05 · 08 · 09 · 11 · 12 · 13 · README |
| v2.6 | **8회차 리뷰 5-2 · 5-3 (serializers · views)**: DRF 기본 권한 `AllowAny` → `IsAuthenticated`, 원본 사진 파일이 없으면 404, 테스트 1개 추가(12개). serializers 는 수정 없음 (아이디 글자 규칙은 지금 기준 유지) | 권한을 깜빡한 새 API 가 열리지 않게. 없는 파일은 500 이 아니라 404. 쿼리 수는 측정해 보니 N+1 없음 | settings · inspections/views · tests · 04 · 06 · 07 · README |
| v2.7 | **8회차 리뷰 5-4 (services)**: AI 응답 확신도 0~1 검사(밖이면 503 + FAILED), 기준 정보 찾기를 사진 저장보다 앞으로, data migration `0003_seed_upload_device_and_model` 로 upload 장치 · AI 모델 자동 등록, README 등록 단계 삭제, 테스트 14개 | 범위 밖 값이 500 · 기록 없음으로 끝나 F-06 과 달랐음. 기준 정보가 없으면 주인 없는 사진 파일이 남았음. PostgreSQL 등 새 DB 에서 `migrate` 만으로 바로 검사 가능 | ai_gateway · inspections/services · migrations · tests · 03 · 04 · 06 · 07 · 09 · 13 · README |
| v2.8 | **8회차 리뷰 5-5 (FastAPI)**: 추론 잠금(`predict_lock`)으로 동시 요청에도 모델을 한 번에 하나씩 사용, 04 6-2 에 `iou = 0.7` 명시 | 동기 엔드포인트는 요청마다 스레드가 달라 모델을 동시에 쓸 수 있음. iou 는 기본값이라 표에서 빠져 있었음 | ai-server/app/model.py · 04 · 06 |
| v2.9 | **8회차 리뷰 5-6 (HTML · JS)**: 서버 오류 HTML 을 화면에 넣지 않음, 박스를 확신도 낮은 것부터 그림 + 마우스 올리면 맨 위, 클래스별 박스 색, 교과 8 결과와 비교 성공 기록 | 500 이면 서버 오류 페이지가 화면 안에서 그려졌음. 낮은 확신도 이름표가 높은 것을 가렸음. 박스가 모두 빨강이라 구분이 어려웠음 | api.js · boxes.js · style.css · 05 · 06 |
| v2.10 | **8회차 리뷰 5-7 (PostgreSQL 호환성)**: 이물 종류 통계 정렬에 이름순 추가, 지금 SQLite 데이터 점검(글자 수 · FK · 무결성) 문제 없음 | 개수가 같을 때 순서가 DB 마다 달라지지 않게. SQLite 는 글자 수 제한을 검사하지 않아 옮기기 전 확인 필요 | dashboard/services · 05 · 06 |
| v2.11 | **이름 규칙 (강사 피드백, 07 8장)**: 앱 약어 `acc` · `insp` · `dash` · `aig` · `com` 을 URL(`/accounts/` → `/acc/`, `/inspections/` → `/insp/`, `/dashboard/` → `/dash/`) · URL 이름(kebab → `약어_낱말_api`) · View · Serializer · Service · Admin · 예외 · 모델(`Device` → `InspDevice` 등 7개) · JS 함수(camelCase → `약어_동사_낱말`, 버튼 처리 함수에도 이름) · 테이블(`inspections_inferenceattempt` → `insp_inference_attempt` 등 8개)에 적용. migration 3개 (`RenameModel` · `AlterModelTable`) | 이름만 보고 앱 · 파이프라인을 알 수 있게. 데이터가 있는 DB 에 적용해도 건수 · KPI · 예전 회원 로그인 그대로, FK 점검 문제 없음. 브라우저로 가입 → 로그인 → 추론 → 이력 → 통계 → 로그아웃 확인. 화면 캡처의 주소창은 예전 주소 | backend 전체 · migrations · 문서 01 ~ 13 · README |
| v2.12 | **8회차 회귀 검증 · 전환 준비**: 06 1-9 수정 전 · 후 검증 11개 항목, 1-10 PostgreSQL 전환 준비 체크리스트, 기존 데이터는 옮기지 않고 새로 시작(A)으로 결정 | 리뷰 수정과 이름 변경 뒤에도 기존 기능이 같은지 확인하고 8회차로 넘어가기 위해 | 06 |
| v2.13 | **9회차 PostgreSQL 전환**: 운영 DB 를 SQLite → PostgreSQL 18 (WSL Ubuntu 26.04), 드라이버 psycopg 3.3.10, `DATABASES` 를 `.env` 의 `DB_*` 로 읽음, 전용 계정 `kimchi_user` (주인 + `CREATEDB`), 기존 데이터는 옮기지 않고 새로 시작(A). 07 11장 · README 설치 순서 · 06 1-11 검증 01 ~ 08 | 9회차 수업 범위. ORM 만 써서 views · services · JS · FastAPI 는 바꾸지 않음. models · migrations 도 그대로 (새 migration 없음) | settings · pyproject · uv.lock · requirements · .env.example · README · 01 · 03 · 06 · 07 · 11 · 13 |
| v2.14 | **문서 구조 정리**: 문서를 01 ~ 07 로 묶음. 03 + 08 ~ 12 → `03_테이블명세서/` (03-1 ~ 03-6), 06 + 13 → `06_실행검증및연결도/` (06-1 기능검증 · 06-2 변경검증 · 06-3 기능구현파이프라인 · 06-4 데이터검증시나리오), 14 → 이 문서 (목차 + 버전 표). 문서 번호 참조 · 사진 경로를 새 위치로 | 강사님 피드백: 문서는 01 ~ 07, 400줄이 넘으면 폴더로 나눔. 06 은 바뀌지 않는 기능 검증과 회차마다 쌓이는 변경 검증을 나눔 | README · docs 전체 · 코드 주석 (문서 번호만) |
| v2.15 | **API ID 규칙**: `API-xx` · `AI-xx` → `API-장-번호` 하나로 (업무 API `API-4-01` ~ `4-09`, FastAPI 내부 `API-6-01` · `6-02`). 04 3장 목록에 화면 열 추가, ID 를 상세 설명으로 가는 링크로. 07 8-5 규칙 수정 | 강사님 피드백: API ID 만 보고 상세 위치(장)를 알 수 있게, 목록에서 상세로 바로 이동 | 01 · 04 · 05 · 07 · 03-6 · 06-2 · 테스트 주석 |
| v2.16 | **강사님 메모 반영**: 기능 ID `F-xx` → `F-장-번호` (`F-3-01` ~ `F-3-17`, 01 3장 표에 앵커). 04 API 목록 열 순서를 API ID → 화면 → 기능 ID 로, 기능 ID 도 01 로 가는 링크. 05 화면마다 요소 명세 표에 기능 ID 열. 01 화면 목록 맨 앞에 화면 ID. 07 8-7 문서 파일 이름 · 8-8 표 규칙 추가 | 강사님 메모: 화면 구성도 표에 기능 ID, MD 파일명 · 표 규칙을 공통 개발 규약에 명시, API 목록 예시 순서 | 01 · 04 · 05 · 07 · 06-2 · 06-3 · 코드 주석 |
| v2.17 | **PostgreSQL 백업 · 복구**: README 5장에 `pg_dump -Fc` 백업 · `pg_restore` 복구 추가. 07 10-2 ① 리팩토링 전 백업을 `db.sqlite3` → `pg_dump` 로 | 9회차 이후 남아 있던 SQLite 기준 절차. 10회차 작업 전 정상 상태 보존 (10회차 가이드 3-1 · 5-3) | README · 07 |
| v2.18 | **10회차 비동기 AI 검사**: Redis 8.0 · Celery 5.7, 접수 API(202) + Worker Task, 상태 `QUEUED` · `RUNNING` 추가 · `started_at` · `finished_at` (migration 0005), 화면은 상태 조회(0.3초 뒤, 그다음 1초마다). `key=value` 로그 · `job_id` 추적 (07 12장). 5-3 리뷰: 동기 API 삭제(태그 `sync-api-last`) · 비동기 접수가 API-4-05 를 이어받음, 테스트 18개, Worker 동시 2개, 이력에 처리 중 표시. 06-2 3장 검증 · 측정 | 10회차 수업 범위. 추론 동안 요청이 기다리지 않게. 첫 응답 187 → 26 ms, 결과 표시 388 ms (추론 시간은 같음) | inspections (views · tasks · services · tests) · config · static/js · requirements · README · 01 · 02 · 03-1 · 03-2 · 03-3 · 03-6 · 04 · 05 · 06-1 · 06-2 · 06-3 · 06-4 · 07 |
| v2.19 | **11회차 Docker 실행 환경**: Dockerfile 2개(`backend` Django · Worker 공용, `ai-server`) · `.dockerignore` 2개 · `compose.yaml` (컨테이너 5개, `postgres:18` · `redis:8.0`), `AI_SERVER_URL` 환경변수, `backend/.env` 를 그대로 쓰고 주소만 덮어씀(+ `POSTGRES_PASSWORD`), 포트 8000 · 5433, 모델 읽기 전용 · media 공유 볼륨, PC DB 를 `pg_dump` → `pg_restore` 로 이어 씀. 06-2 4장 · 06-3 5장 · 07 13장 · README 6 | 11회차 수업 범위. 같은 기능을 어디서나 같은 환경으로 실행하고 다음 회차(모니터링 · 배포)의 바탕으로 | 루트 · backend · ai-server · settings · README · 01 · 04 · 06-2 · 06-3 · 07 |
| v2.20 | **문서 일관성 점검**: 06-2 남은 2칸 채움(테스트 18개 PostgreSQL 통과, 복원 기록 사진 표시), 첫 요청 지연 설명을 "첫 추론 워밍업"으로 바로잡음(모델은 시작 때 로딩), 04 목록 API-4-07 에 F-3-05 · API-6-01 은 직접 확인용 · API-6-02 는 Worker 가 호출, 03-4 · 03-5 · 03-6 에 "처리 중 요청은 마트에 없음" | 코드 · 문서 대조 점검에서 나온 불일치 | 03-4 · 03-5 · 03-6 · 04 · 06-2 |

v2.13 까지의 줄은 그때 문서 번호로 적혀 있습니다. 지금 위치: 03 → 03-1, 08 → 03-2, 09 → 03-3, 10 → 03-4, 11 → 03-5, 12 → 03-6, 06 1-1 ~ 1-6 → 06-1, 06 1-7 ~ 1-10 → 06-2 1-1 ~ 1-4, 06 1-11 → 06-2 2장, 06 2장 → 06-3, 13 → 06-4, 14 → 이 문서.

---

## 3. 다음 변경 후보 (검토 중)

| 후보 | 내용 | 이유 | 영향 범위 |
| --- | --- | --- | --- |
| 정상 김치 데이터 | 이물 없는 김치 사진 수집 → 오검출률 측정 | 학습 데이터 900장에 정상 김치가 0장이라 오검출을 검증할 수 없음 (06-1 기능검증 1-6) | AI · 06-1 |
| 판정 기준 | `green_onion_pepper`(파 · 고추)를 `NOT_DEFECT_CLASSES` 에 넣을지 | 김치 재료일 수 있음. 한 사진에서 18개 검출된 사례 | settings · 03-2 |
| 로그아웃 강화 | Simple JWT refresh 블랙리스트 | 로그아웃 전에 복사된 토큰을 막기 위해 | accounts · settings |
| 일별 마트 | `mart_daily` (날짜별 OK · NG · 실패 건수) 추가 | 지금 마트는 시도 1건당 1줄이라 통계 화면에서 매번 집계 | ERD · 03-5 · 03-6 |
| 판정값 | `UNKNOWN` 추가 여부 | 지금은 AI 호출 실패 · 잘못된 응답을 `FAILED` 로 처리해 판정 불가를 따로 두지 않음 | 03-1 · models (CHECK) · 03-4 |
| 모델 버전 | AI 모델에 `version` 컬럼 추가 | 같은 모델의 재학습 버전을 구분해야 할 때 | ERD · models |
| 마지막 로그인 | Simple JWT `UPDATE_LAST_LOGIN = True` 여부 | 지금은 토큰 로그인에서 `last_login` 이 갱신되지 않아 일반 회원은 NULL. 켜면 로그인마다 DB 쓰기 1번 | settings · 03-1 · 03-3 |
