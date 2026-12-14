"""
[AI 검사 · 통계 테스트] 8회차 회귀 검증용 (python manage.py test)
- API-4-05 추론 · API-4-07 상세 · API-4-08 원본 사진 · API-4-09 관리자 통계 · API-4-10 비동기 접수 · Worker Task (10회차)
- AI 서버 대신 requests.post 를 가짜 응답으로 바꿔서 실행 (AI 서버 없이 실행 가능)
- 원본 사진은 임시 폴더에 저장 (실제 media/ 를 건드리지 않음)
"""
import tempfile
from io import BytesIO
from unittest import mock

import requests
from kombu.exceptions import OperationalError
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from rest_framework.test import APITestCase

from accounts.models import User
from ai_gateway.services import aig_analyze_image
from dashboard.models import DashInspectionMart, DashLakehouseRaw

from .models import InspDetectionBox, InspDevice, InspInferenceAttempt, InspInferenceResult
from .services import insp_create_attempt, insp_save_result
from .tasks import insp_inference_task

THREE_BOXES = [
    {"label": "plastic_stone_metal", "confidence": 0.91, "bbox": [1, 1, 10, 10]},
    {"label": "plastic_stone_metal", "confidence": 0.85, "bbox": [20, 20, 30, 30]},
    {"label": "insect", "confidence": 0.77, "bbox": [40, 40, 50, 50]},
]


def _insp_make_image():
    """64 × 64 JPEG 업로드 파일"""
    buffer = BytesIO()
    Image.new("RGB", (64, 64), "white").save(buffer, "JPEG")
    return SimpleUploadedFile("sample.jpg", buffer.getvalue(), content_type="image/jpeg")


