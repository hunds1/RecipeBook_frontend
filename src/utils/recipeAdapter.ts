import type { Recipe, RecipeIngredient, CookingStep } from '../types';

export interface CreateRecipeFormData {
  name: string;
  category: string;
  cookingTime: string;
  baseServings: number;
  image: string;
  description: string;
  ingredients: Array<{
    name: string;
    quantity: number | null;
    unit: string;
  }>;
  steps: Array<{
    instruction: string;
    duration: string | null;
    temperature: string | null;
  }>;
}

export function adaptFormDataToRecipe(formData: CreateRecipeFormData, nextId: number, authorName?: string): Recipe {
  // Generate ingredientsText by joining ingredients with comma
  const ingredientsText = formData.ingredients
    .map((ing) => {
      if (ing.quantity !== null) {
        return `${ing.quantity} ${ing.unit} ${ing.name}`.trim();
      }
      return ing.name;
    })
    .join(', ');

  // Generate preparationText by joining steps with newlines
  const preparationText = formData.steps
    .map((step, index) => `${index + 1}. ${step.instruction}`)
    .join('\n');

  // Convert ingredients to RecipeIngredient format
  const ingredients: RecipeIngredient[] = formData.ingredients.map((ing, index) => ({
    id: index + 1,
    name: ing.name,
    quantity: ing.quantity,
    unit: ing.unit || null,
    quantityText: ing.quantity === null ? ing.name : null,
  }));

  // Convert steps to CookingStep format
  const steps: CookingStep[] = formData.steps.map((step, index) => ({
    id: index + 1,
    stepNumber: index + 1,
    instruction: step.instruction,
    duration: step.duration,
    temperature: step.temperature,
  }));

  return {
    id: nextId,
    name: formData.name,
    description: formData.description,
    baseServings: formData.baseServings,
    cookingTime: formData.cookingTime,
    category: formData.category,
    image: formData.image || undefined,
    source: 'Пользовательский рецепт',
    status: 'user',
    notes: '',
    author: authorName,
    ingredientsText,
    preparationText,
    entities: [], // Empty array - no parser for user input yet
    ingredients,
    steps,
  };
}
