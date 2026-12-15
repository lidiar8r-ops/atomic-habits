"""Конфигурация Celery для проекта."""

import os

from celery import Celery

# Имя модуля настроек Django для Celery
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("atomic_habits")

# Все настройки Celery с префиксом CELERY_ берутся из settings.py
app.config_from_object("django.conf:settings", namespace="CELERY")

# Автопоиск задач в приложениях Django
app.autodiscover_tasks()
