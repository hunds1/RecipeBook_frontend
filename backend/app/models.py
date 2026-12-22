"""SQLAlchemy-модели БД RecipeBook."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    recipes: Mapped[list["Recipe"]] = relationship(back_populates="author_user")


class Recipe(Base):
    __tablename__ = "recipes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    base_servings: Mapped[int] = mapped_column(Integer, default=4)
    cooking_time: Mapped[str] = mapped_column(String(64), default="")
    category: Mapped[str] = mapped_column(String(64), default="Без категории")
    image: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    source: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="db")  # db | user
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    author: Mapped[str | None] = mapped_column(String(128), nullable=True)
    author_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    ingredients_text: Mapped[str] = mapped_column(Text, default="")
    preparation_text: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    author_user: Mapped[User | None] = relationship(back_populates="recipes")
    ingredients: Mapped[list["RecipeIngredient"]] = relationship(
        back_populates="recipe", cascade="all, delete-orphan", order_by="RecipeIngredient.position"
    )
    steps: Mapped[list["CookingStep"]] = relationship(
        back_populates="recipe", cascade="all, delete-orphan", order_by="CookingStep.step_number"
    )
    entities: Mapped[list["RecipeEntity"]] = relationship(
        back_populates="recipe", cascade="all, delete-orphan", order_by="RecipeEntity.id"
    )
    relations: Mapped[list["RecipeRelation"]] = relationship(
        back_populates="recipe", cascade="all, delete-orphan", order_by="RecipeRelation.id"
    )
    analysis_rules: Mapped[list["AnalysisRule"]] = relationship(
        back_populates="recipe", cascade="all, delete-orphan", order_by="AnalysisRule.id"
    )
    analysis_conflicts: Mapped[list["AnalysisConflict"]] = relationship(
        back_populates="recipe", cascade="all, delete-orphan", order_by="AnalysisConflict.id"
    )


class RecipeIngredient(Base):
    __tablename__ = "recipe_ingredients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer, default=0)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    quantity: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    quantity_text: Mapped[str | None] = mapped_column(String(255), nullable=True)

    recipe: Mapped[Recipe] = relationship(back_populates="ingredients")


class CookingStep(Base):
    __tablename__ = "cooking_steps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.id", ondelete="CASCADE"), index=True)
    step_number: Mapped[int] = mapped_column(Integer, default=1)
    instruction: Mapped[str] = mapped_column(Text, nullable=False)
    duration: Mapped[str | None] = mapped_column(String(64), nullable=True)
    temperature: Mapped[str | None] = mapped_column(String(64), nullable=True)

    recipe: Mapped[Recipe] = relationship(back_populates="steps")


class RecipeEntity(Base):
    """Сущности ручной разметки (для подсветки текста на детальной странице)."""

    __tablename__ = "recipe_entities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.id", ondelete="CASCADE"), index=True)
    entity_key: Mapped[str | None] = mapped_column(String(64), nullable=True)  # R001_E001
    fragment: Mapped[str] = mapped_column(String(512), nullable=False)
    start: Mapped[int] = mapped_column(Integer, nullable=False)
    end: Mapped[int] = mapped_column(Integer, nullable=False)
    type: Mapped[str] = mapped_column(String(32), nullable=False)
    normalized: Mapped[str] = mapped_column(String(512), default="")
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    part: Mapped[str] = mapped_column(String(16), default="preparation")  # ingredients | preparation

    recipe: Mapped[Recipe] = relationship(back_populates="entities")

    __table_args__ = (UniqueConstraint("recipe_id", "entity_key", name="uq_entity_recipe_key"),)


class RecipeRelation(Base):
    """Связи разметки (лист «Связи»): действие -> продукт, HAS_STATE и т.п."""

    __tablename__ = "recipe_relations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.id", ondelete="CASCADE"), index=True)
    relation_key: Mapped[str] = mapped_column(String(64), nullable=False)  # R001_L001
    source_key: Mapped[str] = mapped_column(String(64), nullable=False)    # R001_E004
    relation_type: Mapped[str] = mapped_column(String(64), nullable=False)  # ACTS_ON
    target_key: Mapped[str] = mapped_column(String(64), nullable=False)    # R001_E003
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (UniqueConstraint("recipe_id", "relation_key", name="uq_relation_recipe_key"),)

    recipe: Mapped[Recipe] = relationship(back_populates="relations")


class AnalysisRule(Base):
    """Правило «Если → То», извлечённое шагом 3 анализа текста."""

    __tablename__ = "analysis_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.id", ondelete="CASCADE"), index=True)
    if_clause: Mapped[str] = mapped_column(Text, nullable=False)
    then_clause: Mapped[str] = mapped_column(Text, nullable=False)
    sentence: Mapped[str] = mapped_column(Text, default="")
    marker: Mapped[str] = mapped_column(String(64), default="")
    confidence: Mapped[float] = mapped_column(Float, default=0.6)

    recipe: Mapped[Recipe] = relationship(back_populates="analysis_rules")


class AnalysisConflict(Base):
    """Противоречие (расхождение фактов), найденное шагом 4 анализа текста."""

    __tablename__ = "analysis_conflicts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.id", ondelete="CASCADE"), index=True)
    type: Mapped[str] = mapped_column(String(64), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(16), default="warning")
    details_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    recipe: Mapped[Recipe] = relationship(back_populates="analysis_conflicts")
