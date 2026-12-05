# ИС «Аэропорт» (ЛР № 4, вариант 20)

Django + PostgreSQL. Реализовано по ТЗ: рейсы, посадки, вылеты, поиск, справки в PDF,
роли, админ-панель, журнал действий.

## Запуск

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**Вариант 1. PostgreSQL** (по ТЗ):

```sql
CREATE USER airport WITH PASSWORD 'airport';
CREATE DATABASE airport OWNER airport;
```
```bash
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```
Параметры БД меняются переменными окружения: `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`.

**Вариант 2. Быстро, без PostgreSQL** (SQLite): перед командами выполните
`export USE_SQLITE=1` (Windows PowerShell: `$env:USE_SQLITE="1"`).

Сайт: http://127.0.0.1:8000/ · Админ-панель: http://127.0.0.1:8000/admin/

## Учебные пользователи (после seed_demo)

| Логин | Пароль | Роль |
| --- | --- | --- |
| admin | admin12345 | Администратор (сайт + админ-панель) |
| operator | operator12345 | Оператор расписания |
| viewer | viewer12345 | Сотрудник справочной службы |

Смените пароли перед любым сетевым размещением.

## Тесты (сценарии Т01–Т06 из ТЗ)

```bash
python manage.py test
```

## Структура

- `airport/models.py` — модели и ограничения БД (уникальность, CHECK, PROTECT, внешние ключи)
- `airport/forms.py` — валидация (дни недели, дубликаты, цена, посадки)
- `airport/views.py` — страницы, проверка роли на каждый запрос, поиск, PDF
- `airport/admin.py` — админ-панель Django
- `airport/tests.py` — приёмочные тесты
- `scripts/backup.sh` — ежедневная резервная копия (cron), хранение 7 дней

## Продакшен (HTTPS)

`DEBUG=0 SECRET_KEY=... ALLOWED_HOSTS=example.kz`, затем `python manage.py collectstatic`,
запуск через `gunicorn config.wsgi` за nginx с HTTPS. При `DEBUG=0` включаются защищённые cookie.

## Права ролей

| Роль | Права |
| --- | --- |
| Сотрудник справочной службы | просмотр, поиск, карточка, PDF-справка |
| Оператор расписания | + добавление и изменение рейсов и вылетов, архив |
| Администратор | всё + пользователи, справочники, админ-панель |
