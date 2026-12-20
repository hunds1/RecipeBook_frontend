"""Генерация отчёта о работе бэкенда (DOCX) для защиты проекта."""
from __future__ import annotations

import sqlite3
import sys
from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Cm

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
PROJECT_DIR = BACKEND_DIR.parent
DB_PATH = BACKEND_DIR / "data" / "recipebook.db"
OUT = PROJECT_DIR / "docs" / "Отчет_бэкенд.docx"

SCREENSHOTS = PROJECT_DIR / "docs" / "screenshots"


def _set_font(run, name: str, size: float, bold: bool = False, italic: bool = False) -> None:
    """Явно задаёт шрифт/размер/начертание run (включая eastAsia)."""
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = rpr.makeelement(qn("w:rFonts"), {})
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), name)
    rfonts.set(qn("w:hAnsi"), name)
    rfonts.set(qn("w:eastAsia"), name)
    rfonts.set(qn("w:cs"), name)


def _font(doc: Document) -> None:
    """Основной текст: Times New Roman 14, интервал 1.5, по ширине."""
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(14)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    style.paragraph_format.space_after = Pt(6)
    style.paragraph_format.line_spacing = 1.5
    style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


def h(doc: Document, text: str, level: int = 1) -> None:
    p = doc.add_heading(text, level=level)
    for run in p.runs:
        run.font.color.rgb = RGBColor(0x1F, 0x2A, 0x44)
        _set_font(run, "Times New Roman", 14 if level >= 3 else 16 if level == 2 else 18, bold=True)
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5


def p(doc: Document, text: str, bold: bool = False) -> None:
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    par.paragraph_format.line_spacing = 1.5
    run = par.add_run(text)
    _set_font(run, "Times New Roman", 14, bold=bold)


def bullet(doc: Document, text: str) -> None:
    par = doc.add_paragraph(style="List Bullet")
    par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    par.paragraph_format.line_spacing = 1.5
    run = par.add_run(text)
    _set_font(run, "Times New Roman", 14)


def code(doc: Document, text: str) -> None:
    """Код/консольные команды: Courier New 12."""
    for line in text.split("\n"):
        par = doc.add_paragraph()
        run = par.add_run(line if line else " ")
        _set_font(run, "Courier New", 12)
        par.paragraph_format.space_after = Pt(0)
        par.paragraph_format.line_spacing = 1.5
        par.alignment = WD_ALIGN_PARAGRAPH.LEFT


def table(doc: Document, headers: list[str], rows: list[list[str]], widths: list[float] | None = None) -> None:
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, htxt in enumerate(headers):
        cell = t.rows[0].cells[i]
        run = cell.paragraphs[0].add_run(htxt)
        _set_font(run, "Times New Roman", 12, bold=True)
        cell.paragraphs[0].paragraph_format.line_spacing = 1.5
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            run = cells[i].paragraphs[0].add_run(str(val))
            _set_font(run, "Times New Roman", 12)
            cells[i].paragraphs[0].paragraph_format.line_spacing = 1.5
    if widths:
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Cm(w)
    doc.add_paragraph()


def screenshot(doc: Document, filename: str, caption: str) -> None:
    """Вставляет скриншот, если файл существует (docs/screenshots/<filename>)."""
    path = SCREENSHOTS / filename
    if not path.exists():
        par = doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = par.add_run(f"[Скриншот: {caption} — положить файл docs/screenshots/{filename}]")
        _set_font(run, "Times New Roman", 12, italic=True)
        run.font.color.rgb = RGBColor(0x88, 0x88, 0x88)
        return
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.add_run().add_picture(str(path), width=Cm(16))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run(caption)
    _set_font(r, "Times New Roman", 12, italic=True)


def db_counts() -> dict[str, int]:
    conn = sqlite3.connect(DB_PATH)
    try:
        counts = {}
        for t in (
            "recipes", "recipe_ingredients", "cooking_steps", "recipe_entities",
            "recipe_relations", "analysis_rules", "analysis_conflicts", "users",
        ):
            counts[t] = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        return counts
    finally:
        conn.close()


