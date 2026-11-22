import { useState, useMemo, useEffect } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import type { Recipe } from '../types';
import { mockRecipes } from '../data/mockRecipes';
import RecipeBadge from '../components/RecipeBadge';
import { recipeApi } from '../services/api';
import { calculatePortions } from '../utils/calculatePortions';

const STORAGE_KEY = 'recipe_book_recipes';

export default function RecipeDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  // Приводим ID к строке для надежного сравнения
  const recipeId = id ? String(id) : undefined;
  const [servings, setServings] = useState(4);
  const [checkedIngredients, setCheckedIngredients] = useState<Set<number>>(
    new Set()
  );
  const [allRecipes, setAllRecipes] = useState<Recipe[]>(mockRecipes);

  // Загрузка рецептов из localStorage
  useEffect(() => {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored) {
      try {
        const storedRecipes = JSON.parse(stored);
        // Объединяем mock-рецепты с сохраненными
        setAllRecipes([...mockRecipes, ...storedRecipes]);
      } catch (e) {
        console.error('Ошибка парсинга сохраненных рецептов:', e);
      }
    }
  }, []);

  const recipe: Recipe | undefined = allRecipes.find((r) => String(r.id) === recipeId);

  if (!recipe) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <svg
            className="w-20 h-20 mx-auto text-gray-300 mb-4"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={1.5}
              d="M9.172 16.172a4 4 0 015.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
            />
          </svg>
          <p className="text-gray-500 text-lg">Рецепт не найден</p>
          <Link
            to="/"
            className="inline-block mt-4 px-6 py-2 bg-orange-600 text-white rounded-lg hover:bg-orange-700 transition-colors"
          >
            Вернуться к списку
          </Link>
        </div>
      </div>
    );
  }

  const ratio = servings / recipe.baseServings;

  // Пересчет ингредиентов по порциям
  const calculatedIngredients = useMemo(() => {
    return recipe.ingredients.map((ingredient) => {
      if (ingredient.quantity === null) {
        return ingredient;
      }

      const newQuantity = ingredient.quantity * ratio;
      const roundedQuantity =
        newQuantity % 1 === 0 ? Math.round(newQuantity) : parseFloat(newQuantity.toFixed(2));

      return {
        ...ingredient,
        quantity: roundedQuantity,
      };
    });
  }, [recipe.ingredients, ratio]);

  // Изменение количества порций
  const handleServingsChange = (delta: number) => {
    const newServings = servings + delta;
    if (newServings >= 1 && newServings <= 20) {
      setServings(newServings);
    }
  };

  // Отметка ингредиента как выполненного
  const handleIngredientCheck = (ingredientId: number) => {
    setCheckedIngredients((prev) => {
      const newSet = new Set(prev);
      if (newSet.has(ingredientId)) {
        newSet.delete(ingredientId);
      } else {
        newSet.add(ingredientId);
      }
      return newSet;
    });
  };

  // Удаление рецепта
  const handleDelete = async (id: number) => {
    const response = await recipeApi.deleteRecipe(id);
    if (response.success) {
      navigate('/');
    } else {
      alert(`Ошибка: ${response.message || 'Не удалось удалить рецепт'}`);
    }
  };

  return (
    <div className="py-8">
      {/* Кнопка возврата */}
      <Link
        to="/"
        className="inline-flex items-center gap-2 text-gray-600 hover:text-orange-600 mb-6 transition-colors font-medium"
      >
        <svg
          className="w-5 h-5"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M10 19l-7-7m0 0l7-7m-7 7h18"
          />
        </svg>
        Назад к списку
      </Link>

      {/* Шапка рецепта */}
      <div className="bg-white rounded-2xl overflow-hidden shadow-sm border border-gray-100 mb-8">
        {/* Главное изображение */}
        {recipe.image ? (
          <div className="aspect-video md:aspect-[21/9] overflow-hidden bg-gray-100">
            <img
              src={recipe.image}
              alt={recipe.name}
              className="w-full h-full object-cover"
            />
          </div>
        ) : (
          <div className="aspect-video md:aspect-[21/9] bg-gradient-to-br from-orange-100 to-amber-100 flex items-center justify-center">
            <svg
              className="w-24 h-24 text-orange-300"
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

        <div className="p-8">
          <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-4">
            <div className="flex-1">
              <h1 className="text-3xl md:text-4xl font-bold text-gray-900 mb-3">{recipe.name}</h1>
              <p className="text-gray-600 text-lg mb-4">{recipe.description}</p>
              <div className="flex flex-wrap items-center gap-3">
                <span className="inline-flex items-center px-4 py-1.5 text-sm font-semibold bg-orange-100 text-orange-700 rounded-full">
                  {recipe.category}
                </span>
                <RecipeBadge status={recipe.status} />
                <div className="flex items-center gap-2 text-gray-500">
                  <svg
                    className="w-5 h-5"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
                    />
                  </svg>
                  <span className="font-medium">{recipe.cookingTime}</span>
                </div>
              </div>
            </div>
            {/* Кнопки действий для пользовательских рецептов */}
            {recipe.status === 'user' && (
              <div className="flex gap-2">
                <Link
                  to={`/edit/${recipe.id}`}
                  className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors font-medium"
                >
                  <svg
                    className="w-4 h-4"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
                    />
                  </svg>
                  Редактировать
                </Link>
                <button
                  onClick={() => {
                    if (confirm('Вы уверены, что хотите удалить этот рецепт?')) {
                      handleDelete(recipe.id);
                    }
                  }}
                  className="inline-flex items-center gap-2 px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors font-medium"
                >
                  <svg
                    className="w-4 h-4"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                    />
                  </svg>
                  Удалить
                </button>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Двухколоночная раскладка */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Колонка ингредиентов */}
        <div className="lg:col-span-1">
          <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100 sticky top-8">
            {/* Калькулятор порций */}
            <div className="flex items-center justify-center gap-4 mb-6 pb-6 border-b border-gray-100">
              <button
                onClick={() => handleServingsChange(-1)}
                className="w-10 h-10 rounded-xl bg-gray-100 hover:bg-gray-200 flex items-center justify-center font-bold text-gray-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                disabled={servings <= 1}
              >
                −
              </button>
              <div className="text-center">
                <div className="text-2xl font-bold text-gray-900">{servings}</div>
                <div className="text-xs text-gray-500 uppercase tracking-wide">порций</div>
              </div>
              <button
                onClick={() => handleServingsChange(1)}
                className="w-10 h-10 rounded-xl bg-gray-100 hover:bg-gray-200 flex items-center justify-center font-bold text-gray-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                disabled={servings >= 20}
              >
                +
              </button>
            </div>

            {/* Список ингредиентов */}
            <h2 className="text-xl font-bold text-gray-900 mb-4 flex items-center gap-2">
              <svg
                className="w-6 h-6 text-orange-600"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"
                />
              </svg>
              Ингредиенты
            </h2>
            {/* Для обычных рецептов с массивом ingredients */}
            {recipe.ingredients && recipe.ingredients.length > 0 ? (
              <ul className="space-y-3">
                {calculatedIngredients.map((ingredient) => (
                  <li
                    key={ingredient.id}
                    className="flex items-start gap-3 py-2"
                  >
                    <input
                      type="checkbox"
                      checked={checkedIngredients.has(ingredient.id)}
                      onChange={() => handleIngredientCheck(ingredient.id)}
                      className="mt-1 w-5 h-5 rounded border-gray-300 text-orange-600 focus:ring-orange-500 cursor-pointer"
                    />
                    <span
                      className={`flex-1 text-sm leading-relaxed ${
                        checkedIngredients.has(ingredient.id)
                          ? 'line-through text-gray-400'
                          : 'text-gray-700'
                      }`}
                    >
                      {ingredient.quantity !== null ? (
                        <>
                          <span className="font-semibold text-gray-900">
                            {ingredient.quantity} {ingredient.unit}
                          </span>{' '}
                          {ingredient.name}
                        </>
                      ) : (
                        <>
                          <span className="font-semibold text-gray-900">{ingredient.quantityText}</span>{' '}
                          {ingredient.name}
                        </>
                      )}
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              /* Для пользовательских рецептов с сырым текстом */
              <ul className="space-y-2">
                {recipe.ingredientsText && recipe.ingredientsText.split('\n')
                  .map((line, index) => {
                    const trimmedLine = line.trim();
                    if (!trimmedLine) return null;
                    
                    // Подсветка числа в строке
                    const match = trimmedLine.match(/^(\d+[.,]?\d*)\s*(.*)$/);
                    
                    return (
                      <li key={index} className="text-sm text-gray-700">
                        {match ? (
                          <>
                            <span className="font-semibold text-orange-600">
                              {calculatePortions(trimmedLine, servings, recipe.baseServings)}
                            </span>
                          </>
                        ) : (
                          <span>{trimmedLine}</span>
                        )}
                      </li>
                    );
                  })
                  .filter(Boolean)
                }
              </ul>
            )}
          </div>
        </div>

        {/* Колонка шагов */}
        <div className="lg:col-span-2">
          <h2 className="text-2xl font-bold text-gray-900 mb-6 flex items-center gap-2">
            <svg
              className="w-7 h-7 text-orange-600"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10"
              />
            </svg>
            Приготовление
          </h2>
          <div className="space-y-4">
            {recipe.steps.map((step) => (
              <div
                key={step.id}
                className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100 hover:shadow-md transition-shadow"
              >
                <div className="flex items-start gap-4">
                  <div className="flex-shrink-0 w-10 h-10 rounded-full bg-gradient-to-br from-orange-500 to-orange-600 text-white flex items-center justify-center font-bold text-lg shadow-md shadow-orange-200">
                    {step.stepNumber}
                  </div>
                  <div className="flex-1">
                    <p className="text-gray-700 leading-relaxed text-base">
                      {step.instruction}
                    </p>
                    {(step.duration || step.temperature) && (
                      <div className="flex flex-wrap gap-4 mt-4 text-sm">
                        {step.duration && (
                          <div className="flex items-center gap-2 text-gray-500 bg-gray-50 px-3 py-1.5 rounded-lg">
                            <svg
                              className="w-4 h-4"
                              fill="none"
                              stroke="currentColor"
                              viewBox="0 0 24 24"
                            >
                              <path
                                strokeLinecap="round"
                                strokeLinejoin="round"
                                strokeWidth={2}
                                d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
                              />
                            </svg>
                            <span>{step.duration}</span>
                          </div>
                        )}
                        {step.temperature && (
                          <div className="flex items-center gap-2 text-gray-500 bg-gray-50 px-3 py-1.5 rounded-lg">
                            <svg
                              className="w-4 h-4"
                              fill="none"
                              stroke="currentColor"
                              viewBox="0 0 24 24"
                            >
                              <path
                                strokeLinecap="round"
                                strokeLinejoin="round"
                                strokeWidth={2}
                                d="M17.657 18.657A8 8 0 016.343 7.343S7 9 9 10c0-2 .5-5 2.986-7C14 5 16.09 5.777 17.656 7.343A7.975 7.975 0 0120 13a7.975 7.975 0 01-2.343 5.657z"
                              />
                              <path
                                strokeLinecap="round"
                                strokeLinejoin="round"
                                strokeWidth={2}
                                d="M9.879 16.121A3 3 0 1012.015 11L11 14H9c0 .768.293 1.536.879 2.121z"
                              />
                            </svg>
                            <span>{step.temperature}</span>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
