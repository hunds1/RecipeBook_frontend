import { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { recipeApi } from '../services/api';
import type { Recipe } from '../types';

const CATEGORIES = ['Супы', 'Десерты', 'Паста', 'Салаты', 'Закуски', 'Напитки', 'Выпечка'];

export default function EditRecipePage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const recipeId = id ? parseInt(id, 10) : undefined;

  const [recipe, setRecipe] = useState<Recipe | null>(null);
  const [loading, setLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const [name, setName] = useState('');
  const [category, setCategory] = useState('Супы');
  const [cookingTime, setCookingTime] = useState('');
  const [baseServings, setBaseServings] = useState(4);
  const [image, setImage] = useState('');
  const [description, setDescription] = useState('');
  const [rawText, setRawText] = useState('');

  // Загрузка рецепта
  useEffect(() => {
    if (!recipeId) {
      navigate('/');
      return;
    }

    const loadRecipe = async () => {
      const response = await recipeApi.getRecipeById(recipeId);
      if (response.success && response.data.recipe) {
        const r = response.data.recipe;
        setRecipe(r);
        setName(r.name);
        setCategory(r.category);
        setCookingTime(r.cookingTime);
        setBaseServings(r.baseServings);
        setImage(r.image || '');
        setDescription(r.description || '');
        setRawText(r.ingredientsText || r.preparationText || '');
      } else {
        alert('Рецепт не найден');
        navigate('/');
      }
      setLoading(false);
    };

    loadRecipe();
  }, [recipeId, navigate]);

  // Обработка отправки формы
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!name.trim() || !rawText.trim()) {
      alert('Заполните название и сырой текст рецепта');
      return;
    }

    setIsSubmitting(true);
    try {
      const response = await recipeApi.updateRecipe(recipeId!, {
        name: name.trim(),
        category,
        cookingTime: cookingTime.trim(),
        baseServings,
        image: image.trim() || undefined,
        description: description.trim(),
        rawText: rawText.trim(),
      });

      if (response.success) {
        navigate(`/recipe/${recipeId}`);
      } else {
        alert(`Ошибка: ${response.message || 'Не удалось обновить рецепт'}`);
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-gray-500">Загрузка...</div>
      </div>
    );
  }

  if (!recipe) {
    return null;
  }

  return (
    <div className="py-8">
      <button
        onClick={() => navigate(`/recipe/${recipeId}`)}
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
        Назад к рецепту
      </button>

      <form onSubmit={handleSubmit} className="max-w-3xl mx-auto bg-white rounded-2xl p-8 shadow-sm border border-gray-100">
        <h2 className="text-2xl font-bold text-gray-900 mb-6">Редактировать рецепт</h2>

        {/* Основные поля */}
        <div className="space-y-4 mb-8">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Название <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500"
              placeholder="Название рецепта"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Категория <span className="text-red-500">*</span>
            </label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500"
            >
              {CATEGORIES.map((cat) => (
                <option key={cat} value={cat}>
                  {cat}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Время приготовления <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              value={cookingTime}
              onChange={(e) => setCookingTime(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500"
              placeholder="Например: 30 минут"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Количество порций <span className="text-red-500">*</span>
            </label>
            <input
              type="number"
              min="1"
              value={baseServings}
              onChange={(e) => setBaseServings(parseInt(e.target.value) || 1)}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              URL изображения
            </label>
            <input
              type="text"
              value={image}
              onChange={(e) => setImage(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500"
              placeholder="https://example.com/image.jpg"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Описание
            </label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={3}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500"
              placeholder="Краткое описание рецепта"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Сырой текст рецепта <span className="text-red-500">*</span>
            </label>
            <textarea
              value={rawText}
              onChange={(e) => setRawText(e.target.value)}
              rows={8}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500 font-mono text-sm"
              placeholder="Вставьте сюда полный текст рецепта (ингредиенты и шаги приготовления)..."
            />
          </div>
        </div>

        {/* Действия */}
        <div className="flex gap-4 max-w-md">
          <button
            type="submit"
            disabled={isSubmitting}
            className="flex-1 px-6 py-3 bg-orange-600 text-white rounded-lg hover:bg-orange-700 transition-colors font-medium shadow-md shadow-orange-200 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isSubmitting ? 'Сохранение...' : 'Сохранить'}
          </button>
          <button
            type="button"
            onClick={() => navigate(`/recipe/${recipeId}`)}
            disabled={isSubmitting}
            className="flex-1 px-6 py-3 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors font-medium disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Отмена
          </button>
        </div>
      </form>
    </div>
  );
}