def _insp_fake_ai(detections, model_name="kimchi-yolo11-exp001"):
    """FastAPI /predict 의 정상 응답처럼 보이는 가짜 응답"""
    response = mock.Mock()
    response.json.return_value = {
        "file_name": "sample.jpg", "width": 64, "height": 64,
        "detections": detections, "model_name": model_name, "inference_ms": 85.3,
    }
    return response


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
@mock.patch("ai_gateway.services.requests.post")      # 모든 테스트에서 AI 서버 호출을 가짜로 바꿈 → post 인자로 받음
class InspApiTests(APITestCase):

    def setUp(self):
        # upload 장치 · AI 모델은 migration 0003 이 만들어 둠
        self.user = User.objects.create_user(username="user01", password="1234")
        self.client.force_authenticate(self.user)

    def test_ng_three_boxes(self, post):
        """이물 3개 → NG, 결과 1건 · 상세 3건 · 원본 1건 · 마트 1건"""
        post.return_value = _insp_fake_ai(THREE_BOXES)
        response = self.client.post("/insp/api/inference/", {"image": _insp_make_image()})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(InspInferenceAttempt.objects.get().status, "SUCCESS")
        result = InspInferenceResult.objects.get()
        self.assertEqual((result.decision, result.confidence, result.box_count), ("NG", 0.91, 3))
        self.assertEqual(InspDetectionBox.objects.count(), 3)
        self.assertEqual(DashLakehouseRaw.objects.count(), 1)
        self.assertEqual(DashInspectionMart.objects.get().label_counts, {"plastic_stone_metal": 2, "insect": 1})

    def test_ok_empty_detections(self, post):
        """빈 검출 목록 → OK, 확신도 NULL, 상세 0건 (서버 장애와 구분)"""
        post.return_value = _insp_fake_ai([])
        response = self.client.post("/insp/api/inference/", {"image": _insp_make_image()})

        self.assertEqual(response.status_code, 200)
        result = InspInferenceResult.objects.get()
        self.assertEqual((result.decision, result.confidence, result.box_count), ("OK", None, 0))

    def test_ai_server_down(self, post):
        """AI 서버 연결 실패 → 503, FAILED 로 기록, 결과는 없음 (가짜 OK/NG 저장 안 함)"""
        post.side_effect = requests.ConnectionError("Connection refused")
        response = self.client.post("/insp/api/inference/", {"image": _insp_make_image()})

        self.assertEqual(response.status_code, 503)
        self.assertEqual(InspInferenceAttempt.objects.get().status, "FAILED")
        self.assertEqual(InspInferenceResult.objects.count(), 0)

    def test_wrong_model_name(self, post):
        """다른 모델이 응답 → 503, FAILED"""
        post.return_value = _insp_fake_ai([], model_name="other-model")
        response = self.client.post("/insp/api/inference/", {"image": _insp_make_image()})

        self.assertEqual(response.status_code, 503)
        self.assertEqual(InspInferenceAttempt.objects.get().status, "FAILED")

    def test_confidence_out_of_range(self, post):
        """확신도가 0~1 밖인 응답 → 503, FAILED (500 이 아니라 잘못된 응답으로 처리)"""
        post.return_value = _insp_fake_ai([{"label": "insect", "confidence": 1.5, "bbox": [1, 2, 3, 4]}])
        response = self.client.post("/insp/api/inference/", {"image": _insp_make_image()})

        self.assertEqual(response.status_code, 503)
        self.assertEqual(InspInferenceAttempt.objects.get().status, "FAILED")

    def test_no_device_leaves_no_file(self, post):
        """기준 정보(upload 장치)가 없으면 사진 파일을 만들기 전에 멈춤 → 주인 없는 파일이 남지 않음"""
        InspDevice.objects.all().delete()
        post.return_value = _insp_fake_ai([])

        with self.settings(MEDIA_ROOT=tempfile.mkdtemp()):
            with self.assertRaises(InspDevice.DoesNotExist):
                self.client.post("/insp/api/inference/", {"image": _insp_make_image()})
            self.assertEqual(default_storage.listdir(""), ([], []))

    def test_not_an_image(self, post):
        """이미지가 아닌 파일 → 400, 기록 없음, AI 서버도 부르지 않음"""
        text_file = SimpleUploadedFile("note.jpg", b"not image", content_type="image/jpeg")
        response = self.client.post("/insp/api/inference/", {"image": text_file})

        self.assertEqual(response.status_code, 400)
        post.assert_not_called()
        self.assertEqual(InspInferenceAttempt.objects.count(), 0)

    def test_login_required(self, post):
        """로그인 없이 추론 → 401"""
        self.client.force_authenticate(None)
        response = self.client.post("/insp/api/inference/", {"image": _insp_make_image()})

        self.assertEqual(response.status_code, 401)

    def test_other_user_record_hidden(self, post):
        """남의 검사 상세 · 원본 사진 → 404, 내 목록에도 안 보임"""
        post.return_value = _insp_fake_ai(THREE_BOXES)
        self.client.post("/insp/api/inference/", {"image": _insp_make_image()})
        attempt_id = InspInferenceAttempt.objects.get().id

        self.client.force_authenticate(User.objects.create_user(username="user02", password="1234"))

        self.assertEqual(self.client.get(f"/insp/api/attempts/{attempt_id}/").status_code, 404)
        self.assertEqual(self.client.get(f"/insp/api/attempts/{attempt_id}/image/").status_code, 404)
        self.assertEqual(self.client.get("/insp/api/attempts/").data, [])

    def test_image_file_missing(self, post):
        """원본 사진 : 본인 200 → 파일이 없어지면 404 (500 아님)"""
        post.return_value = _insp_fake_ai([])
        self.client.post("/insp/api/inference/", {"image": _insp_make_image()})
        raw = DashLakehouseRaw.objects.get()
        url = f"/insp/api/attempts/{raw.attempt_id}/image/"

        self.assertEqual(self.client.get(url).status_code, 200)
        default_storage.delete(raw.object_uri.removeprefix("media/"))
        self.assertEqual(self.client.get(url).status_code, 404)

    @mock.patch("inspections.views.insp_inference_task.delay")
    def test_async_accepted(self, delay, post):
        """비동기 접수 → 202 + QUEUED, 큐에는 번호만 등록, 결과 · 마트는 아직 없음 (AI 서버 호출 안 함)"""
        delay.return_value.id = "task-1"
        response = self.client.post("/insp/api/inference/async/", {"image": _insp_make_image()})

        attempt = InspInferenceAttempt.objects.get()
        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.data, {"attempt_id": attempt.id, "status": "QUEUED"})
        delay.assert_called_once_with(attempt.id)
        post.assert_not_called()
        self.assertEqual((attempt.status, attempt.started_at, attempt.finished_at), ("QUEUED", None, None))
        self.assertEqual(DashLakehouseRaw.objects.count(), 1)
        self.assertFalse(InspInferenceResult.objects.exists())
        self.assertFalse(DashInspectionMart.objects.exists())

    @mock.patch("inspections.views.insp_inference_task.delay", side_effect=OperationalError("Connection refused"))
    def test_async_queue_down(self, delay, post):
        """Redis 꺼짐 → 503, 시도는 FAILED (접수 성공으로 남지 않음)"""
        response = self.client.post("/insp/api/inference/async/", {"image": _insp_make_image()})

        attempt = InspInferenceAttempt.objects.get()
        self.assertEqual(response.status_code, 503)
        self.assertEqual(attempt.status, "FAILED")
        self.assertTrue(attempt.error_message.startswith("작업 큐 등록 실패"))
        self.assertIsNotNone(attempt.finished_at)

    def test_save_result_twice(self, post):
        """같은 작업의 완료 저장이 두 번 와도 결과 · 박스 · 마트는 한 번만"""
        post.return_value = _insp_fake_ai(THREE_BOXES)
        attempt = insp_create_attempt(self.user, _insp_make_image())
        result = aig_analyze_image(_insp_make_image())

        insp_save_result(attempt, result=result)
        insp_save_result(attempt, result=result)

        self.assertEqual(InspInferenceAttempt.objects.get().status, "SUCCESS")
        self.assertEqual(InspInferenceResult.objects.count(), 1)
        self.assertEqual(InspDetectionBox.objects.count(), 3)
        self.assertEqual(DashInspectionMart.objects.count(), 1)

    def test_task_success(self, post):
        """Worker Task : 저장된 원본으로 추론 → QUEUED → SUCCESS, 시작 · 완료 시간, 결과 · 박스 · 마트 저장"""
        post.return_value = _insp_fake_ai(THREE_BOXES)
        attempt = insp_create_attempt(self.user, _insp_make_image())

        insp_inference_task.apply(args=[attempt.id])     # Redis 없이 이 자리에서 바로 실행

        attempt.refresh_from_db()
        self.assertEqual(attempt.status, "SUCCESS")
        self.assertIsNotNone(attempt.started_at)
        self.assertIsNotNone(attempt.finished_at)
        self.assertEqual(InspDetectionBox.objects.count(), 3)
        self.assertEqual(DashInspectionMart.objects.count(), 1)
        self.assertEqual(post.call_args.kwargs["headers"], {"X-Request-ID": str(attempt.id)})

    def test_task_ai_server_down(self, post):
        """Worker Task : AI 서버 연결 실패 → FAILED, 결과 없음 (가짜 OK/NG 저장 안 함)"""
        post.side_effect = requests.ConnectionError("Connection refused")
        attempt = insp_create_attempt(self.user, _insp_make_image())

        insp_inference_task.apply(args=[attempt.id])

        attempt.refresh_from_db()
        self.assertEqual(attempt.status, "FAILED")
        self.assertIn("Connection refused", attempt.error_message)
        self.assertFalse(InspInferenceResult.objects.exists())

    def test_task_runs_once(self, post):
        """같은 작업이 두 번 실행돼도 추론 · 저장은 한 번 (두 번째는 QUEUED 가 아니라서 건너뜀)"""
        post.return_value = _insp_fake_ai(THREE_BOXES)
        attempt = insp_create_attempt(self.user, _insp_make_image())

        insp_inference_task.apply(args=[attempt.id])
        insp_inference_task.apply(args=[attempt.id])

        self.assertEqual(post.call_count, 1)
        self.assertEqual(InspInferenceResult.objects.count(), 1)

    def test_stats_admin_only(self, post):
        """관리자 통계 : 일반 회원 403 · 로그인 없음 401"""
        self.assertEqual(self.client.get("/dash/api/stats/").status_code, 403)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/dash/api/stats/").status_code, 401)

    def test_stats_kpi(self, post):
        """NG · OK · 실패 1건씩 → 전체 3 · 불량률 50.0 · 실패율 33.33 · 평균 85.3 ms (03-4 KPI정의)"""
        # 목록을 주면 호출할 때마다 차례대로 돌려줌 (예외는 발생시킴) → NG · OK · 실패
        post.side_effect = [_insp_fake_ai(THREE_BOXES), _insp_fake_ai([]), requests.ConnectionError("Connection refused")]
        for _ in range(3):
            self.client.post("/insp/api/inference/", {"image": _insp_make_image()})

        self.user.is_staff = True
        self.user.save()
        data = self.client.get("/dash/api/stats/").data

        self.assertEqual(data["summary"], {"total": 3, "ng_rate": 50.0, "fail_rate": 33.33, "avg_inference_ms": 85.3})
        self.assertEqual({row["label"]: row["count"] for row in data["labels"]}, {"plastic_stone_metal": 2, "insect": 1})
