"""Заполнение БД из Excel (однократно; повторный запуск не дублирует данные)."""
from __future__ import annotations

from sqlalchemy.orm import Session

from .config import DEMO_PASSWORD, DEMO_USERNAME
from .models import (
    CookingStep,
    Recipe,
    RecipeEntity,
    RecipeIngredient,
    RecipeRelation,
    User,
)
from .security import hash_password
from .seed import load_excel


def seed_demo_user(db: Session) -> User:
    user = db.query(User).filter(User.username == DEMO_USERNAME).first()
    if user is None:
        user = User(username=DEMO_USERNAME, password_hash=hash_password(DEMO_PASSWORD))
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


def seed_recipes(db: Session, force: bool = False) -> int:
    """Импортирует рецепты из Excel, если в БД их ещё нет. Возвращает кол-во добавленных."""
    if db.query(Recipe).count() > 0 and not force:
        return 0

    rows = load_excel()
    for row in rows:
        recipe = Recipe(
            name=row.name,
            description="",
            base_servings=row.base_servings,
            cooking_time=row.cooking_time,
            category=row.category,
            source=row.source,
            status="db",
            notes=row.notes,
            author="Аналитик (датасет v1.0)",
            raw_text=None,
            ingredients_text=row.ingredients_text,
            preparation_text=row.preparation_text,
            ingredients=[
                RecipeIngredient(
                    position=idx,
                    name=ing.name,
                    quantity=ing.quantity,
                    unit=ing.unit,
                    quantity_text=ing.quantity_text,
                )
                for idx, ing in enumerate(row.ingredients)
            ],
            steps=[
                CookingStep(step_number=s.step_number, instruction=s.instruction)
                for s in row.steps
            ],
            entities=[
                RecipeEntity(
                    entity_key=e.entity_key,
                    fragment=e.fragment,
                    start=e.start,
                    end=e.end,
                    type=e.type,
                    normalized=e.normalized,
                    note=e.note,
                    part=e.part,
                )
                for e in row.entities
            ],
            relations=[
                RecipeRelation(
                    relation_key=r.relation_key,
                    source_key=r.source_key,
                    relation_type=r.relation_type,
                    target_key=r.target_key,
                    note=r.note,
                )
                for r in row.relations
            ],
        )
        db.add(recipe)
    db.commit()
    return len(rows)


def seed_relations(db: Session) -> int:
    """Доливает связи из Excel для рецептов, у которых их ещё нет (для существующей БД)."""
    if db.query(RecipeRelation).count() > 0:
        return 0

    recipes = {r.name: r for r in db.query(Recipe).filter(Recipe.status == "db").all()}
    rows = load_excel()
    added = 0
    for row in rows:
        recipe = recipes.get(row.name)
        if recipe is None or not row.relations:
            continue
        for rel in row.relations:
            db.add(
                RecipeRelation(
                    recipe_id=recipe.id,
                    relation_key=rel.relation_key,
                    source_key=rel.source_key,
                    relation_type=rel.relation_type,
                    target_key=rel.target_key,
                    note=rel.note,
                )
            )
            added += 1
    db.commit()
    return added


def ensure_seeded(db: Session) -> None:
    """При старте приложения: демо-пользователь + рецепты, если БД пустая."""
    seed_demo_user(db)
    seed_recipes(db)
    seed_relations(db)


if __name__ == "__main__":
    from app.db import SessionLocal, init_db

    init_db()
    with SessionLocal() as session:
        seed_demo_user(session)
        added = seed_recipes(session)
        total = session.query(Recipe).count()
    print(f"Добавлено рецептов: {added}. Всего в БД: {total}.")