def main() -> None:
    c = db_counts()
    doc = Document()
    _font(doc)
    for section in doc.sections:
        section.top_margin = Cm(2)
        section.bottom_margin = Cm(2)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(1.5)

    # ---- Титульный лист ----
    for _ in range(3):
        doc.add_paragraph()
    for line in (
        "МИНОБРНАУКИ РОССИИ",
        "ФГАОУ ВО «Уральский федеральный университет имени первого Президента России Б.Н. Ельцина»",
        "Институт радиоэлектроники и информационных технологий",
    ):
        par = doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = par.add_run(line)
        _set_font(r, "Times New Roman", 14)
    doc.add_paragraph()
    for _ in range(2):
        doc.add_paragraph()
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title.add_run("ОТЧЁТ О РАБОТЕ БЭКЕНД-РАЗРАБОТЧИКА")
    _set_font(r, "Times New Roman", 20, bold=True)
    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = sub.add_run("Проект «Книга рецептов блюд»")
    _set_font(r, "Times New Roman", 16)
    doc.add_paragraph()
    doc.add_paragraph()
    for _ in range(4):
        doc.add_paragraph()
    p(doc, "Выполнил: Долганов Никита Сергеевич, backend-разработчик")
    p(doc, "Группа: РИМ-150910")
    p(doc, "Главный куратор проекта: Аксенов Константин Александрович")
    doc.add_paragraph()
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = par.add_run(f"Екатеринбург, {date.today().year}")
    _set_font(r, "Times New Roman", 14)
    doc.add_page_break()

    # ---- Содержание ----
    h(doc, "Содержание", 1)
    for line in [
        "1. Общая информация о проекте",
        "2. Реализованные функции",
        "3. Архитектура и структура проекта",
        "4. Структура базы данных",
        "5. REST API",
        "6. Анализ текста рецептов (4 шага по ТЗ)",
        "7. Авторизация и разграничение прав",
        "8. Запуск проекта",
        "9. Проверка работоспособности",
        "10. Пример результата обработки рецепта",
        "11. Результаты оценки качества",
        "12. Команды и скрипты",
        "13. Выводы",
        "Приложение: список скриншотов",
    ]:
        p(doc, line)
    doc.add_page_break()

    # ---- 1 ----
    h(doc, "1. Общая информация о проекте", 1)
    p(doc, "Проект «Книга рецептов блюд» (задание 2026_Б2628) — прототип "
           "интеллектуальной системы приготовления пищи. Система позволяет хранить рецепты "
           "(ингредиенты, технология приготовления, порции), пересчитывать количества "
           "ингредиентов под планируемое число порций, создавать и редактировать рецепты, "
           "а также автоматически анализировать текст рецептов.")
    p(doc, "Задача бэкенд-разработчика — реализовать серверную часть: REST API, хранение "
           "данных (SQL + Python), модуль анализа текста рецептов по 4 шагам алгоритма из ТЗ, "
           "импорт размеченного набора данных аналитика, авторизацию пользователей и "
           "загрузку изображений.")
    p(doc, "Выбранный стек (согласно отчёту 1-й итерации): Python 3.12, FastAPI, SQLite, "
           "SQLAlchemy 2, Natasha (НС/морфология). Фронтенд — React + TypeScript (Vite) — "
           "выполнялся тимлидом; взаимодействие с бэкендом — по REST/JSON.")

    # ---- 2 ----
    h(doc, "2. Реализованные функции", 1)
    functions = [
        ("Хранение рецептов", "Таблицы БД: recipes, recipe_ingredients, cooking_steps, recipe_entities, recipe_relations, analysis_rules, analysis_conflicts, users."),
        ("Импорт данных аналитика", "Загрузка Excel-датасета Recipes_v1.0 (20 рецептов, 1531 сущность, 1258 связей, 150 шагов) в SQLite. Сидинг выполняется автоматически при первом старте и не дублирует данные."),
        ("CRUD рецептов", "GET /api/recipes (поиск, фильтр по категориям, limit/offset), GET /api/recipes/{id}, POST, PUT, DELETE."),
        ("Пересчёт порций", "Хранится baseServings; фронт пересчитывает ингредиенты по коэффициенту K = требуемые / базовые. Текстовые количества («по вкусу») не пересчитываются."),
        ("Парсинг сырого текста", "POST /api/parse — разбор текста на ингредиенты и шаги (кнопка «Разобрать текст» на фронте). Перед разбором применяется шаг 1 (отбрасываются «Приятного аппетита!», ссылки и т.п.). Текст можно вставлять одной строкой или с переносами."),
        ("Анализ текста (4 шага ТЗ)", "Шаг 1 — отбрасывание несущественного; шаг 2 — сущности и намерения (Natasha); шаг 3 — правила «Если → То»; шаг 4 — противоречия."),
        ("Эксперимент с очередностью шагов", "Реализованы порядки 1234/2134/1324/4231; принят 1234 (очистка до извлечения сущностей)."),
        ("Авторизация", "JWT (HS256), регистрация, вход, /me, выход; права на редактирование/удаление — только автор."),
        ("Загрузка изображений", "POST /api/uploads/image (multipart, до 5 МБ), выдача GET /api/uploads/image/{filename}."),
        ("Оценка качества", "evaluate.py — precision/recall/F1 на ручной разметке аналитика; experiment_order.py — сравнение порядков."),
        ("Документация", "README.md, docs/ANALYSIS.md, docs/ПРОВЕРКА.md, backend/schema.sql, Swagger."),
    ]
    table(doc, ["Функция", "Описание"], [[a, b] for a, b in functions], widths=[6, 10])

    # ---- 3 ----
    h(doc, "3. Архитектура и структура проекта", 1)
    p(doc, "Архитектура — локальное веб-приложение: клиент (React) → REST API (FastAPI) → "
           "SQLite (SQLAlchemy), модуль анализа текста (Natasha + правила).")
    screenshot(doc, "01-architecture.png", "Рис. 1. Схема взаимодействия компонентов")
    p(doc, "Структура проекта:")
    code(doc, """RecipeBook/
├─ backend/                 серверная часть
│  ├─ app/
│  │  ├─ main.py            точка входа FastAPI, CORS, обработка ошибок
│  │  ├─ config.py          настройки (порт, пути, JWT-секрет)
│  │  ├─ db.py              подключение SQLAlchemy к SQLite
│  │  ├─ models.py          модели БД (8 таблиц)
│  │  ├─ schemas.py         маппинг ORM → JSON контракта фронтенда
│  │  ├─ security.py        хеш пароля (PBKDF2), JWT
│  │  ├─ seed.py            разбор Excel-датасета
│  │  ├─ db_seed.py         сидинг (рецепты, связи, пользователь)
│  │  ├─ parser.py          rule-based парсинг сырого текста
│  │  ├─ analysis/          модуль анализа текста (4 шага)
│  │  │  ├─ step1_clean.py
│  │  │  ├─ step2_entities.py   (rule-based fallback)
│  │  │  ├─ step2_nlp.py        (Natasha)
│  │  │  ├─ step3_conditions.py
│  │  │  ├─ step4_conflicts.py
│  │  │  ├─ pipeline.py
│  │  │  └─ order_experiment.py
│  │  ├─ analysis_persist.py
│  │  └─ routers/           auth.py, recipes.py, uploads.py, analyze.py, parse.py
│  ├─ data/                 SQLite-файл и загруженные изображения
│  ├─ requirements.txt
│  ├─ run.py                лаунчер (venv + uvicorn)
│  ├─ seed.py               ручной сидинг
│  ├─ schema.sql            SQL-скрипт структуры БД
│  ├─ evaluate.py           оценка качества шага 2
│  └─ experiment_order.py   эксперимент с очередностью
├─ src/                     фронтенд (React+TS)
├─ docs/                    документация и отчёт
├─ package.json             npm run dev (backend + frontend)
└─ README.md""")

    # ---- 4 ----
    h(doc, "4. Структура базы данных", 1)
    p(doc, "СУБД — SQLite 3. Всего 8 таблиц. При удалении рецепта связанные строки "
           "удаляются каскадно (ON DELETE CASCADE). Полный SQL-скрипт — backend/schema.sql.")
    schema_rows = [
        ("users", "пользователи: id, username, password_hash, created_at"),
        ("recipes", "рецепты: id, name, description, base_servings, cooking_time, category, image, source, status (db/user), notes, author, author_id → users, raw_text, ingredients_text, preparation_text, created_at"),
        ("recipe_ingredients", "ингредиенты: id, recipe_id → recipes, position, name, quantity, unit, quantity_text"),
        ("cooking_steps", "шаги: id, recipe_id → recipes, step_number, instruction, duration, temperature"),
        ("recipe_entities", "сущности (разметка/НС): id, recipe_id → recipes, entity_key, fragment, start, end, type, normalized, note, part (ingredients/preparation)"),
        ("recipe_relations", "связи разметки: id, recipe_id, relation_key, source_key, relation_type, target_key, note"),
        ("analysis_rules", "правила «Если → То»: id, recipe_id, if_clause, then_clause, sentence, marker, confidence"),
        ("analysis_conflicts", "противоречия: id, recipe_id, type, message, severity, details_json"),
    ]
    table(doc, ["Таблица", "Назначение и поля"], [[a, b] for a, b in schema_rows], widths=[4, 12])
    p(doc, f"Текущее наполнение БД: рецептов — {c['recipes']} (20 из Excel + пользовательские), "
           f"ингредиентов — {c['recipe_ingredients']}, шагов — {c['cooking_steps']}, "
           f"сущностей — {c['recipe_entities']}, связей — {c['recipe_relations']}, "
           f"правил — {c['analysis_rules']}, противоречий — {c['analysis_conflicts']}, "
           f"пользователей — {c['users']}.")
    screenshot(doc, "02-db.png", "Рис. 2. Таблицы БД (SQLite)")

    # ---- 5 ----
    h(doc, "5. REST API", 1)
    p(doc, "Базовый путь — /api. Формат ошибок — {\"message\": \"...\"}. Swagger: http://127.0.0.1:3000/docs.")
    api_rows = [
        ("GET", "/api/recipes?search=&category=&limit=&offset=", "список рецептов {recipes, total}"),
        ("GET", "/api/recipes/categories", "список категорий {categories}"),
        ("GET", "/api/recipes/{id}", "рецепт с ингредиентами, шагами, сущностями, правилами, противоречиями {recipe}"),
        ("POST", "/api/recipes", "создать рецепт (нужен токен): {title, category, rawText, cookingTime, baseServings, image, description, ingredients?, steps?} → 201 {recipe}"),
        ("PUT", "/api/recipes/{id}", "частично обновить (только автор) → {recipe}"),
        ("DELETE", "/api/recipes/{id}", "удалить (только автор) → {deleted: true}"),
        ("POST", "/api/auth/register", "{username, password} → 201 {token, user}"),
        ("POST", "/api/auth/login", "{username, password} → {token, user}"),
        ("GET", "/api/auth/me", "текущий пользователь (нужен токен)"),
        ("POST", "/api/auth/logout", "выход"),
        ("POST", "/api/uploads/image", "загрузить изображение (multipart file, нужен токен) → {url, filename}"),
        ("GET", "/api/uploads/image/{filename}", "отдать изображение"),
        ("POST", "/api/parse", "{rawText} → {ingredients, steps, ingredientsText, preparationText}"),
        ("POST", "/api/analyze", "{rawText, engine?, order?, baseServings?, cookingTime?, ingredients?} → результат 4 шагов"),
        ("GET", "/api/health", "проверка доступности"),
    ]
    table(doc, ["Метод", "URL", "Описание"], [[a, b, c_] for a, b, c_ in api_rows], widths=[1.8, 5.5, 8.7])
    screenshot(doc, "03-swagger.png", "Рис. 3. Swagger UI (/docs)")

    # ---- 6 ----
    h(doc, "6. Анализ текста рецептов (4 шага по ТЗ)", 1)
    p(doc, "ТЗ: «Грубые шаги алгоритма при анализе входного фрагмента текста: "
           "1) отбрасывание несущественной информации; 2) выявление сущностей и намерений; "
           "3) выявление причинно-следственных связей для формулирования частей Если (…) и То (…); "
           "4) определение противоречий (расхождения фактов) для отсеивания при построении БЗ».")
    h(doc, "Шаг 1 — отбрасывание несущественного (step1_clean.py)", 2)
    p(doc, "Удаляются реклама и служебные фразы («Приятного аппетита!», «Совет: …», «Фото 1», "
           "«Источник: …»), ссылки, e-mail, хэштеги, лишние пробелы. Возвращается очищенный "
           "текст и список удалённых фрагментов с причиной.")
    h(doc, "Шаг 2 — сущности и намерения (step2_nlp.py, НС — Natasha)", 2)
    p(doc, "Natasha выполняет сегментацию, морфологический анализ (часть речи, лемма) и "
           "синтаксический разбор. На их основе распознаются: PRODUCT (существительные по "
           "словарю продуктов рецепта), ACTION (глаголы), QUANTITY, UNIT, DURATION, "
           "TEMPERATURE, SERVINGS, EQUIPMENT, STATE, FORM, READINESS, HEAT_LEVEL, "
           "QUANTITY_TEXT («по вкусу»), CONDITION, READINESS и др. Для каждого — "
           "фрагмент, позиции start/end (0-based, end исключительно, в пределах части "
           "текста ingredients/preparation), нормализованное значение. Намерения — "
           "действия с нормализованной формой. Если Natasha недоступна — автоматический "
           "откат на rule-based версию (step2_entities.py, словари + регулярки).")
    h(doc, "Шаг 3 — причинно-следственные связи «Если → То» (step3_conditions.py)", 2)
    p(doc, "Маркеры условия: «если», «когда», «как только», «пока», «до тех пор, пока», "
           "«при желании», «при необходимости». Правило содержит if, then, sentence, marker, "
           "confidence; неполные правила отбрасываются. На корпусе из 20 рецептов "
           "извлечено 11 правил.")
    h(doc, "Шаг 4 — противоречия (step4_conflicts.py)", 2)
    p(doc, "Проверки: разные температуры в тексте; сумма времени шагов больше общего времени "
           "рецепта; дубликаты ингредиентов с разным количеством; количество без единицы; "
           "единица без количества; «на N порций» в заголовке не совпадает с полем порций.")
    h(doc, "Эксперимент с очередностью", 2)
    p(doc, "Реализованы порядки 1234, 2134, 1324, 4231 (POST /api/analyze с полем order). "
           "На чистых текстах корпуса результаты совпадают (F1 = 0.82), но на текстах с шумом "
           "порядок 2134 даёт «сущности из шума» (например, из фразы «Совет: добавьте соль 5 г» "
           "извлекаются «добавьте», «соль», «5», «г»). Принят порядок 1234 — очистка строго "
           "до извлечения сущностей.")
    screenshot(doc, "04-analysis.png", "Рис. 4. Блок «Анализ текста» на детальной странице рецепта")
    screenshot(doc, "05-analyze-swagger.png", "Рис. 5. POST /api/analyze — пример ответа")

    # ---- 7 ----
    h(doc, "7. Авторизация и разграничение прав", 1)
    p(doc, "JWT (HS256, срок действия 7 дней) в заголовке Authorization: Bearer <token>. "
           "Пароли хранятся в виде хеша PBKDF2-HMAC-SHA256 (200 000 итераций) с солью. "
           "POST /api/recipes требует токен; PUT/DELETE — только автор рецепта; рецепты из "
           "базы (status=db) не редактируются. Демо-пользователь: demo / demo123.")
    screenshot(doc, "06-login.png", "Рис. 6. Окно входа/регистрации")

    # ---- 8 ----
    h(doc, "8. Запуск проекта", 1)
    p(doc, "Требования: Windows/Linux/macOS, Node.js 20+, Python 3.11+. Запуск одной командой:")
    code(doc, "cd C:\\dev\\RecipeBook\nnpm install\nnpm run dev")
    p(doc, "Команда npm run dev поднимает одновременно бэкенд (uvicorn, порт 3000) и фронтенд "
           "(Vite, порт 5173). При первом запуске бэкенд сам создаёт backend/.venv, ставит "
           "зависимости (включая natasha) и загружает рецепты из Excel в SQLite. "
           "Повторный запуск ничего не дублирует.")
    bullet(doc, "Фронтенд: http://127.0.0.1:5173 (или http://localhost:5173)")
    bullet(doc, "Swagger (API): http://127.0.0.1:3000/docs")
    bullet(doc, "Демо-пользователь: demo / demo123")
    bullet(doc, "Ручной сидинг: npm run seed; пересоздание БД: удалить backend/data/recipebook.db и запустить заново")
    p(doc, "Подробная инструкция — в docs/ПРОВЕРКА.md и README.md.")

    # ---- 9 ----
    h(doc, "9. Проверка работоспособности", 1)
    checks = [
        ("Запуск npm run dev", "оба процесса стартуют; фронт 5173, API 3000"),
        ("GET /api/health", "200 {\"status\":\"ok\"}"),
        ("GET /api/recipes", "200, total = 20 (плюс пользовательские)"),
        ("GET /api/recipes?search=борщ", "200, 1 рецепт"),
        ("GET /api/recipes/1", "200, 4 ингредиента, 9 шагов, 65 сущностей"),
        ("POST /api/recipes (без токена)", "401"),
        ("POST /api/recipes (с токеном)", "201, автор = demo"),
        ("PUT/DELETE чужого рецепта", "403"),
        ("POST /api/parse", "200, ингредиенты и шаги"),
        ("POST /api/analyze (engine=nlp)", "200, сущности, правила, противоречия"),
        ("POST /api/analyze (order=2134)", "200, metrics.entities_in_noise = 3"),
        ("tsc -b, vite build", "0 ошибок"),
    ]
    table(doc, ["Проверка", "Результат"], [[a, b] for a, b in checks], widths=[6, 10])

    # ---- 10 ----
    h(doc, "10. Пример результата обработки рецепта", 1)
    p(doc, "Исходный текст (вводится в поле «Сырой текст рецепта» в форме создания):", bold=True)
    code(doc, "Продукты (на 2 порции)\nМолоко — 500 мл\nМука — 200 г\nСоль — по вкусу\n\n"
              "Приготовление:\n1. Взбить яйца с сахаром 2 минуты.\n2. Когда тесто поднимется, "
              "выпекать 10 минут при 180 °C.\n3. Приятного аппетита!")
    p(doc, "Текст можно вставлять как с переносами строк, так и одной строкой — парсер сам "
           "разбивает его на ингредиенты и шаги.", bold=False)
    p(doc, "После нажатия «Разобрать текст» и сохранения рецепт получает:", bold=True)
    code(doc, "Ингредиенты:\n  Молоко — 500 мл\n  Мука — 200 г\n  Соль — по вкусу\n\n"
              "Шаги:\n  1. Взбить яйца с сахаром 2 минуты.      (duration: 2 минуты)\n"
              "  2. Когда тесто поднимется, выпекать 10 минут при 180 °C.  (duration: 10 минут, temperature: 180 °C)\n"
              "  3. Приятного аппетита!                     (при сохранении распознаётся как шаг, при анализе отбрасывается)")
    p(doc, "Результат анализа (POST /api/analyze, шаги 1–4):", bold=True)
    p(doc, "Шаг 1 (очистка): удалено «Приятного аппетита!» (реклама/служебная фраза).")
    p(doc, "Шаг 2 (сущности): «2 порции» — SERVINGS; «500» — QUANTITY; «мл» — UNIT; "
           "«200» — QUANTITY; «г» — UNIT; «по вкусу» — QUANTITY_TEXT; «Взбить» — ACTION; "
           "«яйца», «сахаром» — PRODUCT; «2 минуты» — DURATION; «поднимется», «выпекать» — "
           "ACTION; «10 минут» — DURATION; «180 °C» — TEMPERATURE.")
    p(doc, "Шаг 3 (условие): ЕСЛИ «Когда тесто поднимется» → ТО «выпекать 10 минут при 180 °C».")
    p(doc, "Шаг 4 (противоречия): для этого текста — нет. Пример с противоречием: дубликат "
           "«Мука — 200 г / Мука — 400 г» → «Ингредиент «мука» указан несколько раз с разным "
           "количеством»; «180 °C / 250 °C» → «В тексте указаны разные температуры».")
    screenshot(doc, "07-recipe-card.png", "Рис. 7. Карточка рецепта после обработки")
    screenshot(doc, "08-parse-form.png", "Рис. 8. Форма создания с кнопкой «Разобрать текст»")
    p(doc, "Пример из базы (R016, «Яблочный пирог»): 63 сущности ручной разметки "
           "аналитика (PRODUCT, QUANTITY, UNIT, ACTION и др.), 6 шагов. "
           "Позиции start/end совпадают с текстом — подсветка работает на детальной странице.")

    # ---- 11 ----
    h(doc, "11. Результаты оценки качества", 1)
    p(doc, "Оценка шага 2 (извлечение сущностей) на корпусе аналитика Recipes_v1.0 "
           "(1531 сущность ручной разметки). Матчинг — по пересечению позиций в пределах "
           "части текста.")
    table(doc, ["Метод", "Precision", "Recall", "F1"], [
        ["rule-based (словари + регулярки)", "0.938", "0.601", "0.732"],
        ["Natasha (НС)", "0.913", "0.745", "0.820"],
    ], widths=[8, 3, 3, 3])
    p(doc, "НС-метод повышает F1 за счёт полноты (лемматизация позволяет узнавать формы слов). "
           "Корпус: 20 рецептов, 1531 сущность; шаг 1 — 4 удалённых шумовых фрагмента; "
           "шаг 3 — 11 правил; шаг 4 — 0 противоречий на чистых текстах корпуса.")
    p(doc, "Числа воспроизводимы: backend/.venv/Scripts/python.exe backend/evaluate.py --method nlp")

    # ---- 12 ----
    h(doc, "12. Команды и скрипты", 1)
    code(doc, "npm run dev                              запуск (backend + frontend)\n"
              "npm run seed                             ручной сидинг из Excel\n"
              "npm run build                            сборка фронтенда\n"
              "python backend/run.py                    только бэкенд\n"
              "python backend/seed.py                   сидинг\n"
              "python backend/export_schema.py          обновить backend/schema.sql\n"
              "backend/.venv/Scripts/python.exe backend/evaluate.py --method nlp|rule\n"
              "backend/.venv/Scripts/python.exe backend/experiment_order.py")

    # ---- 13 ----
    h(doc, "13. Выводы", 1)
    p(doc, "Реализована серверная часть прототипа «Книга рецептов блюд»: REST API, "
           "SQLite-хранилище, импорт размеченного корпуса, авторизация, загрузка изображений "
           "и модуль анализа текста по 4 шагам ТЗ с НС-методом (Natasha) на шаге 2. "
           "Проведён эксперимент с очередностью шагов: показано, что очистка должна идти до "
           "извлечения сущностей (порядок 1234). На корпусе аналитика (1531 сущность) "
           "F1 извлечения сущностей составил 0.82 для НС-метода против 0.73 у правил. "
           "Проект запускается одной командой npm run dev.")

    # ---- Приложение ----
    h(doc, "Приложение: список скриншотов, которые нужно вставить в docs/screenshots/", 1)
    shots = [
        ("01-architecture.png", "Рис. 1. Схема взаимодействия компонентов (можно нарисовать или взять из отчёта 1-й итерации)"),
        ("02-db.png", "Рис. 2. Таблицы БД (например, вывод .tables в SQLite-клиенте или DB Browser for SQLite)"),
        ("03-swagger.png", "Рис. 3. Swagger UI с открытым GET /api/recipes"),
        ("04-analysis.png", "Рис. 4. Детальная страница рецепта — блок «Анализ текста» с подсветкой: открыть /recipe/1 (Борщ классический) или /recipe/23"),
        ("05-analyze-swagger.png", "Рис. 5. Swagger: POST /api/analyze с rawText из раздела 10 (секция step3_conditions — «Когда тесто поднимется» → «выпекать…»)"),
        ("06-login.png", "Рис. 6. Окно входа (кнопка «Войти» в шапке)"),
        ("07-recipe-card.png", "Рис. 7. Карточка рецепта, созданного из примера раздела 10"),
        ("08-parse-form.png", "Рис. 8. Форма создания рецепта: вставленный текст, нажата кнопка «Разобрать текст», заполненные блоки"),
    ]
    for fname, desc in shots:
        p(doc, f"• {fname} — {desc}")
    p(doc, "Скриншоты положить в docs/screenshots/ с указанными именами, затем пересгенерировать "
           "отчёт: python docs/build_report.py — картинки встанут в отчёт автоматически.")

    doc.save(OUT)
    print(f"Готово: {OUT}")


if __name__ == "__main__":
    sys.exit(main())
