"""
[회원 · JWT 테스트] 8회차 회귀 검증용 (python manage.py test)
- API-01 회원가입, API-02 로그인(토큰 발급), API-04 내 정보
"""
from rest_framework.test import APITestCase

from .models import User


class AccountApiTests(APITestCase):

    def test_signup_and_duplicate(self):
        """회원가입 201 → 같은 ID 로 다시 가입하면 400, 응답에 비밀번호 없음"""
        data = {"username": "user01", "password": "1234"}

        response = self.client.post("/accounts/api/signup/", data, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("password", response.data)

        response = self.client.post("/accounts/api/signup/", data, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(User.objects.count(), 1)

    def test_token_and_me(self):
        """토큰 없이 내 정보 401 → 로그인으로 받은 access 로 200"""
        User.objects.create_user(username="user01", password="1234")

        self.assertEqual(self.client.get("/accounts/api/me/").status_code, 401)

        response = self.client.post("/accounts/api/token/", {"username": "user01", "password": "1234"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")

        response = self.client.get("/accounts/api/me/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["username"], "user01")
