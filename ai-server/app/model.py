import threading
import time
from functools import lru_cache

from ultralytics import YOLO

from .config import CONF, IMGSZ, MODEL_NAME, MODEL_PATH

# 모델 하나를 여러 요청(스레드)이 동시에 쓰지 않도록 잠금 → 추론은 한 번에 하나씩
predict_lock = threading.Lock()


@lru_cache(maxsize=1)
def get_model():
    """
    [모델 로드]
    - 처음 한 번만 파일에서 읽고, 이후에는 메모리에 있는 모델을 그대로 사용
    - 요청마다 모델을 다시 읽으면 매우 느려집니다.
    """
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"모델 파일이 없습니다: {MODEL_PATH}")

    return YOLO(str(MODEL_PATH))


def predict(image):
    """
    [이물 검출] 추론만 함 (OK/NG 판정은 Django 가 함)
    입력 : Pillow 이미지 (RGB)
    출력 :
    {
        "detections": [{"label": str, "confidence": float, "bbox": [x1, y1, x2, y2]}],
        "model_name": str,
        "inference_ms": float,
    }
    - bbox 는 원본 이미지 기준 픽셀 좌표
    - 검출이 없으면 detections 는 빈 목록
    """
    model = get_model()

    with predict_lock:                      # 기다린 시간은 빼고 추론 시간만 잼
        start = time.perf_counter()
        result = model.predict(image, imgsz=IMGSZ, conf=CONF, verbose=False)[0]
        inference_ms = round((time.perf_counter() - start) * 1000, 2)

    # 검출 박스 → JSON 으로 바꾸기
    detections = []
    for box in result.boxes:
        class_id = int(box.cls[0])
        detections.append({
            "label": result.names.get(class_id, str(class_id)),
            "confidence": round(float(box.conf[0]), 4),
            "bbox": [round(v, 1) for v in box.xyxy[0].tolist()],
        })

    return {
        "detections": detections,
        "model_name": MODEL_NAME,
        "inference_ms": inference_ms,
    }