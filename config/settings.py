"""
Настройки Django-проекта «Atomic Habits API».

Секреты и адреса читаются из .env (пример — в .env.template).
"""

from datetime import timedelta
from pathlib import Path

import environ
from celery.schedules import crontab

BASE_DIR = Path(__file__).resolve().parent.parent

# Чтение переменных окружения из .env, если файл существует
env = environ.Env(DEBUG=(bool, False))
environ.Env.read_env(BASE_DIR / ".env")


# Безопасность
SECRET_KEY = env(
    "SECRET_KEY",
    default="django-insecure-change-me-in-production",
)
DEBUG = env.bool("DEBUG", default=False)
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

# Домены фронтенда, которым разрешены cross-origin запросы (CORS)
CORS_ALLOWED_ORIGINS = env.list(
    "CORS_ALLOWED_ORIGINS",
    default=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
)


INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # сторонние приложения
    "corsheaders",
    "rest_framework",
    "drf_spectacular",
    # локальные приложения
    "users",
    "habits",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # CorsMiddleware — как можно выше в списке
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# База данных: DATABASE_URL из .env или SQLite по умолчанию
DATABASE_URL = env("DATABASE_URL", default="")
if DATABASE_URL:
    DATABASES = {"default": env.db_url_config(DATABASE_URL)}
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }


AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "MinimumLengthValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator"
        ),
    },
]

# Кастомная модель пользователя: логин по email + telegram_id
AUTH_USER_MODEL = "users.User"


# Django REST Framework
REST_FRAMEWORK = {
    # Все эндпоинты по умолчанию закрыты авторизацией по JWT.
    # Открыты только регистрация и получение/обновление токенов —
    # у этих контроллеров права заданы явно.
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    # Пагинация: limit/offset/count/results, по 5 привычек на страницу
    "DEFAULT_PAGINATION_CLASS": "habits.pagination.HabitPagination",
    "PAGE_SIZE": 5,
    # Схема OpenAPI генерируется drf-spectacular
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

# Документация API (drf-spectacular)
SPECTACULAR_SETTINGS = {
    "TITLE": "Atomic Habits API",
    "DESCRIPTION": (
        "API трекера полезных привычек: регистрация и JWT-авторизация, "
        "CRUD привычек, публичные привычки и Telegram-напоминания "
        "по расписанию через Celery."
    ),
    "VERSION": "1.0.0",
    # Сама схема (/api/schema/) не показывается в списке эндпоинтов
    "SERVE_INCLUDE_SCHEMA": False,
}

# JWT: время жизни токенов
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=60),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=1),
}


# Интернационализация
LANGUAGE_CODE = "ru-ru"
TIME_ZONE = "Europe/Moscow"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"


# Celery: фоновые и периодические задачи
# https://docs.celeryq.dev/en/stable/django/first-steps-with-django.html

# Брокер сообщений и хранилище результатов — Redis из .env
CELERY_BROKER_URL = env(
    "CELERY_BROKER_URL", default="redis://localhost:6379/0"
)
CELERY_RESULT_BACKEND = env(
    "CELERY_RESULT_BACKEND", default="redis://localhost:6379/1"
)

# Таймзона Celery совпадает с TIME_ZONE приложения,
# иначе задачи beat запускаются не в то время.
CELERY_TIMEZONE = TIME_ZONE

# Выполнять задачи синхронно, без брокера: удобно для тестов и локальной
# проверки без Redis (CELERY_TASK_ALWAYS_EAGER=True в .env)
CELERY_TASK_ALWAYS_EAGER = env.bool(
    "CELERY_TASK_ALWAYS_EAGER", default=False
)

# Расписание периодических задач (celery-beat)
CELERY_BEAT_SCHEDULE = {
    "send-habit-reminders": {
        "task": "habits.tasks.send_habit_reminders",
        # Каждую минуту: задача выбирает привычки на текущую минуту
        "schedule": crontab(minute="*"),
    },
}


# Telegram Bot API
TELEGRAM_BOT_TOKEN = env("TELEGRAM_BOT_TOKEN", default="")
