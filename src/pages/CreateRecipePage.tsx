import { Link, useNavigate } from 'react-router-dom';
import CreateRecipeForm from '../components/CreateRecipeForm';
import { recipeApi } from '../services/api';

export default function CreateRecipePage() {
  const navigate = useNavigate();

  const handleSave = async (data: { title: string; category: string; rawText: string }) => {
    const response = await recipeApi.createRecipe(data);
    
    if (response.success) {
      navigate('/');
    } else {
      alert(`Ошибка: ${response.message || 'Не удалось создать рецепт'}`);
    }
  };

  const handleCancel = () => {
    navigate('/');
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

      <CreateRecipeForm
        onSave={handleSave}
        onCancel={handleCancel}
      />
    </div>
  );
}
