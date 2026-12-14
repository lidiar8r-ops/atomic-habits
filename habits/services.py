"""Отправка сообщений через Telegram Bot API."""

import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


def send_telegram_message(chat_id: int, text: str) -> bool:
    """Отправляет текст в Telegram-чат.

    Возвращает True, если Telegram принял сообщение.
    Ошибки сети и ответы API не выбрасываются наружу, чтобы одна
    недоступная привычка не ломала всю задачу-рассылку.
    """
    token = settings.TELEGRAM_BOT_TOKEN
    if not token:
        logger.warning(
            "TELEGRAM_BOT_TOKEN не задан — сообщение не отправлено"
        )
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        response = requests.post(
            url,
            json={"chat_id": chat_id, "text": text},
            timeout=10,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        logger.error("Не удалось отправить сообщение в Telegram: %s", exc)
        return False
    return True
