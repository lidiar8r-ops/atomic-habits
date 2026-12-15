"""Тесты приложения habits: CRUD, права, валидаторы, пагинация."""

from datetime import time as dt_time

from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from users.models import User

from .models import Habit


def habit_data(**overrides):
    """Данные для POST/PUT привычки с разумными значениями по умолчанию."""
    data = {
        "place": "Дом",
        "time": "09:00:00",
        "action": "Читать 10 страниц",
        "duration": 60,
        "periodicity": 1,
        "is_pleasant": False,
        "is_public": False,
    }
    data.update(overrides)
    return data


class HabitApiTests(APITestCase):
    list_url = "/api/habits/"

    def setUp(self):
        self.user = User.objects.create_user(
            email="owner@example.com",
            password="pass12345",
            telegram_id=111,
        )
        self.other = User.objects.create_user(
            email="other@example.com",
            password="pass12345",
            telegram_id=222,
        )
        self.client.force_authenticate(self.user)

    def create_habit(self, user=None, **kwargs):
        payload = {
            "place": "Дом",
            "time": dt_time(9, 0),
            "action": "Читать 10 страниц",
            "duration": 60,
            "periodicity": 1,
        }
        payload.update(kwargs)
        return Habit.objects.create(user=user or self.user, **payload)

    def test_create_habit_sets_current_user(self):
        response = self.client.post(self.list_url, habit_data())
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        habit = Habit.objects.get(pk=response.data["id"])
        self.assertEqual(habit.user, self.user)
        self.assertEqual(habit.action, "Читать 10 страниц")

    def test_create_requires_authentication(self):
        anon = APIClient()
        response = anon.post(self.list_url, habit_data())
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_returns_only_own_habits(self):
        self.create_habit()
        self.create_habit()
        self.create_habit(user=self.other)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)

    def test_pagination_default_limit_is_five(self):
        for _ in range(6):
            self.create_habit()
        response = self.client.get(self.list_url)
        self.assertEqual(response.data["count"], 6)
        self.assertEqual(len(response.data["results"]), 5)
        self.assertIsNotNone(response.data["next"])

    def test_pagination_limit_and_offset(self):
        for _ in range(6):
            self.create_habit()
        response = self.client.get(self.list_url, {"limit": 2, "offset": 2})
        self.assertEqual(response.data["count"], 6)
        self.assertEqual(len(response.data["results"]), 2)

    def test_public_list_shows_only_public_habits(self):
        self.create_habit(is_public=True)
        self.create_habit()
        self.create_habit(user=self.other, is_public=True, action="Чужая")
        response = self.client.get(f"{self.list_url}public/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        actions = {item["action"] for item in response.data["results"]}
        self.assertIn("Читать 10 страниц", actions)
        self.assertIn("Чужая", actions)
        self.assertEqual(response.data["count"], 2)

    def test_public_habit_cannot_be_edited_or_deleted(self):
        public = self.create_habit(user=self.other, is_public=True)
        detail_url = f"{self.list_url}{public.pk}/"
        put_response = self.client.put(detail_url, habit_data())
        delete_response = self.client.delete(detail_url)
        self.assertEqual(
            put_response.status_code, status.HTTP_404_NOT_FOUND
        )
        self.assertEqual(
            delete_response.status_code, status.HTTP_404_NOT_FOUND
        )
        self.assertTrue(Habit.objects.filter(pk=public.pk).exists())

    def test_retrieve_other_habit_returns_404(self):
        foreign = self.create_habit(user=self.other, is_public=True)
        response = self.client.get(f"{self.list_url}{foreign.pk}/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_update_own_habit(self):
        habit = self.create_habit()
        response = self.client.patch(
            f"{self.list_url}{habit.pk}/", {"action": "Новое действие"}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        habit.refresh_from_db()
        self.assertEqual(habit.action, "Новое действие")

    def test_delete_own_habit(self):
        habit = self.create_habit()
        response = self.client.delete(f"{self.list_url}{habit.pk}/")
        self.assertEqual(
            response.status_code, status.HTTP_204_NO_CONTENT
        )
        self.assertFalse(Habit.objects.filter(pk=habit.pk).exists())

    def test_cors_header_for_frontend_origin(self):
        response = self.client.get(
            self.list_url, HTTP_ORIGIN="http://localhost:3000"
        )
        self.assertEqual(
            response["Access-Control-Allow-Origin"],
            "http://localhost:3000",
        )

    def test_schema_available_without_auth(self):
        anon = APIClient()
        response = anon.get("/api/schema/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class HabitValidatorTests(APITestCase):
    list_url = "/api/habits/"

    def setUp(self):
        self.user = User.objects.create_user(
            email="validator@example.com",
            password="pass12345",
        )
        self.client.force_authenticate(self.user)

    def make_pleasant(self, **kwargs):
        payload = {
            "place": "Дом",
            "time": dt_time(20, 0),
            "action": "Принять ванну",
            "duration": 120,
            "is_pleasant": True,
        }
        payload.update(kwargs)
        return Habit.objects.create(user=self.user, **payload)

    def test_reward_and_linked_habit_together_fails(self):
        pleasant = self.make_pleasant()
        response = self.client.post(
            self.list_url,
            habit_data(reward="Десерт", linked_habit=pleasant.pk),
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("reward", response.data)

    def test_duration_over_120_seconds_fails(self):
        response = self.client.post(
            self.list_url, habit_data(duration=121)
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("duration", response.data)

    def test_linked_habit_must_be_pleasant(self):
        not_pleasant = Habit.objects.create(
            user=self.user,
            place="Дом",
            time=dt_time(8, 0),
            action="Зарядка",
            duration=60,
        )
        response = self.client.post(
            self.list_url, habit_data(linked_habit=not_pleasant.pk)
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("linked_habit", response.data)

    def test_pleasant_habit_cannot_have_reward(self):
        response = self.client.post(
            self.list_url,
            habit_data(is_pleasant=True, reward="Шоколад"),
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("reward", response.data)

    def test_pleasant_habit_cannot_have_linked_habit(self):
        pleasant = self.make_pleasant()
        response = self.client.post(
            self.list_url,
            habit_data(is_pleasant=True, linked_habit=pleasant.pk),
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("linked_habit", response.data)

    def test_periodicity_zero_fails(self):
        response = self.client.post(
            self.list_url, habit_data(periodicity=0)
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("periodicity", response.data)

    def test_periodicity_eight_fails(self):
        response = self.client.post(
            self.list_url, habit_data(periodicity=8)
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("periodicity", response.data)

    def test_periodicity_seven_days_is_allowed(self):
        response = self.client.post(
            self.list_url, habit_data(periodicity=7)
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_partial_update_keeps_cross_field_rules(self):
        pleasant = self.make_pleasant()
        habit = Habit.objects.create(
            user=self.user,
            place="Дом",
            time=dt_time(9, 0),
            action="Читать",
            duration=60,
            linked_habit=pleasant,
        )
        response = self.client.patch(
            f"{self.list_url}{habit.pk}/", {"reward": "Конфета"}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("reward", response.data)


class HabitModelTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="model@example.com", password="pass12345"
        )

    def test_reminder_text_with_reward(self):
        habit = Habit.objects.create(
            user=self.user,
            place="Кухня",
            time=dt_time(8, 30),
            action="Выпить воду",
            duration=30,
            reward="Кофе",
        )
        text = habit.reminder_text
        self.assertIn("Выпить воду", text)
        self.assertIn("08:30", text)
        self.assertIn("Кухня", text)
        self.assertIn("Вознаграждение: Кофе", text)

    def test_reminder_text_with_linked_habit(self):
        pleasant = Habit.objects.create(
            user=self.user,
            place="Ванная",
            time=dt_time(21, 0),
            action="Принять ванну",
            duration=120,
            is_pleasant=True,
        )
        habit = Habit.objects.create(
            user=self.user,
            place="Двор",
            time=dt_time(19, 0),
            action="Прогулка",
            duration=120,
            linked_habit=pleasant,
        )
        text = habit.reminder_text
        self.assertIn("После выполнения: Принять ванну", text)
