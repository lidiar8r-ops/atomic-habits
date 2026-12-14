"""Периодические задачи Celery приложения habits."""

from celery import shared_task
from django.utils import timezone

from .models import Habit
from .services import send_telegram_message


@shared_task
def send_habit_reminders() -> int:
    """Отправляет напоминания о привычках, время которых наступило.

    Запускается celery-beat каждую минуту. Для каждой полезной привычки:
    - время выполнения совпадает с текущей минутой;
    - у пользователя привязан Telegram-чат;
    - с прошлого напоминания прошло не меньше `periodicity` дней.

    Возвращает количество отправленных напоминаний.
    """
    now = timezone.localtime()
    today = now.date()

    habits = (
        Habit.objects.filter(
            is_pleasant=False,
            time__hour=now.hour,
            time__minute=now.minute,
        )
        .exclude(user__tg_chat_id__isnull=True)
        .select_related("user", "linked_habit")
    )

    sent = 0
    for habit in habits:
        if habit.last_sent is not None:
            days_since = (today - habit.last_sent).days
            if days_since < habit.periodicity:
                continue

        if send_telegram_message(habit.user.tg_chat_id, habit.reminder_text):
            habit.last_sent = today
            habit.save(update_fields=("last_sent",))
            sent += 1

    return sent
