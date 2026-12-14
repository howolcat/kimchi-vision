import logging
import time
from contextlib import asynccontextmanager
from io import BytesIO

from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from PIL import Image

from .config import MAX_UPLOAD_BYTES, MODEL_NAME, MODEL_PATH
from .model import get_model, predict

# 10회차 AI 검사 흐름 로그 (터미널 출력). Django 와 같은 key=value 형식
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("ai_server")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    [서버 시작/종료]
    - 서버가 켜질 때 모델을 미리 한 번 로드
    - 그래야 첫 번째 추론 요청이 느려지지 않습니다.
    """
    get_model()
    yield


app = FastAPI(title="Kimchi AI Server", lifespan=lifespan)


@app.get("/health")
def health():
    """
    [상태 확인]
    GET /health
    - 서버가 켜져 있고 모델이 로드됐는지 확인
    """
    return {"status": "ok", "model_name": MODEL_NAME, "model_file": MODEL_PATH.name}


@app.post("/predict")
def predict_api(image: UploadFile = File(...), x_request_id: str | None = Header(None)):
    """
    [이물 검출]
    POST /predict (multipart/form-data)
    - image : 검사할 이미지
    - X-Request-ID 헤더 : Django 가 보낸 요청 번호 (로그 연결용, 없어도 됨)

    흐름:
    1. 용량 검사 (10MB 초과 → 413)
    2. 이미지 열기 (이미지가 아니면 → 400)
    3. YOLO 추론
    4. 결과 반환
    """

    start = time.perf_counter()
    logger.info("req_id=%s component=fastapi event=predict_received", x_request_id)

    # 1️⃣ 용량 검사 (10MB + 1바이트까지만 읽어서 초과 여부 판단)
    data = image.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="이미지는 10MB 이하만 올릴 수 있습니다.")

    # 2️⃣ 이미지 열기
    try:
        pil_image = Image.open(BytesIO(data)).convert("RGB")
    except Exception:
        # 이미지가 아니거나 깨진 파일
        raise HTTPException(status_code=400, detail="이미지 파일이 아닙니다.")

    # 3️⃣ 추론
    result = predict(pil_image)
    logger.info("req_id=%s component=fastapi event=predict_done detections=%d inference_ms=%.1f duration_ms=%.1f",
                x_request_id, len(result["detections"]), result["inference_ms"], (time.perf_counter() - start) * 1000)

    # 4️⃣ 결과 반환
    return {
        "file_name": image.filename,
        "width": pil_image.width,
        "height": pil_image.height,
        **result,
    }