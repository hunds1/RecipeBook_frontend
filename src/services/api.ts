import type { Recipe } from '../types';
import { mockRecipes } from '../data/mockRecipes';

const STORAGE_KEY = 'recipe_book_recipes';
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:3000/api';

// Типы ответов API
export interface ApiResponse<T> {
  data: T;
  success: boolean;
  message?: string;
}

export interface RecipeListResponse {
  recipes: Recipe[];
  total: number;
}

export interface RecipeDetailResponse {
  recipe: Recipe;
}

// Загрузка пользовательских рецептов из localStorage
function getStoredRecipes(): Recipe[] {
  const stored = localStorage.getItem(STORAGE_KEY);
  if (stored) {
    try {
      return JSON.parse(stored);
    } catch {
      return [];
    }
  }
  return [];
}

// Сохранение рецепта в localStorage
function saveRecipeToStorage(recipe: Recipe): void {
  const stored = getStoredRecipes();
  stored.push(recipe);
  localStorage.setItem(STORAGE_KEY, JSON.stringify(stored));
}

// Удаление рецепта из localStorage
function deleteRecipeFromStorage(id: number): void {
  const stored = getStoredRecipes();
  const filtered = stored.filter(r => r.id !== id);
  localStorage.setItem(STORAGE_KEY, JSON.stringify(filtered));
}

// Обновление рецепта в localStorage
function updateRecipeInStorage(id: number, updates: Partial<Recipe>): void {
  const stored = getStoredRecipes();
  const index = stored.findIndex(r => r.id === id);
  if (index !== -1) {
    stored[index] = { ...stored[index], ...updates };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(stored));
  }
}

// Выполнение fetch запроса с обработкой ошибок
async function fetchAPI<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<ApiResponse<T>> {
  try {
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
      ...options,
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data = await response.json();
    return {
      success: true,
      data,
    };
  } catch (error) {
    console.error('API Error:', error);
    return {
      success: false,
      message: error instanceof Error ? error.message : 'Unknown error',
      data: {} as T,
    };
  }
}

export const recipeApi = {
  // Получить список рецептов с фильтрами
  async getRecipes(filters?: {
    search?: string;
    category?: string;
  }): Promise<ApiResponse<RecipeListResponse>> {
    const response = await fetchAPI<RecipeListResponse>(
      `/recipes?${new URLSearchParams(filters as any).toString()}`
    );

    if (response.success) {
      return response;
    }

    // Резервный вариант: бэкенд недоступен — берём localStorage и mock
    const stored = getStoredRecipes();
    let filtered = [...mockRecipes, ...stored];

    if (filters?.search) {
      filtered = filtered.filter(r => 
        r.name.toLowerCase().includes(filters.search!.toLowerCase())
      );
    }
    if (filters?.category && filters.category !== 'Все') {
      filtered = filtered.filter(r => r.category === filters.category);
    }

    return {
      success: true,
      data: { recipes: filtered, total: filtered.length },
    };
  },

  // Получить рецепт по ID
  async getRecipeById(id: number): Promise<ApiResponse<RecipeDetailResponse>> {
    const response = await fetchAPI<RecipeDetailResponse>(`/recipes/${id}`);

    if (response.success) {
      return response;
    }

    // Резервный вариант: ищем в localStorage и mock
    const stored = getStoredRecipes();
    const recipe = [...mockRecipes, ...stored].find(r => r.id === id);

    if (!recipe) {
      return {
        success: false,
        message: 'Рецепт не найден',
        data: { recipe: {} as Recipe },
      };
    }

    return {
      success: true,
      data: { recipe },
    };
  },

  // Создать новый рецепт
  async createRecipe(data: {
    title: string;
    category: string;
    rawText: string;
  }): Promise<ApiResponse<RecipeDetailResponse>> {
    const response = await fetchAPI<RecipeDetailResponse>('/recipes', {
      method: 'POST',
      body: JSON.stringify(data),
    });

    if (response.success) {
      return response;
    }

    // Резервный вариант: бэкенд недоступен — сохраняем в localStorage
    const nextId = Date.now() + Math.floor(Math.random() * 1000);

    const newRecipe: Recipe = {
      id: nextId,
      name: data.title,
      category: data.category,
      cookingTime: 'Не указано',
      baseServings: 4,
      description: '',
      status: 'user',
      rawText: data.rawText,
      ingredientsText: data.rawText,
      preparationText: data.rawText,
      entities: [],
      ingredients: [],
      steps: [],
    };

    saveRecipeToStorage(newRecipe);

    return {
      success: true,
      data: { recipe: newRecipe },
    };
  },

  // Обновить рецепт
  async updateRecipe(
    id: number,
    updates: Partial<Recipe>
  ): Promise<ApiResponse<RecipeDetailResponse>> {
    const response = await fetchAPI<RecipeDetailResponse>(`/recipes/${id}`, {
      method: 'PUT',
      body: JSON.stringify(updates),
    });

    if (response.success) {
      return response;
    }

    // Резервный вариант: обновляем в localStorage
    updateRecipeInStorage(id, updates);
    const stored = getStoredRecipes();
    const recipe = stored.find(r => r.id === id);

    if (!recipe) {
      return {
        success: false,
        message: 'Рецепт не найден',
        data: { recipe: {} as Recipe },
      };
    }

    return {
      success: true,
      data: { recipe },
    };
  },

  // Удалить рецепт
  async deleteRecipe(id: number): Promise<ApiResponse<{ deleted: boolean }>> {
    const response = await fetchAPI<{ deleted: boolean }>(`/recipes/${id}`, {
      method: 'DELETE',
    });

    if (response.success) {
      return response;
    }

    // Резервный вариант: удаляем из localStorage
    deleteRecipeFromStorage(id);

    return {
      success: true,
      data: { deleted: true },
    };
  },
};
