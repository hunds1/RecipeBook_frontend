import { useState, useMemo, useEffect } from 'react';
import { Link } from 'react-router-dom';
import type { Recipe } from '../types';
import { recipeApi } from '../services/api';
import RecipeBadge from '../components/RecipeBadge';
import Header from '../components/Header';
import ClockIcon from '../components/icons/ClockIcon';
import UsersIcon from '../components/icons/UsersIcon';
import SearchEmptyIcon from '../components/icons/SearchEmptyIcon';
import StarIcon from '../components/icons/StarIcon';

const FAVORITES_KEY = 'favorites';
const BASE_CATEGORIES = ['Все', 'Избранное'];

export default function RecipeListPage() {
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('Все');
  const [recipes, setRecipes] = useState<Recipe[]>([]);
  const [categories, setCategories] = useState<string[]>(BASE_CATEGORIES);
  const [favorites, setFavorites] = useState<Set<number>>(new Set());
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Загрузка рецептов с сервера
  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    recipeApi.getRecipes().then((res) => {
      if (cancelled) return;
      if (res.success) {
        setRecipes(res.data.recipes);
        setError(null);
      } else {
        setError(res.message || 'Не удалось загрузить рецепты');
      }
      setLoading(false);
    });
    return () => {
      cancelled = true;
    };
  }, []);

  // Категории с сервера
  useEffect(() => {
    let cancelled = false;
    recipeApi.getCategories().then((res) => {
      if (cancelled || !res.success) return;
      setCategories([...BASE_CATEGORIES, ...res.data.categories]);
    });
    return () => {
      cancelled = true;
    };
  }, []);

  // Загрузка избранного из localStorage
  useEffect(() => {
    const stored = localStorage.getItem(FAVORITES_KEY);
    if (stored) {
      try {
        setFavorites(new Set(JSON.parse(stored)));
      } catch {
        // ignore
      }
    }
  }, []);

  const toggleFavorite = (e: React.MouseEvent, recipeId: number) => {
    e.preventDefault();
    const newFavorites = new Set(favorites);
    if (newFavorites.has(recipeId)) {
      newFavorites.delete(recipeId);
    } else {
      newFavorites.add(recipeId);
    }
    setFavorites(newFavorites);
    localStorage.setItem(FAVORITES_KEY, JSON.stringify([...newFavorites]));
  };

  const filteredRecipes = useMemo(() => {
    return recipes.filter((recipe) => {
      const matchesSearch = recipe.name
        .toLowerCase()
        .includes(searchQuery.toLowerCase());
      const matchesCategory =
        selectedCategory === 'Все' || recipe.category === selectedCategory;
      const matchesFavorite = selectedCategory !== 'Избранное' || favorites.has(recipe.id);
      return matchesSearch && matchesCategory && matchesFavorite;
    });
  }, [searchQuery, selectedCategory, recipes, favorites]);

  return (
    <div className="py-8">
      <Header />

      {/* Поиск */}
      <div className="mb-6">
        <div className="relative">
          <input
            type="text"
            placeholder="Поиск по названию..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full px-5 py-3 pl-12 bg-white border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-orange-500 focus:border-transparent shadow-sm transition-all"
          />
          <svg
            className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
            />
          </svg>
        </div>
      </div>

      {/* Категории */}
      <div className="flex flex-wrap gap-2 mb-8">
        {categories.map((category) => (
          <button
            key={category}
            onClick={() => setSelectedCategory(category)}
            className={`px-5 py-2 rounded-full text-sm font-medium transition-all ${
              selectedCategory === category
                ? 'bg-orange-600 text-white shadow-md shadow-orange-200'
                : 'bg-white text-gray-600 hover:bg-orange-50 border border-gray-200'
            }`}
          >
            {category}
          </button>
        ))}
      </div>

      {loading && (
        <div className="text-center py-16 text-gray-500">Загрузка рецептов...</div>
      )}

      {error && !loading && (
        <div className="text-center py-16 text-red-500">
          {error}
          <div className="text-sm text-gray-400 mt-1">
            Проверьте, запущен ли бэкенд (http://127.0.0.1:3000)
          </div>
        </div>
      )}

      {/* Сетка рецептов */}
      {!loading && !error && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredRecipes.map((recipe) => (
            <Link
              key={recipe.id}
              to={`/recipe/${recipe.id}`}
              className="group bg-white rounded-2xl overflow-hidden shadow-sm hover:shadow-xl transition-all duration-300 border border-gray-100 hover:border-orange-200 flex flex-col"
            >
              <div className="aspect-[4/3] overflow-hidden bg-gray-100 flex-shrink-0">
                {recipe.image ? (
                  <img
                    src={recipe.image}
                    alt={recipe.name}
                    className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                  />
                ) : (
                  <div className="w-full h-full bg-gradient-to-br from-orange-100 to-amber-100 flex items-center justify-center">
                    <svg
                      className="w-16 h-16 text-orange-300"
                      fill="none"
                      stroke="currentColor"
                      viewBox="0 0 24 24"
                    >
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={1.5}
                        d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"
                      />
                    </svg>
                  </div>
                )}
              </div>

              <div className="p-6 flex-1 flex flex-col">
                <div className="mb-3 flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold bg-orange-100 text-orange-700">
                      {recipe.category}
                    </span>
                    <RecipeBadge status={recipe.status} />
                  </div>
                  <button
                    onClick={(e) => toggleFavorite(e, recipe.id)}
                    className="p-2 rounded-full hover:bg-orange-50 transition-colors"
                  >
                    <StarIcon
                      filled={favorites.has(recipe.id)}
                      className={
                        favorites.has(recipe.id)
                          ? 'w-6 h-6 text-orange-500'
                          : 'w-6 h-6 text-gray-300'
                      }
                    />
                  </button>
                </div>

                <h2 className="text-xl font-bold text-gray-900 mb-3 group-hover:text-orange-600 transition-colors">
                  {recipe.name}
                </h2>

                <p className="text-gray-600 text-sm mb-4 line-clamp-2 flex-1">
                  {recipe.description}
                </p>

                <div className="flex items-center justify-between pt-4 border-t border-gray-100">
                  <div className="flex items-center gap-2 text-sm text-gray-500">
                    <ClockIcon className="w-4 h-4" />
                    <span>{recipe.cookingTime || '—'}</span>
                  </div>
                  <div className="flex items-center gap-2 text-sm text-gray-500">
                    <UsersIcon className="w-4 h-4" />
                    <span>{recipe.baseServings} порц.</span>
                  </div>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}

      {/* Сообщение об отсутствии результатов */}
      {!loading && !error && filteredRecipes.length === 0 && (
        <div className="text-center py-16">
          <SearchEmptyIcon className="w-16 h-16 mx-auto text-gray-300 mb-4" />
          <p className="text-gray-500 text-lg">
            {selectedCategory === 'Избранное'
              ? 'У вас пока нет избранных рецептов'
              : 'Рецепты не найдены'}
          </p>
          <p className="text-gray-400 text-sm mt-1">
            {selectedCategory === 'Избранное'
              ? 'Добавьте рецепты в избранное, нажав на звездочку'
              : 'Попробуйте изменить параметры поиска'}
          </p>
        </div>
      )}
    </div>
  );
}
