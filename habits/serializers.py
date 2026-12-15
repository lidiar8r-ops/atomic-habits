"""Сериализаторы приложения habits."""

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Habit
from .validators import validate_habit_rules


class HabitSerializer(serializers.ModelSerializer):
    """Привычка: создание, чтение и обновление."""

    user = serializers.PrimaryKeyRelatedField(read_only=True)
    user_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = Habit
        fields = (
            "id",
            "user",
            "user_email",
            "place",
            "time",
            "action",
            "is_pleasant",
            "linked_habit",
            "periodicity",
            "reward",
            "duration",
            "is_public",
            "last_sent",
        )
        read_only_fields = ("id", "user", "last_sent")

    def validate(self, attrs):
        """Совместная проверка полей с учётом частичного обновления."""
        instance = self.instance

        def current(field, default=None):
            if field in attrs:
                return attrs[field]
            if instance is not None:
                return getattr(instance, field)
            return default

        try:
            validate_habit_rules(
                is_pleasant=current("is_pleasant", False),
                linked_habit=current("linked_habit"),
                reward=current("reward", ""),
            )
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.message_dict)
        return attrs
