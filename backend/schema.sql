-- ============================================================
--  Книга рецептов блюд — структура базы данных (SQLite)
--  Сгенерировано из backend/data/recipebook.db (SQLAlchemy-модели).
--  СУБД: SQLite 3.  Применение: sqlite3 recipebook.db < schema.sql
-- ============================================================

PRAGMA foreign_keys = ON;

-- Таблица: analysis_conflicts
CREATE TABLE analysis_conflicts (
	id INTEGER NOT NULL, 
	recipe_id INTEGER NOT NULL, 
	type VARCHAR(64) NOT NULL, 
	message TEXT NOT NULL, 
	severity VARCHAR(16) NOT NULL, 
	details_json TEXT, 
	PRIMARY KEY (id), 
	FOREIGN KEY(recipe_id) REFERENCES recipes (id) ON DELETE CASCADE
);

-- Таблица: analysis_rules
CREATE TABLE analysis_rules (
	id INTEGER NOT NULL, 
	recipe_id INTEGER NOT NULL, 
	if_clause TEXT NOT NULL, 
	then_clause TEXT NOT NULL, 
	sentence TEXT NOT NULL, 
	marker VARCHAR(64) NOT NULL, 
	confidence FLOAT NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(recipe_id) REFERENCES recipes (id) ON DELETE CASCADE
);

-- Таблица: cooking_steps
CREATE TABLE cooking_steps (
	id INTEGER NOT NULL, 
	recipe_id INTEGER NOT NULL, 
	step_number INTEGER NOT NULL, 
	instruction TEXT NOT NULL, 
	duration VARCHAR(64), 
	temperature VARCHAR(64), 
	PRIMARY KEY (id), 
	FOREIGN KEY(recipe_id) REFERENCES recipes (id) ON DELETE CASCADE
);

-- Таблица: recipe_entities
CREATE TABLE recipe_entities (
	id INTEGER NOT NULL, 
	recipe_id INTEGER NOT NULL, 
	entity_key VARCHAR(64), 
	fragment VARCHAR(512) NOT NULL, 
	start INTEGER NOT NULL, 
	"end" INTEGER NOT NULL, 
	type VARCHAR(32) NOT NULL, 
	normalized VARCHAR(512) NOT NULL, 
	note TEXT, 
	part VARCHAR(16) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_entity_recipe_key UNIQUE (recipe_id, entity_key), 
	FOREIGN KEY(recipe_id) REFERENCES recipes (id) ON DELETE CASCADE
);

-- Таблица: recipe_ingredients
CREATE TABLE recipe_ingredients (
	id INTEGER NOT NULL, 
	recipe_id INTEGER NOT NULL, 
	position INTEGER NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	quantity FLOAT, 
	unit VARCHAR(64), 
	quantity_text VARCHAR(255), 
	PRIMARY KEY (id), 
	FOREIGN KEY(recipe_id) REFERENCES recipes (id) ON DELETE CASCADE
);

-- Таблица: recipe_relations
CREATE TABLE recipe_relations (
	id INTEGER NOT NULL, 
	recipe_id INTEGER NOT NULL, 
	relation_key VARCHAR(64) NOT NULL, 
	source_key VARCHAR(64) NOT NULL, 
	relation_type VARCHAR(64) NOT NULL, 
	target_key VARCHAR(64) NOT NULL, 
	note TEXT, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_relation_recipe_key UNIQUE (recipe_id, relation_key), 
	FOREIGN KEY(recipe_id) REFERENCES recipes (id) ON DELETE CASCADE
);

-- Таблица: recipes
CREATE TABLE recipes (
	id INTEGER NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	description TEXT NOT NULL, 
	base_servings INTEGER NOT NULL, 
	cooking_time VARCHAR(64) NOT NULL, 
	category VARCHAR(64) NOT NULL, 
	image VARCHAR(1024), 
	source VARCHAR(1024), 
	status VARCHAR(16) NOT NULL, 
	notes TEXT, 
	author VARCHAR(128), 
	author_id INTEGER, 
	raw_text TEXT, 
	ingredients_text TEXT NOT NULL, 
	preparation_text TEXT NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(author_id) REFERENCES users (id)
);

-- Таблица: users
CREATE TABLE users (
	id INTEGER NOT NULL, 
	username VARCHAR(64) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
);

-- Индексы
CREATE INDEX ix_analysis_conflicts_recipe_id ON analysis_conflicts (recipe_id);
CREATE INDEX ix_analysis_rules_recipe_id ON analysis_rules (recipe_id);
CREATE INDEX ix_cooking_steps_recipe_id ON cooking_steps (recipe_id);
CREATE INDEX ix_recipe_entities_recipe_id ON recipe_entities (recipe_id);
CREATE INDEX ix_recipe_ingredients_recipe_id ON recipe_ingredients (recipe_id);
CREATE INDEX ix_recipe_relations_recipe_id ON recipe_relations (recipe_id);
CREATE UNIQUE INDEX ix_users_username ON users (username);
