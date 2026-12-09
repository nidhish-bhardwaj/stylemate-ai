export const CLOTHING_CATEGORIES = [
  { value: "topwear", label: "Topwear" },
  { value: "bottomwear", label: "Bottomwear" },
  { value: "footwear", label: "Footwear" },
  { value: "outerwear", label: "Outerwear" },
  { value: "one_piece", label: "One Piece / Dress / Suit" },
  { value: "accessory", label: "Accessory" },
];

export const OCCASION_OPTIONS = [
  { value: "college", label: "College" },
  { value: "office", label: "Office" },
  { value: "job_interview", label: "Job Interview" },
  { value: "party", label: "Party" },
  { value: "wedding", label: "Wedding" },
  { value: "casual_outing", label: "Casual Outing" },
  { value: "travel", label: "Travel" },
  { value: "formal_meeting", label: "Formal Meeting" },
  { value: "festival", label: "Festival" },
];

export const SEASON_OPTIONS = [
  { value: "all_season", label: "All Season" },
  { value: "spring", label: "Spring" },
  { value: "summer", label: "Summer" },
  { value: "autumn", label: "Autumn" },
  { value: "winter", label: "Winter" },
];

export const FABRIC_WEIGHT_OPTIONS = [
  { value: "light", label: "Light (Linen, Cotton)" },
  { value: "medium", label: "Medium (Denim, Oxford)" },
  { value: "heavy", label: "Heavy (Wool, Fleece)" },
];

export const STYLE_PRESETS = [
  "Casual",
  "Smart Casual",
  "Formal",
  "Minimalist",
  "Streetwear",
  "Ethnic & Festive",
  "Athleisure",
  "Bohemian",
];

export function formatEnumLabel(value, options) {
  const found = options.find((opt) => opt.value === value);
  return found ? found.label : value;
}
