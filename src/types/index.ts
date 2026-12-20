export interface RecipeIngredient {
  id: number;
  name: string;
  quantity: number | null;
  unit: string | null;
  quantityText: string | null;
}

export interface CookingStep {
  id: number;
  stepNumber: number;
  instruction: string;
  duration: string | null;
  temperature: string | null;
}

export interface RecipeAnalysisRule {
  id?: number;
  if: string;
  then: string;
  sentence: string;
  marker: string;
  confidence: number;
}

export interface RecipeAnalysisConflict {
  id?: number;
  type: string;
  message: string;
  severity: string;
}

export interface Recipe {
  id: number;
  name: string;
  description: string;
  baseServings: number;
  cookingTime: string;
  category: string;
  image?: string; // Необязательный URL изображения
  source?: string; // Источник рецепта
  status?: string; // Статус рецепта (draft, published и т. п.)
  notes?: string; // Дополнительные заметки
  author?: string; // Имя автора рецепта
  rawText?: string; // Исходный текст для парсинга на бэкенде
  ingredientsText?: string; // Исходный текст ингредиентов для подсветки
  preparationText?: string; // Исходный текст приготовления для подсветки
  entities?: RecipeEntity[]; // Сущности разметки (подсветка на детальной странице)
  analysisRules?: RecipeAnalysisRule[]; // Шаг 3 анализа (ТЗ): правила «Если → То»
  analysisConflicts?: RecipeAnalysisConflict[]; // Шаг 4 анализа (ТЗ): противоречия
  ingredients: RecipeIngredient[];
  steps: CookingStep[];
}

export type EntityType = 
  | 'PRODUCT'
  | 'QUANTITY'
  | 'UNIT'
  | 'ACTION'
  | 'TOOL'
  | 'TIME'
  | 'TEMPERATURE'
  | 'OTHER';

export type RecipePart = 'ingredients' | 'preparation';

export interface RecipeEntity {
  id: string;
  recipe_id: number;
  fragment: string; // Сам текстовый фрагмент
  start: number; // Начальная позиция (с 0, включается)
  end: number; // Конечная позиция (не включается)
  type: EntityType;
  normalized: string; // Нормализованная форма
  note?: string; // Необязательная заметка (альтернативы, опциональность и т. п.)
  part: RecipePart; // Часть рецепта, к которой относится сущность
}

export interface ParsedRecipe {
  id: number;
  name: string;
  description: string;
  baseServings: number;
  cookingTime: string;
  category: string;
  source?: string; 
  status?: string; 
  notes?: string; 
  
  ingredientsText: string;
  preparationText: string;
  
  entities: RecipeEntity[];
}

export interface TextSegment {
  text: string;
  entity?: RecipeEntity;
  isHighlighted: boolean;
}
