"""Сериализаторы приложения users."""

from rest_framework import serializers

from .models import User


class UserSerializer(serializers.ModelSerializer):
    """Данные пользователя без пароля."""

    class Meta:
        model = User
        fields = ("id", "email", "telegram_id", "date_joined")
        read_only_fields = ("id", "date_joined")


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Регистрация: email, пароль и необязательный Telegram ID."""

    password = serializers.CharField(
        write_only=True,
        min_length=8,
        style={"input_type": "password"},
        help_text="Пароль от 8 символов.",
    )

    class Meta:
        model = User
        fields = ("id", "email", "password", "telegram_id")
        read_only_fields = ("id",)

    def validate_telegram_id(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError(
                "Telegram ID должен быть положительным числом."
            )
        return value

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)
