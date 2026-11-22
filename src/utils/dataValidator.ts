import type { RecipeEntity } from '../types';

export interface ValidationResult {
  isValid: boolean;
  errors: ValidationError[];
  warnings: ValidationWarning[];
}

export interface ValidationError {
  entityId: string;
  type: 'INVALID_POSITIONS' | 'OUT_OF_BOUNDS' | 'MISSING_RECIPE' | 'DUPLICATE_ID';
  message: string;
  details?: any;
}

export interface ValidationWarning {
  entityId: string;
  type: 'EMPTY_FRAGMENT' | 'LONG_FRAGMENT' | 'SUSPICIOUS_POSITION';
  message: string;
}

/**
 * Проверяет корректность сущностей рецепта.
 * @param entities - массив сущностей для проверки
 * @param recipeTexts - тексты рецептов по ID (ingredientsText, preparationText)
 */
export function validateRecipeEntities(
  entities: RecipeEntity[],
  recipeTexts: Map<number, { ingredientsText: string; preparationText: string }>
): ValidationResult {
  const errors: ValidationError[] = [];
  const warnings: ValidationWarning[] = [];
  const seenIds = new Set<string>();
  const recipeIds = new Set(recipeTexts.keys());

  for (const entity of entities) {
    // Проверяем дубликаты ID
    if (seenIds.has(entity.id)) {
      errors.push({
        entityId: entity.id,
        type: 'DUPLICATE_ID',
        message: `Duplicate entity ID: ${entity.id}`,
      });
    }
    seenIds.add(entity.id);

    // Проверяем, что рецепт существует
    if (!recipeIds.has(entity.recipe_id)) {
      errors.push({
        entityId: entity.id,
        type: 'MISSING_RECIPE',
        message: `Recipe ${entity.recipe_id} not found for entity ${entity.id}`,
      });
      continue;
    }

    // Выбираем текст в зависимости от части рецепта
    const recipeText = recipeTexts.get(entity.recipe_id);
    if (!recipeText) continue;

    const text = entity.part === 'ingredients' ? recipeText.ingredientsText : recipeText.preparationText;
    const textLength = text.length;

    // Проверяем, что start/end — числа
    if (typeof entity.start !== 'number' || typeof entity.end !== 'number') {
      errors.push({
        entityId: entity.id,
        type: 'INVALID_POSITIONS',
        message: `Invalid start/end positions for entity ${entity.id}`,
        details: { start: entity.start, end: entity.end },
      });
      continue;
    }

    // Проверяем, что start < end (end не включается)
    if (entity.start >= entity.end) {
      errors.push({
        entityId: entity.id,
        type: 'INVALID_POSITIONS',
        message: `Start (${entity.start}) must be less than end (${entity.end}) for entity ${entity.id}`,
        details: { start: entity.start, end: entity.end },
      });
    }

    // Проверяем, что позиции не выходят за границы текста
    if (entity.start < 0 || entity.end > textLength) {
      errors.push({
        entityId: entity.id,
        type: 'OUT_OF_BOUNDS',
        message: `Entity ${entity.id} positions out of bounds. Text length: ${textLength}, start: ${entity.start}, end: ${entity.end}`,
        details: { textLength, start: entity.start, end: entity.end },
      });
    }

    // Проверяем, что fragment совпадает с текстом по позициям
    if (entity.start >= 0 && entity.end <= textLength) {
      const actualFragment = text.slice(entity.start, entity.end);
      if (actualFragment !== entity.fragment) {
        warnings.push({
          entityId: entity.id,
          type: 'SUSPICIOUS_POSITION',
          message: `Fragment mismatch for entity ${entity.id}. Expected: "${entity.fragment}", Actual: "${actualFragment}"`,
        });
      }
    }

    // Предупреждения для пограничных случаев
    if (entity.fragment.trim() === '') {
      warnings.push({
        entityId: entity.id,
        type: 'EMPTY_FRAGMENT',
        message: `Empty fragment for entity ${entity.id}`,
      });
    }

    if (entity.fragment.length > 100) {
      warnings.push({
        entityId: entity.id,
        type: 'LONG_FRAGMENT',
        message: `Very long fragment (${entity.fragment.length} chars) for entity ${entity.id}`,
      });
    }
  }

  return {
    isValid: errors.length === 0,
    errors,
    warnings,
  };
}

/** Формирует отчёт о результатах проверки. */
export function generateValidationReport(result: ValidationResult): string {
  let report = '=== Data Validation Report ===\n\n';

  if (result.isValid) {
    report += '✅ All entities are valid!\n';
  } else {
    report += `❌ Validation failed with ${result.errors.length} error(s)\n\n`;
    result.errors.forEach((error, index) => {
      report += `Error ${index + 1}:\n`;
      report += `  Entity ID: ${error.entityId}\n`;
      report += `  Type: ${error.type}\n`;
      report += `  Message: ${error.message}\n`;
      if (error.details) {
        report += `  Details: ${JSON.stringify(error.details)}\n`;
      }
      report += '\n';
    });
  }

  if (result.warnings.length > 0) {
    report += `\n⚠️ ${result.warnings.length} warning(s):\n\n`;
    result.warnings.forEach((warning, index) => {
      report += `Warning ${index + 1}:\n`;
      report += `  Entity ID: ${warning.entityId}\n`;
      report += `  Type: ${warning.type}\n`;
      report += `  Message: ${warning.message}\n\n`;
    });
  }

  return report;
}
