# Atomic Habits API

Бэкенд SPA-трекера полезных привычек по мотивам книги Джеймса Клира
«Атомные привычки». Django REST Framework + JWT + Celery + Telegram-бот.

## Стек

- Python 3.13, Django 6.1, Django REST Framework
- `djangorestframework-simplejwt` — JWT-авторизация
- `drf-spectacular` — документация OpenAPI (Swagger UI, ReDoc)
- `django-cors-headers` — CORS для фронтенда
- Celery 5.7 + Redis — периодические задачи
- `aiogram` — Telegram-бот привязки чата
- `django-environ` — переменные окружения из `.env`

## Структура

```
atomic-habits/
├── config/          # настройки, urls, celery
├── users/           # кастомный User (email + telegram_id), регистрация, JWT
├── habits/          # модель Habit, API, валидаторы, задача напоминаний
├── bot/             # aiogram-бот: /start сохраняет chat_id
├── .env.template    # пример окружения
├── requirements.txt
└── manage.py
```

## Быстрый старт

```powershell
cd atomic-habits
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.template .env   # затем заполнить SECRET_KEY и TELEGRAM_BOT_TOKEN
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

API: `http://127.0.0.1:8000/api/`
Документация: `http://127.0.0.1:8000/api/docs/` (Swagger), `/api/redoc/`, схема `/api/schema/`.

### Переменные окружения (.env)

| Переменная | Назначение |
|---|---|
| `SECRET_KEY` | секретный ключ Django |
| `DEBUG` | режим отладки |
| `ALLOWED_HOSTS` | разрешённые хосты |
| `CORS_ALLOWED_ORIGINS` | домены фронтенда через запятую |
| `DATABASE_URL` | строка подключения БД (пусто — SQLite) |
| `CELERY_BROKER_URL` | брокер Celery, по умолчанию `redis://localhost:6379/0` |
| `CELERY_RESULT_BACKEND` | хранилище результатов |
| `CELERY_TASK_ALWAYS_EAGER` | `True` — задачи без брокера (для проверки) |
| `TELEGRAM_BOT_TOKEN` | токен бота из @BotFather |

## Redis без Docker (Windows)

Код рассчитан на стандартный `redis://localhost:6379`. Docker не нужен.

**Вариант 1 — портативный Redis (ничего не устанавливается в систему).**
1. Скачайте архив Redis for Windows:
   https://github.com/tporadowski/redis/releases (файл `Redis-x64-*.zip`).
2. Распакуйте, например, в `C:\redis`.
3. Запустите сервер из этой папки: `.\redis-server.exe`.
4. Проверьте в соседнем окне: `.\redis-cli.exe ping` → ответ `PONG`.

**Вариант 2 — Memurai** (Redis-совместимый сервер для Windows):
установщик Memurai Developer, после установки сервис работает как служба
Windows и слушает порт 6379.

**Вариант 3 — WSL**, если он уже настроен: `sudo apt install redis-server`,
`sudo service redis-server start`; в Windows порт 6379 пробрасывается
автоматически.

## Celery: worker и beat

Два отдельных процесса (в двух окнах терминала):

```powershell
# отправка задач
.\.venv\Scripts\celery.exe -A config worker --loglevel=info --pool=solo

# планировщик: каждую минуту ставит send_habit_reminders
.\.venv\Scripts\celery.exe -A config beat --loglevel=info
```

`--pool=solo` обязателен на Windows: prefork-пул там не работает.

Расписание задано в `config/settings.py`:

```python
CELERY_BEAT_SCHEDULE = {
    "send-habit-reminders": {
        "task": "habits.tasks.send_habit_reminders",
        "schedule": crontab(minute="*"),
    },
}
```

Задача выбирает полезные привычки, чьё время совпадает с текущей минутой,
у пользователей с привязанным Telegram-чатом, соблюдает периодичность
(`last_sent`) и отправляет напоминание через Bot API.

## Telegram-бот

