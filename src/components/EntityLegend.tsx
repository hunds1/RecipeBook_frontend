import type { EntityType } from '../types';

const ENTITY_TYPE_LABELS: Record<EntityType, { label: string; description: string }> = {
  PRODUCT: { label: 'Продукт', description: 'Ингредиенты и продукты' },
  QUANTITY: { label: 'Количество', description: 'Числовые значения количества' },
  UNIT: { label: 'Единица', description: 'Единицы измерения' },
  ACTION: { label: 'Действие', description: 'Глаголы и действия' },
  TOOL: { label: 'Инструмент', description: 'Посуда и инструменты' },
  TIME: { label: 'Время', description: 'Временные параметры' },
  TEMPERATURE: { label: 'Температура', description: 'Температурные режимы' },
  OTHER: { label: 'Другое', description: 'Прочие сущности' },
};

const ENTITY_TYPE_COLORS: Record<EntityType, string> = {
  PRODUCT: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  QUANTITY: 'bg-blue-100 text-blue-800 border-blue-200',
  UNIT: 'bg-purple-100 text-purple-800 border-purple-200',
  ACTION: 'bg-amber-100 text-amber-800 border-amber-200',
  TOOL: 'bg-red-100 text-red-800 border-red-200',
  TIME: 'bg-cyan-100 text-cyan-800 border-cyan-200',
  TEMPERATURE: 'bg-orange-100 text-orange-800 border-orange-200',
  OTHER: 'bg-gray-100 text-gray-800 border-gray-200',
};

interface EntityLegendProps {
  excludedTypes?: EntityType[];
}

/**
 * Legend component showing entity types with their colors and descriptions
 */
export default function EntityLegend({ excludedTypes = [] }: EntityLegendProps) {
  const typesToShow = Object.keys(ENTITY_TYPE_LABELS).filter(
    (type) => !excludedTypes.includes(type as EntityType)
  ) as EntityType[];

  return (
    <div className="bg-white rounded-xl p-4 shadow-sm border border-gray-100">
      <h3 className="text-sm font-semibold text-gray-900 mb-3">Легенда типов сущностей</h3>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
        {typesToShow.map((type) => (
          <div key={type} className="flex items-center gap-2">
            <span
              className={`w-3 h-3 rounded-full ${ENTITY_TYPE_COLORS[type].split(' ')[0]}`}
            />
            <div className="flex flex-col">
              <span className="text-xs font-medium text-gray-700">
                {ENTITY_TYPE_LABELS[type].label}
              </span>
              <span className="text-[10px] text-gray-500">
                {ENTITY_TYPE_LABELS[type].description}
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
