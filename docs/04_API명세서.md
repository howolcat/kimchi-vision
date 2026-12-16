# 04. API 명세서

| 항목 | 내용 |
| --- | --- |
| 버전 | v2.20 |
| 작성일 | 2026-12-16 |
| 범위 | 브라우저 → Django(DRF) 업무 API, Django → FastAPI 내부 추론 API |
| 구현 | `backend/accounts`, `backend/inspections`, `backend/dashboard`, `backend/ai_gateway`, `ai-server/app` |

- 기능 ID(F-3-xx)는 01 기능정의서, 화면은 05 화면설계서, 저장 컬럼은 03-1 테이블명세를 봅니다.
- 실제 호출 결과와 증거 사진은 06-1 기능검증 · 06-2 변경검증에 있습니다.

---

## 1. 공통 규칙

| 항목 | 기준 |
| --- | --- |
| 주소 | Django `http://127.0.0.1:8000` · FastAPI `http://127.0.0.1:8001` (같은 PC 안에서만). Docker 에서는 Django 는 같은 주소, FastAPI 는 밖에 열지 않고 Worker 가 `http://fastapi:8001` 로 부름 (`AI_SERVER_URL`) |
| 형식 | 요청 · 응답 모두 JSON. 이미지 업로드만 `multipart/form-data` |
| 인증 | JWT. 요청 헤더에 `Authorization: Bearer <access 토큰>` (`static/js/api.js` 의 요청 인터셉터가 자동으로 붙임) |
| 토큰 유효기간 | access 10분, refresh 7일 (`settings.SIMPLE_JWT`) |
| 시간 | 응답의 시각은 한국시간 ISO 8601 (예: `2026-12-08T12:15:04+09:00`) |
| 에러 형식 | 한 가지 이유면 `{"detail": "..."}`, 입력값 검사 실패면 `{"필드": ["..."]}` |

상태 코드

| 코드 | 의미 | 예 |
| --- | --- | --- |
| 200 | 성공 | 조회 성공 |
| 202 | 접수됨 (처리는 나중에) | AI 추론 접수 |
| 201 | 생성됨 | 회원가입 |
| 400 | 입력값이 잘못됨 | 아이디 중복, 이미지가 아닌 파일, 10MB 초과 |
| 401 | **누구인지 모름** (토큰 없음 · 만료 · 위조, 비밀번호 틀림) | 로그인이 필요함 |
| 403 | **누구인지는 알지만 권한 없음** | 일반 회원이 관리자 통계 요청 |
| 404 | 없음 (남의 기록도 "없음"으로 응답) | 다른 회원의 검사 번호 |
| 415 | 지원하지 않는 형식 | 추론 API에 JSON 으로 요청 |
| 503 | 작업 큐 문제 | AI 추론 접수 때 Redis 꺼짐 |

---

## 2. 화면 주소 (HTML)

화면 주소 · 접근 권한 · 요소는 05 화면설계서의 화면 목록(SCR-001 ~ 005)에 있습니다. 화면은 HTML만 돌려주고, 로그인 확인은 화면의 JS(`auth.js`)가, 데이터 보호는 아래 API의 권한이 합니다.

---

## 3. API 목록

