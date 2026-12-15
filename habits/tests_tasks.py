"""Тесты Celery-задачи напоминаний и отправки в Telegram."""

from datetime import timedelta
from unittest.mock import patch

import requests
from django.test import TestCase, override_settings
from django.utils import timezone

from users.models import User

from .models import Habit
from .services import send_telegram_message
from .tasks import send_habit_reminders


class ReminderTaskTests(TestCase):
    def setUp(self):
        self.now = timezone.localtime()
        self.today = self.now.date()
        self.time = self.now.time().replace(second=0, microsecond=0)
        self.user = User.objects.create_user(
            email="task@example.com",
            password="pass12345",
            telegram_id=10,
            tg_chat_id=500,
        )

    def make_habit(self, **kwargs):
        payload = {
            "place": "Дом",
            "time": self.time,
            "action": "Читать",
            "duration": 60,
            "periodicity": 1,
        }
        payload.update(kwargs)
        return Habit.objects.create(user=self.user, **payload)

    @patch("habits.tasks.send_telegram_message", return_value=True)
    def test_sends_reminder_and_sets_last_sent(self, send_mock):
        habit = self.make_habit()
        sent = send_habit_reminders()
        self.assertEqual(sent, 1)
        send_mock.assert_called_once_with(500, habit.reminder_text)
        habit.refresh_from_db()
        self.assertEqual(habit.last_sent, self.today)

    @patch("habits.tasks.send_telegram_message", return_value=True)
    def test_skips_if_already_sent_today(self, send_mock):
        self.make_habit(last_sent=self.today)
        self.assertEqual(send_habit_reminders(), 0)
        send_mock.assert_not_called()

    @patch("habits.tasks.send_telegram_message", return_value=True)
    def test_sends_when_periodicity_passed(self, send_mock):
        self.make_habit(
            periodicity=7,
            last_sent=self.today - timedelta(days=7),
        )
        self.assertEqual(send_habit_reminders(), 1)
        send_mock.assert_called_once()

    @patch("habits.tasks.send_telegram_message", return_value=True)
    def test_skips_pleasant_habits(self, send_mock):
        self.make_habit(is_pleasant=True)
        self.assertEqual(send_habit_reminders(), 0)
        send_mock.assert_not_called()

    @patch("habits.tasks.send_telegram_message", return_value=True)
    def test_skips_users_without_chat(self, send_mock):
        user = User.objects.create_user(
            email="nochat@example.com", password="pass12345"
        )
        Habit.objects.create(
            user=user,
            place="Дом",
            time=self.time,
            action="Без чата",
            duration=60,
        )
        self.assertEqual(send_habit_reminders(), 0)
        send_mock.assert_not_called()

    @patch("habits.tasks.send_telegram_message", return_value=True)
    def test_skips_other_minute(self, send_mock):
        other_time = (self.now + timedelta(hours=1)).time().replace(
            second=0, microsecond=0
        )
        self.make_habit(time=other_time)
        self.assertEqual(send_habit_reminders(), 0)
        send_mock.assert_not_called()

    @patch("habits.tasks.send_telegram_message", return_value=False)
    def test_failed_send_does_not_update_last_sent(self, send_mock):
        habit = self.make_habit()
        self.assertEqual(send_habit_reminders(), 0)
        habit.refresh_from_db()
        self.assertIsNone(habit.last_sent)


class TelegramServiceTests(TestCase):
    @override_settings(TELEGRAM_BOT_TOKEN="")
    def test_without_token_returns_false(self):
        self.assertFalse(send_telegram_message(500, "текст"))

    @override_settings(TELEGRAM_BOT_TOKEN="test-token")
    @patch("habits.services.requests.post")
    def test_successful_request_returns_true(self, post_mock):
        self.assertTrue(send_telegram_message(500, "текст"))
        args, kwargs = post_mock.call_args
        self.assertIn("sendMessage", args[0])
        self.assertEqual(kwargs["json"]["chat_id"], 500)
        self.assertEqual(kwargs["json"]["text"], "текст")

    @override_settings(TELEGRAM_BOT_TOKEN="test-token")
    @patch("habits.services.requests.post")
    def test_network_error_returns_false(self, post_mock):
        post_mock.side_effect = requests.RequestException("сеть недоступна")
        self.assertFalse(send_telegram_message(500, "текст"))
