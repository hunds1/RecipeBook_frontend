interface RecipeBadgeProps {
  status?: string;
}

/**
 * Badge component to show recipe source (database or user-created)
 */
export default function RecipeBadge({ status }: RecipeBadgeProps) {
  if (!status) {
    return null;
  }

  const isUserCreated = status === 'user' || status === 'draft';

  if (isUserCreated) {
    return (
      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-orange-100 text-orange-800 border border-orange-200">
        Рецепт пользователя
      </span>
    );
  }

  return (
    <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800 border border-blue-200">
      Из базы
    </span>
  );
}
