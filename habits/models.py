from django.conf import settings
from django.db import models

from .validators import (
    MAX_PERIODICITY_DAYS,
    validate_duration,
    validate_habit_rules,
    validate_periodicity,
)


class Habit(models.Model):
    """Полезная или приятная привычка пользователя.

    Формула полезной привычки:
    «я буду [ДЕЙСТВИЕ] в [ВРЕМЯ] в [МЕСТО]».
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="habits",
        verbose_name="Пользователь",
    )
    place = models.CharField(
        max_length=255,
        verbose_name="Место",
        help_text="Место, в котором нужно выполнять привычку.",
    )
    time = models.TimeField(
        verbose_name="Время",
        help_text="Время, когда нужно выполнять привычку.",
    )
    action = models.CharField(
        max_length=255,
        verbose_name="Действие",
        help_text="Действие, которое представляет собой привычка.",
    )
    is_pleasant = models.BooleanField(
        default=False,
        verbose_name="Приятная привычка",
    )
    linked_habit = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="linked_to",
        verbose_name="Связанная привычка",
        help_text="Приятная привычка, которой награждаем себя за полезную.",
    )
    periodicity = models.PositiveSmallIntegerField(
        default=1,
        validators=[validate_periodicity],
        verbose_name="Периодичность (дней)",
        help_text=f"От 1 до {MAX_PERIODICITY_DAYS} дней.",
    )
    reward = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="Вознаграждение",
    )
    duration = models.PositiveSmallIntegerField(
        validators=[validate_duration],
        verbose_name="Время на выполнение (секунд)",
        help_text="Не больше 120 секунд.",
    )
    is_public = models.BooleanField(
        default=False,
        verbose_name="Публичная привычка",
    )
    # Дата последнего напоминания: не даёт слать его чаще периода
    last_sent = models.DateField(
        null=True,
        blank=True,
        editable=False,
        verbose_name="Дата последнего напоминания",
    )

    class Meta:
        verbose_name = "Привычка"
        verbose_name_plural = "Привычки"
        ordering = ("id",)

    def __str__(self):
        return f"{self.user}: {self.action}"

    def clean(self):
        super().clean()
        validate_habit_rules(
            is_pleasant=self.is_pleasant,
            linked_habit=self.linked_habit,
            reward=self.reward,
        )

    @property
    def reminder_text(self):
        """Текст напоминания для Telegram."""
        text = (
            f"Пора выполнить привычку: {self.action} "
            f"в {self.time:%H:%M} в {self.place}."
        )
        if self.reward:
            text += f" Вознаграждение: {self.reward}."
        if self.linked_habit is not None:
            text += f" После выполнения: {self.linked_habit.action}."
        return text