1. В @BotFather создайте бота и скопируйте токен в `.env`
   (`TELEGRAM_BOT_TOKEN`).
2. Запустите бота:

```powershell
.\.venv\Scripts\python.exe bot\main.py
```

3. В приложении зарегистрируйтесь и укажите свой Telegram ID
   (его показывает @userinfobot или сам бот).
4. Напишите боту `/start` — он сохранит `chat_id` и включит напоминания.

## Модель Habit

| Поле | Тип | Описание |
|---|---|---|
| `user` | FK → User | создатель привычки |
| `place` | CharField | место выполнения |
| `time` | TimeField | время выполнения |
| `action` | CharField | действие привычки |
| `is_pleasant` | Boolean | приятная привычка |
| `linked_habit` | FK → Habit | связанная приятная привычка |
| `periodicity` | 1–7 | периодичность в днях |
| `reward` | CharField | вознаграждение |
| `duration` | ≤ 120 | время выполнения, секунды |
| `is_public` | Boolean | публичная привычка |
| `last_sent` | Date | дата последнего напоминания |

### Валидаторы

- нельзя одновременно указать `reward` и `linked_habit`;
- `duration` не больше 120 секунд;
- связанной может быть только приятная привычка (`is_pleasant=True`);
- у приятной привычки нет `reward` и `linked_habit`;
- `periodicity` — от 1 до 7 дней (нельзя реже раза в неделю и нельзя
  не выполнять привычку больше 7 дней);
- напоминание не отправляется чаще, чем раз в `periodicity` дней.

## Эндпоинты

| Метод | URL | Доступ | Описание |
|---|---|---|---|
| POST | `/api/users/register/` | без авторизации | регистрация |
| POST | `/api/token/` | без авторизации | получить access/refresh |
| POST | `/api/token/refresh/` | без авторизации | обновить access |
| GET | `/api/habits/` | свои | список с пагинацией (5 на страницу) |
| POST | `/api/habits/` | свои | создать привычку |
| GET | `/api/habits/{id}/` | свои | одна привычка |
| PUT/PATCH | `/api/habits/{id}/` | свои | изменить |
| DELETE | `/api/habits/{id}/` | свои | удалить |
| GET | `/api/habits/public/` | авторизованные | публичные привычки (только чтение) |
| GET | `/api/docs/` | без авторизации | Swagger UI |
| GET | `/api/redoc/` | без авторизации | ReDoc |
| GET | `/api/schema/` | без авторизации | OpenAPI-схема |

Пагинация — `LimitOffsetPagination`: `?limit=5&offset=0`, ответ содержит
`count`, `next`, `previous`, `results`. По умолчанию 5 записей.

## Пример запросов

```bash
# Регистрация
curl -X POST http://127.0.0.1:8000/api/users/register/ \
  -d "email=me@example.com&password=strong-pass-1&telegram_id=123456789"

# Токен
curl -X POST http://127.0.0.1:8000/api/token/ \
  -d "email=me@example.com&password=strong-pass-1"

# Создание привычки
curl -X POST http://127.0.0.1:8000/api/habits/ \
  -H "Authorization: Bearer <ACCESS>" \
  -H "Content-Type: application/json" \
  -d '{"place":"Дом","time":"08:00:00","action":"Выпить стакан воды","duration":30,"periodicity":1}'
```

## Тесты и покрытие

```powershell
.\.venv\Scripts\python.exe -m coverage run manage.py test
.\.venv\Scripts\python.exe -m coverage report -m
```

Покрытие — 97%. Проверка PEP 8:

```powershell
.\.venv\Scripts\python.exe -m flake8
```

## Примечания

- Время привычек хранится в таймзоне `Europe/Moscow` (`TIME_ZONE`).
- Приятные привычки сами напоминаний не получают — они привязаны
  к полезным и упоминаются в тексте напоминания.
- Без `TELEGRAM_BOT_TOKEN` задача отрабатывает без отправки (в лог
  пишется предупреждение) — это удобно для локальной проверки.
