// Пересчет количества ингредиентов по порциям
export function calculatePortions(
  ingredientText: string,
  currentServings: number,
  baseServings: number
): string {
  if (!ingredientText || currentServings === baseServings) {
    return ingredientText;
  }

  const ratio = currentServings / baseServings;
  
  // Извлекаем число из начала строки (например, "500 г мяса" -> 500)
  const match = ingredientText.match(/^([\d.,]+)\s*(.*)$/);
  
  if (!match) {
    return ingredientText;
  }

  const numberStr = match[1].replace(',', '.');
  const number = parseFloat(numberStr);
  const rest = match[2];

  if (isNaN(number)) {
    return ingredientText;
  }

  const newNumber = number * ratio;
  
  // Округление: если целое - без дробей, иначе 2 знака
  const roundedNumber = newNumber % 1 === 0 
    ? Math.round(newNumber) 
    : parseFloat(newNumber.toFixed(2));

  return `${roundedNumber} ${rest}`;
}
