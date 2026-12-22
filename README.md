# Книга рецептов блюд

Прототип: фронтенд React + TypeScript (Vite) и бэкенд FastAPI + SQLite.

## Запуск одной командой

```bash
npm install
npm run dev
```

`npm run dev` поднимает оба процесса одновременно:

- бэкенд — http://127.0.0.1:3000 (Swagger: http://127.0.0.1:3000/docs)
- фронтенд — http://localhost:5173

При первом запуске бэкенд сам создаёт `backend/.venv`, ставит Python-зависимости
и затем запускает FastAPI. Команду становится доступна повторно без повторной установки.

**Что нужно на машине:** Node.js 20+ и Python 3.11+ с доступом в интернет
(для первой установки пакетов).

Фронт в dev обращается к API по относительному пути `/api` — Vite проксирует
запросы на бэкенд (`vite.config.ts`), поэтому CORS при локальной разработке не мешает.
Адрес можно переопределить переменной `VITE_API_URL`.

## Структура

```
backend/          FastAPI-приложение
  app/
    config.py     настройки и пути
    db.py         подключение SQLAlchemy к SQLite
    models.py     модели БД
    main.py       точка входа FastAPI
  requirements.txt
  run.py          лаунчер: venv + uvicorn
src/              фронтенд (React + TypeScript)
стартовая информация/  ТЗ, отчёты, датасет Recipes_v1.0 .xlsx
```

## API

| Метод | URL | Описание |
|---|---|---|
| GET | `/api/health` | проверка живости |
| GET | `/api/recipes?search=&category=&limit=&offset=` | список (`{recipes, total}`) |
| GET | `/api/recipes/categories` | список категорий (`{categories}`) |
| GET | `/api/recipes/:id` | рецепт с ингредиентами, шагами, сущностями (`{recipe}`) |
| POST | `/api/recipes` | создать рецепт; тело `{title, category, rawText}` (`{recipe}`, 201) |
| PUT | `/api/recipes/:id` | частично обновить (name, category, cookingTime, baseServings, image, description, rawText) |
| DELETE | `/api/recipes/:id` | удалить (`{deleted: true}`) |
| POST | `/api/uploads/image` | загрузить изображение (multipart `file`, нужен токен) → `{url, filename}` |
| GET | `/api/uploads/image/{filename}` | отдать загруженное изображение |
| POST | `/api/analyze` | анализ текста по ТЗ (4 шага) → `{step1_clean, step2_entities, step3_conditions, step4_conflicts}` |

Изображения хранятся в `backend/data/uploads/`, в рецепте — URL вида
`/api/uploads/image/<hex>.png`.

### Анализ текста (ТЗ)

Реализованы 4 шага алгоритма из ТЗ: отбрасывание несущественного, выявление
сущностей и намерений, правила «Если → То», противоречия. Подробности —
[`docs/ANALYSIS.md`](docs/ANALYSIS.md).

При сохранении рецепта анализ выполняется автоматически; результаты
(`entities`, `analysisRules`, `analysisConflicts`) сохраняются в БД и
показываются на детальной странице в блоке «Анализ текста».

`POST`/`PUT` разбирают `rawText` (rule-based парсер): строки ингредиентов
(«Молоко — 500 мл», «Соль — по вкусу»), нумерованные шаги, из шагов извлекаются
длительность и температура.

### Авторизация

JWT (HS256), заголовок `Authorization: Bearer <token>`.

| Метод | URL | Описание |
|---|---|---|
| POST | `/api/auth/register` | `{username, password}` → 201 `{token, user}`; 409 если имя занято |
| POST | `/api/auth/login` | `{username, password}` → `{token, user}`; 401 при неверных данных |
| GET | `/api/auth/me` | текущий пользователь (нужен токен) |
| POST | `/api/auth/logout` | клиент удаляет токен |

Права: `POST /api/recipes` требует авторизации (автор = текущий пользователь);
`PUT`/`DELETE` — только автор рецепта; рецепты из базы (сид) не редактируются.
Демо-пользователь: `demo` / `demo123`.

Ошибки приходят как `{"message": "..."}`.

## Данные

При первом старте бэкенд сам загружает 20 рецептов из
`стартовая информация/Recipes_v1.0 .xlsx` (листы `Рецепты`, `Сущности`,
`Шаги приготовления`) и создаёт демо-пользователя `demo` / `demo123`.
Повторный запуск ничего не дублирует. Ручной перезапуск сидинга:

```bash
npm run seed
```

## Настройки (переменные окружения)

| Переменная | По умолчанию |
|---|---|
| `RECIPEBOOK_HOST` | `127.0.0.1` |
| `RECIPEBOOK_PORT` | `3000` |
| `RECIPEBOOK_DB` | `backend/data/recipebook.db` |
| `RECIPEBOOK_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` |
| `RECIPEBOOK_JWT_SECRET` | dev-секрет (замените в проде) |
