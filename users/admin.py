from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Админка пользователей с авторизацией по email."""

    ordering = ("email",)
    list_display = ("email", "telegram_id", "is_staff", "is_active")
    list_filter = ("is_staff", "is_active")
    search_fields = ("email", "telegram_id")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (
            "Доступ",
            {"fields": ("is_active", "is_staff", "is_superuser")},
        ),
        (
            "Telegram",
            {"fields": ("telegram_id", "tg_chat_id")},
        ),
        ("Даты", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "password1", "password2"),
            },
        ),
    )
