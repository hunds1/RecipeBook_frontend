import { useState } from 'react';
import ImageUpload from './ImageUpload';
import { parseApi } from '../services/api';

const CATEGORIES = ['Супы', 'Десерты', 'Вторые блюда', 'Гарниры', 'Каши', 'Паста', 'Салаты', 'Закуски', 'Напитки', 'Выпечка'];

interface CreateRecipeFormProps {
  onSave: (data: {
    title: string;
    category: string;
    rawText: string;
    cookingTime?: string;
    baseServings?: number;
    image?: string;
    description?: string;
    ingredients?: Array<{ name: string; quantity: number | null; unit: string }>;
    steps?: Array<{ instruction: string; duration: string | null; temperature: string | null }>;
  }) => Promise<void>;
  onCancel: () => void;
}

export default function CreateRecipeForm({ onSave, onCancel }: CreateRecipeFormProps) {
  const [name, setName] = useState('');
  const [category, setCategory] = useState('Супы');
  const [cookingTime, setCookingTime] = useState('');
  const [baseServings, setBaseServings] = useState(4);
  const [image, setImage] = useState('');
  const [description, setDescription] = useState('');
  const [rawText, setRawText] = useState('');
  const [ingredients, setIngredients] = useState<Array<{
    name: string;
    quantity: number | null;
    unit: string;
  }>>([
    { name: '', quantity: null, unit: '' }
  ]);
  const [steps, setSteps] = useState<Array<{
    instruction: string;
    duration: string | null;
    temperature: string | null;
  }>>([
    { instruction: '', duration: null, temperature: null }
  ]);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isParsing, setIsParsing] = useState(false);
  const [parseMessage, setParseMessage] = useState<string | null>(null);

  // «Разобрать текст»: сырой текст → блоки ингредиентов и шагов (можно поправить)
  const handleParse = async () => {
    if (!rawText.trim()) {
      setParseMessage('Вставьте текст в поле «Сырой текст рецепта»');
      return;
    }
    setIsParsing(true);
    setParseMessage(null);
    const res = await parseApi.parseText(rawText);
    setIsParsing(false);
    if (!res.success) {
      setParseMessage(res.message || 'Не удалось разобрать текст');
      return;
    }
    const parsedIngredients = res.data.ingredients.map((i) => ({
      name: i.name,
      quantity: i.quantity,
      unit: i.unit || '',
    }));
    const parsedSteps = res.data.steps.map((s) => ({
      instruction: s.instruction,
      duration: s.duration,
      temperature: s.temperature,
    }));
    if (parsedIngredients.length > 0) setIngredients(parsedIngredients);
    if (parsedSteps.length > 0) setSteps(parsedSteps);
    setParseMessage(
      `Разобрано: ингредиентов ${parsedIngredients.length}, шагов ${parsedSteps.length}. Проверьте и поправьте при необходимости.`
    );
  };

  // Добавление ингредиента
  const addIngredient = () => {
    setIngredients([...ingredients, { name: '', quantity: null, unit: '' }]);
  };

  // Удаление ингредиента
  const removeIngredient = (index: number) => {
    if (ingredients.length > 1) {
      setIngredients(ingredients.filter((_, i) => i !== index));
    }
  };

  // Обновление ингредиента
  const updateIngredient = (index: number, field: keyof typeof ingredients[0], value: any) => {
    const updated = [...ingredients];
    if (field === 'quantity') {
      updated[index][field] = value === '' ? null : parseFloat(value);
    } else {
      updated[index][field] = value;
    }
    setIngredients(updated);
  };

  // Добавление шага
  const addStep = () => {
    setSteps([...steps, { instruction: '', duration: null, temperature: null }]);
  };

  // Удаление шага
  const removeStep = (index: number) => {
    if (steps.length > 1) {
      setSteps(steps.filter((_, i) => i !== index));
    }
  };

  // Обновление шага
  const updateStep = (index: number, field: keyof typeof steps[0], value: any) => {
    const updated = [...steps];
    updated[index][field] = value;
    setSteps(updated);
  };

  // Валидация формы
  const validate = (): boolean => {
    const newErrors: Record<string, string> = {};

    if (!name.trim()) { newErrors.name = 'Название обязательно'; }

    if (!cookingTime.trim()) { newErrors.cookingTime = 'Время приготовления обязательно'; }

    if (baseServings < 1) { newErrors.baseServings = 'Минимум 1 порция'; }

    if (!rawText.trim()) { newErrors.rawText = 'Сырой текст рецепта обязателен'; }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0; };

  // Обработка отправки формы
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!validate()) {
      return;
    }

    setIsSubmitting(true);
    try {
      // Ингредиенты и шаги из динамических полей формы
      const filledIngredients = ingredients
        .filter((i) => i.name.trim())
        .map((i) => ({
          name: i.name.trim(),
          quantity: i.quantity,
          unit: (i.unit || '').trim(),
        }));
      const filledSteps = steps
        .filter((s) => s.instruction.trim())
        .map((s) => ({
          instruction: s.instruction.trim(),
          duration: s.duration,
          temperature: s.temperature,
        }));

      // Совмещаем сырой текст и структурированные поля: если пользователь
      // заполнил блоки ингредиентов/шагов, сервер возьмёт их напрямую.
      await onSave({
        title: name.trim(),
        category,
        cookingTime: cookingTime.trim(),
        baseServings,
        image: image.trim(),
        description: description.trim(),
        rawText: rawText.trim(),
        ingredients: filledIngredients,
        steps: filledSteps,
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="max-w-3xl mx-auto bg-white rounded-2xl p-8 shadow-sm border border-gray-100">
      <h2 className="text-2xl font-bold text-gray-900 mb-6">Создать новый рецепт</h2>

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
            className={`w-full px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500 ${
              errors.name ? 'border-red-500' : 'border-gray-300'
            }`}
            placeholder="Название рецепта"
          />
          {errors.name && <p className="text-red-500 text-sm mt-1">{errors.name}</p>}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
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
              className={`w-full px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500 ${
                errors.cookingTime ? 'border-red-500' : 'border-gray-300'
              }`}
              placeholder="Например: 30 минут"
            />
            {errors.cookingTime && <p className="text-red-500 text-sm mt-1">{errors.cookingTime}</p>}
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
              className={`w-full px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500 ${
                errors.baseServings ? 'border-red-500' : 'border-gray-300'
              }`}
            />
            {errors.baseServings && <p className="text-red-500 text-sm mt-1">{errors.baseServings}</p>}
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Изображение
            </label>
            <ImageUpload value={image} onChange={setImage} />
          </div>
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
            className={`w-full px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500 font-mono text-sm ${
              errors.rawText ? 'border-red-500' : 'border-gray-300'
            }`}
            placeholder="Вставьте сюда полный текст рецепта (ингредиенты и шаги приготовления)..."
          />
          {errors.rawText && <p className="text-red-500 text-sm mt-1">{errors.rawText}</p>}

          <div className="mt-3 flex items-center gap-3">
            <button
              type="button"
              onClick={handleParse}
              disabled={isParsing || !rawText.trim()}
              className="px-4 py-2 bg-orange-100 text-orange-700 rounded-lg hover:bg-orange-200 transition-colors text-sm font-medium disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isParsing ? 'Разбираю...' : 'Разобрать текст'}
            </button>
            <span className="text-xs text-gray-500">
              Заполнит ингредиенты и шаги ниже — их можно поправить
            </span>
          </div>
          {parseMessage && (
            <p className="text-sm text-orange-700 bg-orange-50 rounded-lg px-3 py-2 mt-2">
              {parseMessage}
            </p>
          )}
        </div>
      </div>

      {/* Ингредиенты */}
      <div className="mb-8">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-lg font-semibold text-gray-900">
            Ингредиенты <span className="text-red-500">*</span>
          </h3>
          <button
            type="button"
            onClick={addIngredient}
            className="px-3 py-1 text-sm bg-orange-100 text-orange-700 rounded-lg hover:bg-orange-200 transition-colors"
          >
            + Добавить
          </button>
        </div>
        {errors.ingredients && <p className="text-red-500 text-sm mb-2">{errors.ingredients}</p>}
        
        <div className="space-y-2">
          {ingredients.map((ingredient, index) => (
            <div key={index} className="flex gap-3 items-center bg-gray-50 rounded-lg p-3">
              <input
                type="text"
                value={ingredient.name}
                onChange={(e) => updateIngredient(index, 'name', e.target.value)}
                className="flex-1 px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500 text-sm"
                placeholder="Название"
              />
              <input
                type="number"
                value={ingredient.quantity ?? ''}
                onChange={(e) => updateIngredient(index, 'quantity', e.target.value)}
                className="w-24 px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500 text-sm"
                placeholder="Кол-во"
              />
              <input
                type="text"
                value={ingredient.unit}
                onChange={(e) => updateIngredient(index, 'unit', e.target.value)}
                className="w-28 px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500 text-sm"
                placeholder="Ед. изм"
              />
              {ingredients.length > 1 && (
                <button
                  type="button"
                  onClick={() => removeIngredient(index)}
                  className="px-3 py-2 text-red-600 hover:bg-red-50 rounded-lg transition-colors text-sm font-medium"
                >
                  ✕
                </button>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Шаги приготовления */}
      <div className="mb-8">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-lg font-semibold text-gray-900">
            Шаги приготовления <span className="text-red-500">*</span>
          </h3>
          <button
            type="button"
            onClick={addStep}
            className="px-3 py-1 text-sm bg-orange-100 text-orange-700 rounded-lg hover:bg-orange-200 transition-colors"
          >
            + Добавить
          </button>
        </div>
        {errors.steps && <p className="text-red-500 text-sm mb-2">{errors.steps}</p>}
        
        <div className="space-y-3">
          {steps.map((step, index) => (
            <div key={index} className="border border-gray-200 rounded-lg p-4 bg-gray-50">
              <div className="flex items-start gap-3">
                <div className="flex-shrink-0 w-8 h-8 rounded-full bg-orange-100 text-orange-600 flex items-center justify-center font-bold text-sm">
                  {index + 1}
                </div>
                <div className="flex-1 space-y-3">
                  <textarea
                    value={step.instruction}
                    onChange={(e) => updateStep(index, 'instruction', e.target.value)}
                    rows={2}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500 text-sm resize-none"
                    placeholder="Описание шага"
                  />
                  <div className="flex gap-3">
                    <input
                      type="text"
                      value={step.duration ?? ''}
                      onChange={(e) => updateStep(index, 'duration', e.target.value)}
                      className="flex-1 px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500 text-sm"
                      placeholder="Время (опционально)"
                    />
                    <input
                      type="text"
                      value={step.temperature ?? ''}
                      onChange={(e) => updateStep(index, 'temperature', e.target.value)}
                      className="flex-1 px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500 text-sm"
                      placeholder="Температура (опционально)"
                    />
                  </div>
                </div>
                {steps.length > 1 && (
                  <button
                    type="button"
                    onClick={() => removeStep(index)}
                    className="px-3 py-2 text-red-600 hover:bg-red-50 rounded-lg transition-colors text-sm font-medium"
                  >
                    ✕
                  </button>
                )}
              </div>
            </div>
          ))}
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
          onClick={onCancel}
          disabled={isSubmitting}
          className="flex-1 px-6 py-3 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors font-medium disabled:opacity-50 disabled:cursor-not-allowed"
        >
          Отмена
        </button>
      </div>
    </form>
  );
}
