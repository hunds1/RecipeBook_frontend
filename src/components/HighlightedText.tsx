import type { RecipeEntity } from '../types';

interface HighlightedTextProps {
  text: string;
  entities: RecipeEntity[];
  showNotes?: boolean;
}

/**
 * Component for rendering text with entity highlighting based on start/end positions
 * End position is exclusive (text.slice(start, end))
 */
export default function HighlightedText({ text, entities, showNotes = true }: HighlightedTextProps) {
  // Sort entities by start position
  const sortedEntities = [...entities].sort((a, b) => a.start - b.start);

  // Build segments
  const segments: Array<{ text: string; entity?: RecipeEntity; isHighlighted: boolean }> = [];
  let currentPosition = 0;

  for (const entity of sortedEntities) {
    // Add text before entity
    if (entity.start > currentPosition) {
      segments.push({
        text: text.slice(currentPosition, entity.start),
        isHighlighted: false,
      });
    }

    // Add highlighted entity text
    if (entity.start < entity.end) {
      segments.push({
        text: text.slice(entity.start, entity.end),
        entity,
        isHighlighted: true,
      });
    }

    currentPosition = Math.max(currentPosition, entity.end);
  }

  // Add remaining text after last entity
  if (currentPosition < text.length) {
    segments.push({
      text: text.slice(currentPosition),
      isHighlighted: false,
    });
  }

  // Get color class based on entity type
  const getEntityColorClass = (type: RecipeEntity['type']): string => {
    const colorMap: Record<RecipeEntity['type'], string> = {
      PRODUCT: 'bg-emerald-100 text-emerald-800 border-emerald-200',
      QUANTITY: 'bg-blue-100 text-blue-800 border-blue-200',
      UNIT: 'bg-purple-100 text-purple-800 border-purple-200',
      ACTION: 'bg-amber-100 text-amber-800 border-amber-200',
      TOOL: 'bg-red-100 text-red-800 border-red-200',
      TIME: 'bg-cyan-100 text-cyan-800 border-cyan-200',
      TEMPERATURE: 'bg-orange-100 text-orange-800 border-orange-200',
      OTHER: 'bg-gray-100 text-gray-800 border-gray-200',
    };
    return colorMap[type] || colorMap.OTHER;
  };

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
