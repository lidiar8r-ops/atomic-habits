"""Telegram-бот привязки чата к пользователю.

Запуск в отдельном процессе:
    python bot/main.py

Бот по команде /start сохраняет chat_id в профиль пользователя,
у которого в поле telegram_id указан ID отправителя. Напоминания
рассылает Celery-задача habits.tasks.send_habit_reminders.
"""

import asyncio
import os
import sys
from pathlib import Path

import django
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.conf import settings  # noqa: E402

from users.services import bind_telegram_chat  # noqa: E402


def create_dispatcher() -> Dispatcher:
    """Создаёт диспетчер с обработчиками команд бота."""
    dispatcher = Dispatcher()

    @dispatcher.message(CommandStart())
    async def start(message: Message) -> None:
        """Привязывает чат по Telegram ID пользователя."""
        telegram_id = message.from_user.id
        bound = await bind_telegram_chat(telegram_id, message.chat.id)
        if bound:
            await message.answer(
                "Готово! Напоминания о привычках включены."
            )
        else:
            await message.answer(
                "Не нашли пользователя с Telegram ID "
                f"{telegram_id}. Зарегистрируйтесь в приложении "
                "и укажите этот ID в поле «Telegram ID»."
            )

    return dispatcher


async def main() -> None:
    """Запускает бота в режиме long polling."""
    token = settings.TELEGRAM_BOT_TOKEN
    if not token:
        raise SystemExit("TELEGRAM_BOT_TOKEN не задан в .env")

    bot = Bot(token)
    await bot.delete_webhook(drop_pending_updates=True)
    await create_dispatcher().start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
