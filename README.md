# Класс Наили — сайт на Django

Сайт для дошкольников и школьников: домашние задания со сдачей работ, тесты,
мини-игры, учебники и методички, книжная полка, дневник ученика и кабинет учителя.

## Роли

| Роль | Кто это | Что может |
|---|---|---|
| Гость | любой посетитель | смотреть задания, книги, играть, проходить тесты |
| Ученик | зарегистрировался на сайте | сдавать работы, скачивать методички, видеть оценки в «Дневнике», сохранять результаты тестов |
| Учитель | пользователь в группе «Учителя» | кабинет учителя: задания, проверка работ, методички, список пользователей, `/admin/` |
| Главный админ | суперпользователь | всё, плюс назначать и снимать учителей |

Тесты (вопросы и ответы) и книги редактируются в `/admin/` (в кабинете — пункт «Тесты и книги»).

## Структура проекта

```
config/             настройки и главные адреса сайта
school/
  models.py         таблицы базы: задания, работы, методички, книги, тесты
  views.py          страницы для всех (задания, тесты, книги, дневник...)
  teacher_views.py  кабинет учителя
  roles.py          кто учитель, кто ученик, проверки прав
  forms.py          формы (регистрация, сдача работы, новое задание...)
  admin.py          настройки стандартной админки /admin/
  tests.py          автотесты
  management/commands/seed_demo.py   демо-данные
templates/          HTML-шаблоны страниц
static/css, js      дизайн и анимации
deploy/             файлы для сервера (служба systemd и блок для Caddy)
```

## Запуск на своём компьютере (Windows)

Все команды выполняются в терминале VS Code, открытом в папке проекта.

```powershell
# 1. Виртуальное окружение — отдельная «коробка» для библиотек проекта
python -m venv .venv
.venv\Scripts\activate

# 2. Установка Django
pip install -r requirements.txt

# 3. Создание базы данных
python manage.py migrate

# 4. Демо-данные: книги, тесты, задания
python manage.py seed_demo

# 5. Главный админ (логин и пароль придумай сам)
python manage.py createsuperuser

# 6. Запуск
python manage.py runserver
```

Открой http://127.0.0.1:8000. Кабинет учителя — http://127.0.0.1:8000/kabinet/,
стандартная админка — http://127.0.0.1:8000/admin/.

Если PowerShell пишет, что запуск скриптов запрещён, выполни один раз:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

Автотесты: `python manage.py test`.

## Как назначить учителя

1. Учитель регистрируется на сайте как обычный пользователь.
2. Главный админ заходит в Кабинет → Пользователи и нажимает «Сделать учителем».

## База данных

| Где | База | Как включается |
|---|---|---|
| Свой компьютер | SQLite, файл `db.sqlite3` | сама, настраивать ничего не нужно |
| Сервер | PostgreSQL | `DJANGO_DB_ENGINE=postgres` в `.env` |

Параметры PostgreSQL тоже берутся из `.env`: `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`,
`POSTGRES_HOST` (по умолчанию `127.0.0.1`) и `POSTGRES_PORT` (по умолчанию `5432`).
Образец — в `.env.example`. Настоящий пароль хранится только в `.env` на сервере, в Git он не попадает.

После изменения моделей (`school/models.py`) нужны две команды: `python manage.py makemigrations`
создаёт файл миграции, `python manage.py migrate` применяет его к базе.

## Деплой на сервер

Коротко (подробно разберём по шагам):

1. Код на сервере лежит в `/opt/nailateacher`, работает от отдельного пользователя `nailateacher`.
2. `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
3. Создать `.env` по образцу `.env.example` (секретный ключ: `python3 -c "import secrets; print(secrets.token_urlsafe(50))"`).
4. Создать в PostgreSQL роль и базу `nailateacher`, вписать их параметры в `.env`.
5. `migrate`, `collectstatic`, `seed_demo`, `createsuperuser`.
6. Служба: `deploy/nailateacher.service` → `/etc/systemd/system/`, затем `systemctl enable --now nailateacher`.
7. Caddy: заменить блок сайта на `deploy/Caddyfile.snippet`, затем `systemctl reload caddy`.

### Резервные копии

Регулярно копируй базу и папку `media/`: в них все задания и работы учеников. На сервере, от root:

```bash
mkdir -p /root/backups
# база PostgreSQL
sudo -u postgres pg_dump -Fc nailateacher > /root/backups/nailateacher-$(date +%F-%H%M).dump
# загруженные файлы
tar -czf /root/backups/media-$(date +%F-%H%M).tar.gz -C /opt/nailateacher media
```
