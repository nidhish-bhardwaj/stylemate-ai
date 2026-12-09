import { useState } from "react";
import { Save, X } from "lucide-react";
import {
  CLOTHING_CATEGORIES,
  FABRIC_WEIGHT_OPTIONS,
  OCCASION_OPTIONS,
  SEASON_OPTIONS,
  STYLE_PRESETS,
} from "../../constants/fashionOptions";

export default function ClothingEditModal({ item, onClose, onSave }) {
  const [category, setCategory] = useState(item.category);
  const [clothingType, setClothingType] = useState(item.clothing_type);
  const [mainColor, setMainColor] = useState(item.main_color);
  const [secondaryColorsText, setSecondaryColorsText] = useState(
    (item.secondary_colors || []).join(", ")
  );
  const [pattern, setPattern] = useState(item.pattern || "solid");
  const [style, setStyle] = useState(item.style || "Casual");
  const [occasions, setOccasions] = useState(item.occasions || ["casual_outing"]);
  const [seasons, setSeasons] = useState(item.seasons || ["all_season"]);
  const [fabricWeight, setFabricWeight] = useState(item.fabric_weight || "medium");
  const [brand, setBrand] = useState(item.brand || "");
  const [notes, setNotes] = useState(item.notes || "");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);

  const toggleMulti = (setter, list, val) => {
    setter(
      list.includes(val)
        ? list.length > 1
          ? list.filter((x) => x !== val)
          : list
        : [...list, val]
    );
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await onSave(item.id, {
        category,
        clothing_type: clothingType.trim(),
        main_color: mainColor.trim(),
        secondary_colors: secondaryColorsText
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        pattern: pattern.trim(),
        style: style.trim(),
        occasions,
        seasons,
        fabric_weight: fabricWeight,
        brand: brand.trim(),
        notes: notes.trim(),
      });
      onClose();
    } catch (err) {
      setError(err.message || "Failed to update clothing item.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm">
      <div className="w-full max-w-xl max-h-[90vh] overflow-y-auto rounded-3xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-6 shadow-xl space-y-5">
        <div className="flex items-center justify-between">
          <h2 className="font-serif text-2xl font-bold text-stone-900 dark:text-white">
            Edit Wardrobe Item
          </h2>
          <button
            type="button"
            onClick={onClose}
            className="p-2 rounded-lg hover:bg-stone-100 dark:hover:bg-zinc-800"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/30 text-rose-700 dark:text-rose-300 text-sm">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium mb-1">Category</label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              >
                {CLOTHING_CATEGORIES.map((c) => (
                  <option key={c.value} value={c.value}>
                    {c.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Clothing Type</label>
              <input
                type="text"
                required
                value={clothingType}
                onChange={(e) => setClothingType(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium mb-1">Main Color</label>
              <input
                type="text"
                required
                value={mainColor}
                onChange={(e) => setMainColor(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Secondary Colors</label>
              <input
                type="text"
                value={secondaryColorsText}
                onChange={(e) => setSecondaryColorsText(e.target.value)}
                placeholder="White, Navy"
                className="w-full px-3 py-2 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-medium mb-1">Style</label>
              <select
                value={style}
                onChange={(e) => setStyle(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              >
                {STYLE_PRESETS.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Pattern</label>
              <input
                type="text"
                required
                value={pattern}
                onChange={(e) => setPattern(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Fabric Weight</label>
              <select
                value={fabricWeight}
                onChange={(e) => setFabricWeight(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              >
                {FABRIC_WEIGHT_OPTIONS.map((fw) => (
                  <option key={fw.value} value={fw.value}>
                    {fw.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium mb-1.5">Suitable Occasions</label>
            <div className="flex flex-wrap gap-1.5">
              {OCCASION_OPTIONS.map((occ) => (
                <button
                  key={occ.value}
                  type="button"
                  onClick={() => toggleMulti(setOccasions, occasions, occ.value)}
                  className={`px-2.5 py-1 rounded-full text-xs font-medium border transition ${
                    occasions.includes(occ.value)
                      ? "bg-stone-900 text-white border-stone-900 dark:bg-amber-400 dark:text-zinc-950 dark:border-amber-400"
                      : "border-stone-200 dark:border-zinc-700 text-stone-600 dark:text-zinc-300"
                  }`}
                >
                  {occ.label}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium mb-1.5">Seasons</label>
            <div className="flex flex-wrap gap-1.5">
              {SEASON_OPTIONS.map((sea) => (
                <button
                  key={sea.value}
                  type="button"
                  onClick={() => toggleMulti(setSeasons, seasons, sea.value)}
                  className={`px-2.5 py-1 rounded-full text-xs font-medium border transition ${
                    seasons.includes(sea.value)
                      ? "bg-stone-900 text-white border-stone-900 dark:bg-amber-400 dark:text-zinc-950 dark:border-amber-400"
                      : "border-stone-200 dark:border-zinc-700 text-stone-600 dark:text-zinc-300"
                  }`}
                >
                  {sea.label}
                </button>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium mb-1">Brand</label>
              <input
                type="text"
                value={brand}
                onChange={(e) => setBrand(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Notes</label>
              <input
                type="text"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              />
            </div>
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 rounded-xl border border-stone-200 dark:border-zinc-700 text-sm font-medium"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-stone-900 text-white dark:bg-amber-400 dark:text-zinc-950 text-sm font-medium disabled:opacity-50"
            >
              <Save className="w-4 h-4" />
              {saving ? "Saving..." : "Save Changes"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
