import type { Recipe } from '../types';

// В dev запросы идут на тот же origin (/api), Vite проксирует их на бэкенд.
// Переопределить можно переменной VITE_API_URL (например, при отдельном деплое).
const API_BASE_URL = import.meta.env.VITE_API_URL || '/api';

const TOKEN_KEY = 'recipebook_token';

export interface ApiResponse<T> {
  data: T;
  success: boolean;
  message?: string;
  status?: number;
}

export interface RecipeListResponse {
  recipes: Recipe[];
  total: number;
}

export interface RecipeDetailResponse {
  recipe: Recipe;
}

export interface AuthUser {
  id: number;
  username: string;
  name: string;
}

export interface AuthResponse {
  token: string;
  user: AuthUser;
}

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

// Общий fetch: подставляет токен, парсит JSON, возвращает {message} при ошибках.
async function request<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<ApiResponse<T>> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...((options.headers as Record<string, string>) || {}),
  };
  const token = getToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  try {
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      ...options,
      headers,
    });

    let body: any = null;
    try {
      body = await response.json();
    } catch {
      body = null;
    }

    if (!response.ok) {
      return {
        success: false,
        data: {} as T,
        message: body?.message || body?.detail || `HTTP ${response.status}`,
        status: response.status,
      };
    }

    return { success: true, data: body as T };
  } catch (error) {
    return {
      success: false,
      data: {} as T,
      message: error instanceof Error ? error.message : 'Сервер недоступен',
    };
  }
}

export const authApi = {
  async login(username: string, password: string): Promise<ApiResponse<AuthResponse>> {
    return request<AuthResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
  },

  async register(username: string, password: string): Promise<ApiResponse<AuthResponse>> {
    return request<AuthResponse>('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
  },

  async me(): Promise<ApiResponse<{ user: AuthUser }>> {
    return request<{ user: AuthUser }>('/auth/me');
  },

  async logout(): Promise<ApiResponse<{ success: boolean }>> {
    return request<{ success: boolean }>('/auth/logout', { method: 'POST' });
  },
};

export const uploadApi = {
  async uploadImage(file: File): Promise<ApiResponse<{ url: string; filename: string }>> {
    const form = new FormData();
    form.append('file', file);
    const headers: Record<string, string> = {};
    const token = getToken();
    if (token) headers.Authorization = `Bearer ${token}`;
    try {
      const response = await fetch(`${API_BASE_URL}/uploads/image`, {
        method: 'POST',
        headers,
        body: form,
      });
      const body = await response.json().catch(() => null);
      if (!response.ok) {
        return {
          success: false,
          data: {} as { url: string; filename: string },
          message: body?.message || body?.detail || `HTTP ${response.status}`,
          status: response.status,
        };
      }
      return { success: true, data: body };
    } catch (error) {
      return {
        success: false,
        data: {} as { url: string; filename: string },
        message: error instanceof Error ? error.message : 'Сервер недоступен',
      };
    }
  },
};

export interface ParsedTextResult {
  ingredients: Array<{ name: string; quantity: number | null; unit: string }>;
  steps: Array<{ instruction: string; duration: string | null; temperature: string | null }>;
  ingredientsText: string;
  preparationText: string;
}

export const parseApi = {
  /** «Разобрать текст»: сырой текст → ингредиенты и шаги для формы. */
  async parseText(rawText: string): Promise<ApiResponse<ParsedTextResult>> {
    return request<ParsedTextResult>('/parse', {
      method: 'POST',
      body: JSON.stringify({ rawText }),
    });
  },
};

export const recipeApi = {
  async getRecipes(filters?: {
    search?: string;
    category?: string;
  }): Promise<ApiResponse<RecipeListResponse>> {
    const params = new URLSearchParams();
    if (filters?.search) params.set('search', filters.search);
    if (filters?.category && filters.category !== 'Все') {
      params.set('category', filters.category);
    }
    const qs = params.toString();
    return request<RecipeListResponse>(`/recipes${qs ? `?${qs}` : ''}`);
  },

  async getCategories(): Promise<ApiResponse<{ categories: string[] }>> {
    return request<{ categories: string[] }>('/recipes/categories');
  },

  async getRecipeById(id: number): Promise<ApiResponse<RecipeDetailResponse>> {
    return request<RecipeDetailResponse>(`/recipes/${id}`);
  },

  async createRecipe(data: {
    title: string;
    category: string;
    rawText: string;
    cookingTime?: string;
    baseServings?: number;
    image?: string;
    description?: string;
    ingredients?: Array<{ name: string; quantity: number | null; unit: string }>;
    steps?: Array<{ instruction: string; duration: string | null; temperature: string | null }>;
  }): Promise<ApiResponse<RecipeDetailResponse>> {
    return request<RecipeDetailResponse>('/recipes', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },

  async updateRecipe(
    id: number,
    updates: Partial<Recipe>
  ): Promise<ApiResponse<RecipeDetailResponse>> {
    return request<RecipeDetailResponse>(`/recipes/${id}`, {
      method: 'PUT',
      body: JSON.stringify(updates),
    });
  },

  async deleteRecipe(id: number): Promise<ApiResponse<{ deleted: boolean }>> {
    return request<{ deleted: boolean }>(`/recipes/${id}`, { method: 'DELETE' });
  },
};
