# Планировщик подарков — сервер

Курсовая работа по DevOps. Сервер хранит подарки, получателей, поводы, стоимость и статусы. Поддерживаются создание, редактирование, удаление, поиск, фильтры и подсчёт бюджета.

Стек: Django, Django REST Framework, SQLite, drf-spectacular.

## Запуск

Docker-образ: `ghcr.io/soowia/gift-planner-api:latest`.

```sh
docker run -d --name gift-planner -p 127.0.0.1:8001:8000 -v gift-planner-data:/data ghcr.io/soowia/gift-planner-api:latest
```

API: [http://localhost:8001/api/v1/](http://localhost:8001/api/v1/). Swagger: [http://localhost:8001/docs/](http://localhost:8001/docs/). Проверка готовности: `/health/ready/`.

[Интерфейс](https://soowia.github.io/gift-planner-web/) · [Статическая документация](https://soowia.github.io/gift-planner-api/).

В интерфейсе указать адрес `http://localhost:8001`.

Для сборки своего образа из папки проекта:

```sh
docker build -t gift-planner-api:local .
python scripts/test_container.py --image gift-planner-api:local
```

Вторая команда проверяет API и сохранение данных при пересоздании контейнера в отдельном временном volume.

## Локальная разработка

Python 3.13:

```sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 127.0.0.1:8001
```

## API

- `GET /api/v1/gifts/` — список, параметры `search`, `recipient`, `status`.
- `POST /api/v1/gifts/` — создать подарок.
- `GET /api/v1/gifts/{id}/` — получить подарок.
- `PUT`, `PATCH`, `DELETE /api/v1/gifts/{id}/` — изменить или удалить.
- `GET /api/v1/summary/` — бюджет и счётчики; поддерживает те же фильтры.

Обязательные поля: `name`, `recipient`, `occasion`, `price_kopecks`. Статус по умолчанию — `planned`; также доступны `bought` и `given`. Любой из трёх статусов можно выбрать при редактировании.

Стоимость передаётся целым числом копеек от 0 до 1 000 000 000. Общий бюджет — сумма всех выбранных подарков. Осталось купить — сумма `planned`. Уже куплено — сумма `bought` и `given`.

Поиск работает по названию, получателю и поводу, включая кириллицу без учёта регистра. Фильтры объединяются условием И. Список возвращается JSON-массивом от новых записей к старым.

Начальная база пустая. Изменения хранятся в SQLite; при Docker-запуске файл находится в `/data/gifts.sqlite3`. Авторизация не предусмотрена: это общий учебный планировщик для локального запуска.

## Проверки и публикация

```sh
python manage.py test
python manage.py makemigrations --check --dry-run
python manage.py spectacular --file docs/openapi.yml --validate --fail-on-warn
python scripts/build_docs.py
```

В Pull Request запускаются тесты, проверка миграций и схемы API. После изменения `main` успешные тесты открывают два задания: публикацию Swagger UI в GitHub Pages и сборку/проверку Docker-образа с публикацией в GHCR. Теги образа: `latest` и `sha-<SHA коммита>`.

В Settings → Pages источник — GitHub Actions. Пакет `gift-planner-api` в GHCR должен иметь видимость Public, чтобы преподаватель мог скачать его без входа.

Переменные окружения: `DATABASE_PATH` — путь к SQLite, `ALLOWED_HOSTS` — допустимые имена хоста через запятую, `CORS_ALLOWED_ORIGINS` — адреса разрешённых интерфейсов через запятую. По умолчанию разрешены `https://soowia.github.io` и локальные порты Vite 5173/4173.

Отчёт по курсовой — [REPORT.md](REPORT.md).
