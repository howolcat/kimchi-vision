from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """
    사용자 모델
    - username(ID), password(PW) 는 AbstractUser 에 이미 들어있음
    - username 은 기본으로 중복 불가(unique)
    - 가입 시각은 AbstractUser 의 date_joined 를 씁니다.
    - 클래스 이름 User 는 AUTH_USER_MODEL 에 연결돼 그대로 두고, 테이블 이름만 acc_user
    """

    class Meta(AbstractUser.Meta):     # Django 기본 설정(이름 표시 등)은 그대로 이어받음
        db_table = "acc_user"

    def __str__(self):
        return self.username