| API ID | 화면 | 기능 ID | Method | 주소 | 권한 | 설명 |
| --- | --- | --- | --- | --- | --- | --- |
| [API-4-01](#api-4-01) | SCR-002 | [F-3-01](01_기능정의서.md#f-3-01) | POST | `/acc/api/signup/` | 누구나 | 회원가입 |
| [API-4-02](#api-4-02) | SCR-001 | [F-3-02](01_기능정의서.md#f-3-02) | POST | `/acc/api/token/` | 누구나 | 로그인 = JWT 발급 (access · refresh) |
| [API-4-03](#api-4-03) | SCR-001 · 003 · 004 (`api.js` 자동) | [F-3-02](01_기능정의서.md#f-3-02) | POST | `/acc/api/token/refresh/` | 누구나 (refresh 필요) | access 재발급 |
| [API-4-04](#api-4-04) | SCR-001 · 003 · 004 | [F-3-03](01_기능정의서.md#f-3-03) | GET | `/acc/api/me/` | 로그인 | 내 정보 (토큰 확인, 관리자 여부) |
| [API-4-05](#api-4-05) | SCR-003 | [F-3-05](01_기능정의서.md#f-3-05) · [F-3-06](01_기능정의서.md#f-3-06) · [F-3-07](01_기능정의서.md#f-3-07) · [F-3-08](01_기능정의서.md#f-3-08) | POST | `/insp/api/inference/async/` | 로그인 | AI 추론 접수 (202, 처리는 Worker) |
| [API-4-06](#api-4-06) | SCR-003 | [F-3-09](01_기능정의서.md#f-3-09) | GET | `/insp/api/attempts/` | 로그인 | 내 검사 목록 (최신 50건) |
| [API-4-07](#api-4-07) | SCR-003 | [F-3-05](01_기능정의서.md#f-3-05) · [F-3-09](01_기능정의서.md#f-3-09) | GET | `/insp/api/attempts/<id>/` | 로그인 · 본인 | 검사 상세 · 상태 (결과 + 박스) |
| [API-4-08](#api-4-08) | SCR-003 | [F-3-10](01_기능정의서.md#f-3-10) | GET | `/insp/api/attempts/<id>/image/` | 로그인 · 본인 | 검사 원본 사진 |
| [API-4-09](#api-4-09) | SCR-004 | [F-3-13](01_기능정의서.md#f-3-13) · [F-3-14](01_기능정의서.md#f-3-14) · [F-3-15](01_기능정의서.md#f-3-15) | GET | `/dash/api/stats/` | 관리자 | 통계 (요약 · 일별 · 이물 종류별) |
| [API-6-01](#api-6-01) | - (직접 확인용) | [F-3-05](01_기능정의서.md#f-3-05) | GET | FastAPI `/health` | 내부 | AI 서버 · 모델 준비 상태 |
| [API-6-02](#api-6-02) | - (Worker 내부) | [F-3-05](01_기능정의서.md#f-3-05) | POST | FastAPI `/predict` | 내부 (Worker 만 호출) | 이물 검출 |

로그아웃은 API가 없습니다. 브라우저에 저장한 토큰 2개를 지우고 로그인 화면으로 이동합니다. (5장)

---

## 4. 업무 API 상세 (브라우저 → Django)

### <a id="api-4-01"></a>API-4-01 회원가입 `POST /acc/api/signup/`

요청
```json
{ "username": "user01", "password": "pass1234" }
```

| 필드 | 규칙 |
| --- | --- |
| username | 필수, 150자 이하, 중복 불가 |
| password | 필수, 4자 이상, 해시로만 저장 (응답에 넣지 않음) |

응답 201
```json
{ "id": 8, "username": "user01", "message": "회원가입이 완료되었습니다." }
```

응답 400
```json
{
  "username": ["이미 사용 중인 아이디입니다."],
  "password": ["이 필드의 글자 수가 적어도 4 이상인지 확인하세요."]
}
```

### <a id="api-4-02"></a>API-4-02 로그인 (JWT 발급) `POST /acc/api/token/`

Simple JWT 의 `TokenObtainPairView` 를 그대로 연결했습니다.

요청
```json
{ "username": "user01", "password": "pass1234" }
```

응답 200
```json
{ "refresh": "eyJhbGciOi...", "access": "eyJhbGciOi..." }
```

응답 401 (아이디 · 비밀번호 틀림) — 화면은 "아이디 또는 비밀번호가 올바르지 않습니다." 로 표시
```json
{ "detail": "No active account found with the given credentials" }
```

### <a id="api-4-03"></a>API-4-03 access 재발급 `POST /acc/api/token/refresh/`

요청
```json
{ "refresh": "eyJhbGciOi..." }
```

응답 200
```json
{ "access": "eyJhbGciOi..." }
```

응답 401 (refresh 도 만료 · 위조) → 화면은 토큰을 지우고 로그인 화면으로 이동
```json
{ "detail": "Token is invalid", "code": "token_not_valid" }
```

### <a id="api-4-04"></a>API-4-04 내 정보 `GET /acc/api/me/`

응답 200
```json
{ "id": 2, "username": "user01", "is_staff": false }
```

- `is_staff` 가 `true` 면 검사 화면에 "관리자 통계 →" 링크를 보여 줍니다.

응답 401
| 경우 | 응답 |
| --- | --- |
| 토큰 없음 | `{"detail": "자격 인증 데이터가 제공되지 않았습니다."}` |
| 만료 · 위조 | `{"detail": "Given token not valid for any token type", "code": "token_not_valid", ...}` |

### <a id="api-4-05"></a>API-4-05 AI 추론 접수 `POST /insp/api/inference/async/`

요청: `multipart/form-data`

| 필드 | 규칙 |
| --- | --- |
| image | 필수. 실제로 열리는 이미지 파일(Pillow 검사), 10MB 이하 |

처리 순서 (10회차 비동기, 06-3 1장)
1. 이미지 검사 (아니면 400)
2. `insp_create_attempt()` → 원본 · 추론 시도(`QUEUED`) 저장 · 커밋
3. Redis 큐에 **작업 번호만** 등록 (`insp_inference_task.delay(attempt_id)`) → **202 바로 응답** (추론을 기다리지 않음)
4. Worker `insp_inference_task()` → `RUNNING` → `aig_analyze_image()` 로 FastAPI 호출 (API-6-02) → **Django 판정** (7장) → `insp_save_result()` 로 `SUCCESS` · 결과 · 박스 · 마트, 실패면 `FAILED` + 이유
5. 화면은 API-4-07 로 상태를 조회하다가 `SUCCESS` · `FAILED` 가 되면 결과 표시

응답 202 (`attempt_id` = 작업 ID, 로그의 `job_id`)
```json
{ "attempt_id": 31, "status": "QUEUED" }
```

응답 400
```json
{ "image": ["유효한 이미지 파일을 업로드하세요. ..."] }
```

응답 503 (작업 큐 Redis 꺼짐) — 추론 시도는 `FAILED` `작업 큐 등록 실패: ...` 로 저장
```json
{ "detail": "검사 요청을 접수하지 못했습니다. 잠시 후 다시 시도해주세요." }
```

- AI 서버 장애(꺼짐 · 시간 초과 · 오류 · 잘못된 응답)는 접수 뒤 Worker 에서 생기므로, 503 이 아니라 API-4-07 의 `"status": "FAILED"` 로 알려 줍니다.

### <a id="api-4-06"></a>API-4-06 내 검사 목록 `GET /insp/api/attempts/`

- 로그인한 회원 **본인의 기록만**, 최신순 50건
- 실패 · 처리 중인 시도는 `decision` · `box_count` 가 `null`

응답 200
```json
[
  { "id": 12, "requested_at": "2026-12-08T12:11:13+09:00", "file_name": "image.png",
    "status": "FAILED", "decision": null, "box_count": null },
  { "id": 11, "requested_at": "2026-12-08T12:10:41+09:00", "file_name": "image.png",
    "status": "SUCCESS", "decision": "OK", "box_count": 0 },
  { "id": 9, "requested_at": "2026-12-08T10:00:59+09:00", "file_name": "250410_152308081822.jpg",
    "status": "SUCCESS", "decision": "NG", "box_count": 5 }
]
```

### <a id="api-4-07"></a>API-4-07 검사 상세 `GET /insp/api/attempts/<id>/`

응답 200 (성공한 검사)
```json
{
  "id": 20,
  "requested_at": "2026-12-08T12:15:04+09:00",
  "file_name": "250410_181519426889.jpg",
  "status": "SUCCESS",
  "result": {
    "decision": "NG",
    "confidence": 0.9376,
    "inference_ms": 1233.48,
    "boxes": [
      { "label": "branch", "confidence": 0.9376, "x1": 3503.8, "y1": 1080.8, "x2": 3690.6, "y2": 1362.9 }
    ]
  }
}
```

- `status`: `QUEUED`(접수) · `RUNNING`(처리 중) · `SUCCESS` · `FAILED`. 화면은 이 API 를 반복 조회해 결과를 기다림 (API-4-05)
- 끝나지 않았거나 실패한 검사는 `"result": null`
- **다른 회원의 번호면 404** — 403을 주면 "그 번호의 기록이 있다"는 사실이 알려지므로, 처음부터 본인 기록 안에서만 찾습니다.

### <a id="api-4-08"></a>API-4-08 검사 원본 사진 `GET /insp/api/attempts/<id>/image/`

- 응답: 이미지 파일 (`image/jpeg` 등). 레이크하우스 원본(`media/raw/...`)을 읽어서 돌려줌
- 본인 기록이 아니면 404, 기록은 있는데 사진 파일이 없어도 404
- 김치 사진은 NDA 자료라 `/media/` 로 공개하지 않고 **이 API로만** 봅니다. `<img src>` 는 토큰을 못 보내므로, 화면은 axios 로 `blob` 을 받아 `URL.createObjectURL()` 로 표시합니다.

### <a id="api-4-09"></a>API-4-09 관리자 통계 `GET /dash/api/stats/`

응답 200 (계산 기준은 03-4 KPI정의)
```json
{
  "summary": { "total": 8, "ng_rate": 100.0, "fail_rate": 25.0, "avg_inference_ms": 1196.1 },
  "daily": [
    { "day": "2026-12-07", "total": 2, "ok": 0, "ng": 1, "failed": 1 },
    { "day": "2026-12-04", "total": 6, "ok": 0, "ng": 5, "failed": 1 }
  ],
  "labels": [
    { "label": "plastic_stone_metal", "count": 17 },
    { "label": "insect", "count": 12 }
  ]
}
```

- 분모가 0이면 비율은 `null` (화면 `N/A`)
- 응답 403 (일반 회원): `{"detail": "이 작업을 수행할 권한이 없습니다."}`

---

## 5. JWT 인증 흐름

```mermaid
sequenceDiagram
    participant B as 브라우저 (login.js · api.js)
    participant D as Django (Simple JWT)

    B->>D: POST /acc/api/token/ (ID · PW)
    D-->>B: 200 access(10분) · refresh(7일)
    Note over B: localStorage 에 access_token · refresh_token 저장

    B->>D: GET /acc/api/me/ + Authorization: Bearer access
    D-->>B: 200 내 정보

    Note over B,D: 10분이 지나 access 만료
    B->>D: GET /insp/api/attempts/ + Bearer (만료)
    D-->>B: 401
    B->>D: POST /acc/api/token/refresh/ (refresh)
    D-->>B: 200 새 access
    B->>D: 원래 요청을 1번만 다시 (새 Bearer)
    D-->>B: 200

    Note over B,D: refresh 도 만료 → 401 → 토큰 삭제 → 로그인 화면
```

| 규칙 | 내용 | 코드 |
| --- | --- | --- |
| 토큰 저장 | `localStorage` 의 `access_token`, `refresh_token` | `login.js` |
| 토큰 전송 | 모든 `api` 요청에 `Authorization: Bearer` 자동 첨부 | `api.js` 요청 인터셉터 |
| 자동 재발급 | **401일 때만**, 요청 1개당 **1번만** (`_retry` 표시) | `api.js` 응답 인터셉터 |
| 재발급 안 함 | 403 · 503 등 다른 에러, `/api/token/` 요청 자체(비밀번호 틀림) | 〃 |
| 재발급 실패 | 토큰 2개 삭제 → `/acc/login/` | 〃 |
| 로그아웃 | 토큰 2개 삭제 → `/acc/login/` (서버 호출 없음) | `auth.js` |
| 서버 인증 방식 | `JWTAuthentication` 만 사용. `/admin/` 은 Django 세션 (따로 동작) | `settings.REST_FRAMEWORK` |

알려진 한계
- 기본 로그아웃은 브라우저에서 토큰을 지울 뿐이라, 지우기 전에 복사해 둔 access 는 만료(최대 10분)까지 쓸 수 있습니다. 더 막으려면 Simple JWT 의 refresh 블랙리스트를 씁니다. (심화)
- 토큰을 `localStorage` 에 두므로 XSS 에 약합니다. 사용자 입력(파일명)은 `com_escape_html()` 로 바꾼 뒤 화면에 넣습니다. (06-1 기능검증 1-3)

---

## 6. FastAPI 내부 추론 API (Django → FastAPI)

### 6-1. 두 API의 차이

| 구분 | 업무 API (DRF) | 내부 API (FastAPI) |
| --- | --- | --- |
| 호출 주체 | 브라우저 JavaScript | Celery Worker 가 실행하는 `ai_gateway` |
| 역할 | 인증 · 권한, 검사 요청, **OK/NG 판정**, 저장, 화면 응답 | 이미지 검증, 모델 추론, 검출 결과 반환 **(판정 안 함)** |
| 주소 | `:8000` | `:8001` (`127.0.0.1` 에만 열림 · Docker 는 `fastapi:8001`, 브라우저가 직접 부르지 않음) |
| 인증 | JWT | 없음 (로컬 내부 호출로 제한) |

### 6-2. 모델 기준 (교과 8 확정값, 임의 변경 금지)

| 항목 | 값 | 출처 |
| --- | --- | --- |
| 모델 파일 | `ai-server/models/final_best.pt` (Git 제외, Docker 는 이 폴더를 `/app/models` 에 읽기 전용 연결) | `AI/detection-model/models/final/final_best.pt` 를 복사 |
| 모델 이름 | `kimchi-yolo11-exp001` | `ai-server/app/config.py` `MODEL_NAME` = 관리자 AI 모델 `model_key` |
| 이미지 크기 | `imgsz = 1280` | `AI/detection-model/reports/final_model_selection.md` |
| 확신도 기준 | `conf = 0.25` | 〃 |
| 박스 겹침 기준 | `iou = 0.7` (코드에 따로 적지 않은 Ultralytics 기본값, 교과 8 평가와 같음) | Ultralytics 기본값 |
| 클래스 | 0 leaf_paper · 1 plastic_stone_metal · 2 branch · 3 insect · 4 rubber_glove_unused · 5 disease_browning · 6 green_onion_pepper | `AI/detection-model/configs/dataset.yaml` = 모델 `names` |
| 로딩 | 서버 시작 때 1번 (`lifespan` + `lru_cache`), 요청마다 재사용. 동시 요청이 와도 추론은 한 번에 하나씩 (`predict_lock`) | `ai-server/app/main.py`, `model.py` |

### <a id="api-6-01"></a>API-6-01 상태 확인 `GET /health`

응답 200
```json
{ "status": "ok", "model_name": "kimchi-yolo11-exp001", "model_file": "final_best.pt" }
```

- 모델 파일이 없으면 서버가 시작되지 않습니다(시작할 때 로딩). 그래서 `/health` 가 응답하면 모델도 준비된 상태입니다.

### <a id="api-6-02"></a>API-6-02 이물 검출 `POST /predict`

요청: `multipart/form-data`

| 필드 | 규칙 |
| --- | --- |
| image | 이미지 1장, 10MB 이하. Django가 사용자가 올린 **원본 파일을 그대로** 전달 |

응답 200
```json
{
  "file_name": "250410_181519426889.jpg",
  "width": 4848,
  "height": 2704,
  "detections": [
    { "label": "branch", "confidence": 0.9376, "bbox": [3503.8, 1080.8, 3690.6, 1362.9] },
    { "label": "plastic_stone_metal", "confidence": 0.9298, "bbox": [2089.3, 1746.2, 2232.3, 1917.4] }
  ],
  "model_name": "kimchi-yolo11-exp001",
  "inference_ms": 1233.48
}
```

| 응답 필드 | 데이터 추출 기준 |
| --- | --- |
| label | YOLO `boxes.cls` → 모델 `names` 로 이름 변환 |
| confidence | YOLO `boxes.conf` (0~1, 소수 넷째 자리) |
| bbox | YOLO `boxes.xyxy` — **원본 이미지 기준 픽셀** `[x1, y1, x2, y2]` (소수 첫째 자리) |
| inference_ms | 모델 추론 시간만 (HTTP 왕복 제외) |
| width · height | 원본 이미지 크기 |

| 경우 | 응답 |
| --- | --- |
| 검출 없음 | 200, `"detections": []` (정상 추론) |
| 이미지가 아님 · 깨진 파일 | 400 `{"detail": "이미지 파일이 아닙니다."}` |
| 10MB 초과 | 413 `{"detail": "이미지는 10MB 이하만 올릴 수 있습니다."}` |
| `image` 필드 없음 | 422 (FastAPI 기본 검사) |
| 주소창으로 GET | 405 Method Not Allowed |

---

## 7. Django ↔ FastAPI 처리 규칙

구현: `backend/ai_gateway/services.py` 의 `aig_analyze_image()`

| 단계 | 내용 |
| --- | --- |
| ① 전송 | 업로드 파일을 다시 압축하지 않고 그대로 전송 (교과 8 추론과 같은 입력, 10MB 경계 유지) |
| ② 시간 제한 | `settings.AI_SERVER_TIMEOUT = 30` 초 (Worker 가 기다림). 화면은 접수 응답만 받고 결과는 상태 조회로 |
| ③ 응답 검증 | `detections` 의 `label` · `confidence` · `bbox`(숫자 4개), `model_name`, `inference_ms`, `width`, `height` 가 모두 있어야 함. `model_name` 은 `settings.AI_MODEL_KEY` 와 같아야 함, `confidence` 는 0 ~ 1 |
| ④ 판정 | 01 기능정의서 4장 판정 규칙 (`settings.NOT_DEFECT_CLASSES` 기준) |

실패 구분 — 모두 `AigServerError` → 추론 시도 `FAILED` + `error_message` 저장 → 화면은 상태 조회에서 `FAILED` 를 받음

| 실패 | `error_message` 예 |
| --- | --- |
| 연결 실패 (서버 꺼짐) | `... Connection refused` |
| 시간 초과 | `... Read timed out.` |
| 다른 모델이 응답 | `AI 서버 모델이 설정과 다릅니다: ... (AI_MODEL_KEY = kimchi-yolo11-exp001)` |
| 오류 응답 (4xx · 5xx) | `500 Server Error: Internal Server Error ...` |
| 잘못된 응답 (JSON 아님 · 필드 빠짐 · bbox 모양 다름 · 확신도 0~1 밖) | `AI 서버 응답 형식이 올바르지 않습니다: KeyError('inference_ms')` |

- 실패를 OK/NG 로 저장하거나 임시 결과로 대신하지 않습니다.
- "추론 성공 + 검출 없음(OK)" 과 "추론 실패(FAILED)" 는 다른 기록입니다.
