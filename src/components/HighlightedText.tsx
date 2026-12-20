import type { RecipeEntity } from '../types';

const ENTITY_COLOR_CLASS: Record<string, string> = {
  PRODUCT: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  QUANTITY: 'bg-blue-100 text-blue-800 border-blue-200',
  QUANTITY_TEXT: 'bg-blue-100 text-blue-800 border-blue-200',
  UNIT: 'bg-purple-100 text-purple-800 border-purple-200',
  ACTION: 'bg-amber-100 text-amber-800 border-amber-200',
  TOOL: 'bg-red-100 text-red-800 border-red-200',
  EQUIPMENT: 'bg-red-100 text-red-800 border-red-200',
  TIME: 'bg-cyan-100 text-cyan-800 border-cyan-200',
  DURATION: 'bg-cyan-100 text-cyan-800 border-cyan-200',
  TEMPERATURE: 'bg-orange-100 text-orange-800 border-orange-200',
  STATE: 'bg-sky-100 text-sky-800 border-sky-200',
  FORM: 'bg-lime-100 text-lime-800 border-lime-200',
  READINESS: 'bg-teal-100 text-teal-800 border-teal-200',
  HEAT_LEVEL: 'bg-rose-100 text-rose-800 border-rose-200',
  HEAT_SOURCE: 'bg-rose-100 text-rose-800 border-rose-200',
  DISH: 'bg-fuchsia-100 text-fuchsia-800 border-fuchsia-200',
  SERVINGS: 'bg-indigo-100 text-indigo-800 border-indigo-200',
  OTHER: 'bg-gray-100 text-gray-800 border-gray-200',
};

/** Цвет подсветки по типу сущности (типы из Excel-разметки и упрощённого набора). */
export function entityColorClass(type: string): string {
  return ENTITY_COLOR_CLASS[type] || ENTITY_COLOR_CLASS.OTHER;
}

interface HighlightedTextProps {
  text: string;
  entities: RecipeEntity[];
  showNotes?: boolean;
}

/**
 * Компонент подсветки сущностей в тексте по позициям start/end.
 * Позиция end не включается в диапазон (text.slice(start, end)).
 */
export default function HighlightedText({ text, entities, showNotes = true }: HighlightedTextProps) {
  // Сортируем сущности по начальной позиции
  const sortedEntities = [...entities].sort((a, b) => a.start - b.start);

  // Формируем сегменты текста
  const segments: Array<{ text: string; entity?: RecipeEntity; isHighlighted: boolean }> = [];
  let currentPosition = 0;

  for (const entity of sortedEntities) {
    // Добавляем текст перед сущностью
    if (entity.start > currentPosition) {
      segments.push({
        text: text.slice(currentPosition, entity.start),
        isHighlighted: false,
      });
    }

    // Добавляем подсвеченный фрагмент сущности
    if (entity.start < entity.end) {
      segments.push({
        text: text.slice(entity.start, entity.end),
        entity,
        isHighlighted: true,
      });
    }

    currentPosition = Math.max(currentPosition, entity.end);
  }

  // Добавляем оставшийся текст после последней сущности
  if (currentPosition < text.length) {
    segments.push({
      text: text.slice(currentPosition),
      isHighlighted: false,
    });
  }

  // Подбираем цвет по типу сущности
  const getEntityColorClass = (type: RecipeEntity['type']): string => entityColorClass(type);

  return (
    <span className="whitespace-pre-wrap">
      {segments.map((segment, index) => {
        if (!segment.isHighlighted || !segment.entity) {
          return <span key={index}>{segment.text}</span>;
        }

        const entity = segment.entity;
        const colorClass = getEntityColorClass(entity.type);

        return (
          <mark
            key={index}
            data-type={entity.type}
            className={`px-1 rounded border ${colorClass} cursor-help transition-colors hover:opacity-80`}
            title={`${entity.type}: ${entity.normalized}${entity.note ? ` (${entity.note})` : ''}`}
          >
            {segment.text}
            {showNotes && entity.note && (
              <span className="text-xs ml-1 opacity-75">({entity.note})</span>
            )}
          </mark>
        );
      })}
    </span>
  );
}
