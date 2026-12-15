"""Тесты приложения users: регистрация, JWT и привязка Telegram."""

from asgiref.sync import async_to_sync
from django.test import TestCase

from .models import User
from .services import bind_telegram_chat


class RegistrationApiTests(TestCase):
    url = "/api/users/register/"

    def test_register_creates_user(self):
        response = self.client.post(
            self.url,
            {
                "email": "habits@example.com",
                "password": "strong-pass-1",
                "telegram_id": 123456789,
            },
        )
        self.assertEqual(response.status_code, 201)
        user = User.objects.get(email="habits@example.com")
        self.assertTrue(user.check_password("strong-pass-1"))
        self.assertEqual(user.telegram_id, 123456789)
        self.assertEqual(response.data["email"], "habits@example.com")
        self.assertEqual(response.data["telegram_id"], 123456789)
        self.assertNotIn("password", response.data)

    def test_register_without_password_fails(self):
        response = self.client.post(
            self.url, {"email": "habit2@example.com"}
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.data)

    def test_register_duplicate_email_fails(self):
        User.objects.create_user(
            email="habit3@example.com", password="pass12345"
        )
        response = self.client.post(
            self.url,
            {"email": "habit3@example.com", "password": "strong-pass-1"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("email", response.data)

    def test_register_negative_telegram_id_fails(self):
        response = self.client.post(
            self.url,
            {
                "email": "habit4@example.com",
                "password": "strong-pass-1",
                "telegram_id": -5,
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("telegram_id", response.data)


class TokenApiTests(TestCase):
    token_url = "/api/token/"

    def setUp(self):
        self.user = User.objects.create_user(
            email="token@example.com", password="strong-pass-1"
        )

    def test_token_obtain_returns_pair(self):
        response = self.client.post(
            self.token_url,
            {"email": "token@example.com", "password": "strong-pass-1"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_token_wrong_password_fails(self):
        response = self.client.post(
            self.token_url,
            {"email": "token@example.com", "password": "wrong-pass"},
        )
        self.assertEqual(response.status_code, 401)

    def test_token_refresh_returns_access(self):
        pair = self.client.post(
            self.token_url,
            {"email": "token@example.com", "password": "strong-pass-1"},
        )
        response = self.client.post(
            "/api/token/refresh/", {"refresh": pair.data["refresh"]}
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)


class BindTelegramChatTests(TestCase):
    def test_bind_existing_user(self):
        user = User.objects.create_user(
            email="bind@example.com",
            password="pass12345",
            telegram_id=777,
        )
        bound = async_to_sync(bind_telegram_chat)(777, 999)
        self.assertTrue(bound)
        user.refresh_from_db()
        self.assertEqual(user.tg_chat_id, 999)

    def test_bind_unknown_user_returns_false(self):
        bound = async_to_sync(bind_telegram_chat)(404, 999)
        self.assertFalse(bound)
