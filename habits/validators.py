"""Валидаторы модели Habit.

Правила из задания:
- нельзя одновременно указать связанную привычку и вознаграждение;
- время выполнения — не больше 120 секунд;
- связанной может быть только приятная привычка;
- у приятной привычки нет вознаграждения и связанной привычки;
- привычка повторяется не реже одного раза в 7 дней;
- нельзя не выполнять привычку больше 7 дней (периодичность 1–7).
"""

from django.core.exceptions import ValidationError

MAX_DURATION_SECONDS = 120
MAX_PERIODICITY_DAYS = 7


def validate_duration(value):
    """Время выполнения не должно превышать 120 секунд."""
    if value > MAX_DURATION_SECONDS:
        raise ValidationError(
            "Время выполнения привычки не должно превышать 120 секунд."
        )


def validate_periodicity(value):
    """Периодичность — от 1 до 7 дней."""
    if not 1 <= value <= MAX_PERIODICITY_DAYS:
        raise ValidationError(
            "Привычка должна выполняться не реже одного раза в 7 дней."
        )


def validate_habit_rules(is_pleasant, linked_habit, reward):
    """Проверяет совместные ограничения полей привычки.

    Общая логика для Habit.clean() и HabitSerializer.validate().
    Поднимает django.core.exceptions.ValidationError со словарём
    ошибок по полям.
    """
    errors = {}

    if reward and linked_habit:
        errors["reward"] = [
            "Нельзя одновременно указать вознаграждение "
            "и связанную привычку."
        ]

    if is_pleasant:
        if reward:
            errors.setdefault("reward", []).append(
                "У приятной привычки не может быть вознаграждения."
            )
        if linked_habit:
            errors.setdefault("linked_habit", []).append(
                "У приятной привычки не может быть связанной привычки."
            )

    if linked_habit is not None and not linked_habit.is_pleasant:
        errors.setdefault("linked_habit", []).append(
            "Связанная привычка должна быть приятной."
        )

    if errors:
        raise ValidationError(errors)
