// Current types (used with mock data)
export interface RecipeIngredient {
  id: number;
  name: string;
  quantity: number | null;
  unit: string | null;
  quantityText: string | null;
}

export interface CookingStep {
  id: number;
  stepNumber: number;
  instruction: string;
  duration: string | null;
  temperature: string | null;
}

export interface Recipe {
  id: number;
  name: string;
  description: string;
  baseServings: number;
  cookingTime: string;
  category: string;
  image?: string; // Optional image URL
  source?: string; // Recipe source/book
  status?: string; // Recipe status (draft, published, etc.)
  notes?: string; // Additional notes
  author?: string; // Recipe author name
  rawText?: string; // Raw text for backend parsing
  ingredientsText?: string; // Raw text for entity highlighting
  preparationText?: string; // Raw text for entity highlighting
  entities?: any[]; // Parsed entities for highlighting (empty for user-created recipes)
  ingredients: RecipeIngredient[];
  steps: CookingStep[];
}

// Future types for backend integration (with entity highlighting)
// These types will be used when the backend provides parsed recipe data
// with entity positions for text highlighting

export type EntityType = 
  | 'PRODUCT'
  | 'QUANTITY'
  | 'UNIT'
  | 'ACTION'
  | 'TOOL'
  | 'TIME'
  | 'TEMPERATURE'
  | 'OTHER';

export type RecipePart = 'ingredients' | 'preparation';

export interface RecipeEntity {
  id: string;
  recipe_id: number;
  fragment: string; // The actual text fragment
  start: number; // Start position (0-based, inclusive)
  end: number; // End position (exclusive)
  type: EntityType;
  normalized: string; // Normalized/canonical form
  note?: string; // Optional note (alternatives, optional, etc.)
  part: RecipePart; // Which part of the recipe this entity belongs to
}

export interface ParsedRecipe {
  id: number;
  name: string;
  description: string;
  baseServings: number;
  cookingTime: string;
  category: string;
  source?: string; // Recipe source/book
  status?: string; // Recipe status (draft, published, etc.)
  notes?: string; // Additional notes
  
  // Raw text fragments (for highlighting)
  ingredientsText: string;
  preparationText: string;
  
  // Parsed entities with positions
  entities: RecipeEntity[];
}

// Helper type for text segments with highlighting
export interface TextSegment {
  text: string;
  entity?: RecipeEntity;
  isHighlighted: boolean;
}
