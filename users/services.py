"""Сервисные функции приложения users."""

from .models import User


async def bind_telegram_chat(telegram_id: int, chat_id: int) -> bool:
    """Привязывает Telegram-чат к пользователю с указанным telegram_id.

    Вызывается ботом по команде /start. Возвращает True, если
    пользователь найден и chat_id сохранён.
    """
    updated = await User.objects.filter(
        telegram_id=telegram_id
    ).aupdate(tg_chat_id=chat_id)
    return updated > 0
