import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { PlusCircle, Search, Shirt, SlidersHorizontal } from "lucide-react";
import ClothingCard from "../components/wardrobe/ClothingCard";
import ClothingEditModal from "../components/wardrobe/ClothingEditModal";
import { CLOTHING_CATEGORIES, SEASON_OPTIONS } from "../constants/fashionOptions";
import {
  deleteWardrobeItem,
  listWardrobeItems,
  updateWardrobeItem,
} from "../services/wardrobeApi";

export default function WardrobePage() {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [categoriesSummary, setCategoriesSummary] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [categoryFilter, setCategoryFilter] = useState("");
  const [colorFilter, setColorFilter] = useState("");
  const [seasonFilter, setSeasonFilter] = useState("");
  const [searchQuery, setSearchQuery] = useState("");

  const [editingItem, setEditingItem] = useState(null);
  const [deletingId, setDeletingId] = useState(null);

  const fetchItems = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await listWardrobeItems({
        category: categoryFilter || undefined,
        color: colorFilter || undefined,
        season: seasonFilter || undefined,
        search: searchQuery || undefined,
      });
      setItems(data.items || []);
      setTotal(data.total || 0);
      setCategoriesSummary(data.categories_summary || {});
    } catch (err) {
      setError(err.message || "Failed to load your wardrobe.");
    } finally {
      setLoading(false);
    }
  }, [categoryFilter, colorFilter, seasonFilter, searchQuery]);

  useEffect(() => {
    fetchItems();
  }, [fetchItems]);

  const handleSaveEdit = async (itemId, updates) => {
    await updateWardrobeItem(itemId, updates);
    await fetchItems();
  };

  const handleDelete = async (item) => {
    const confirmed = window.confirm(`Remove "${item.clothing_type}" from your wardrobe?`);
    if (!confirmed) return;

    setDeletingId(item.id);
    try {
      await deleteWardrobeItem(item.id);
      await fetchItems();
    } catch (err) {
      setError(err.message || "Failed to delete item.");
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="font-serif text-3xl font-bold text-stone-900 dark:text-white">
            My Digital Wardrobe
          </h1>
          <p className="text-sm text-stone-500 dark:text-zinc-400 mt-1">
            {total} {total === 1 ? "garment" : "garments"} matching current filters
          </p>
        </div>

        <Link
          to="/wardrobe/add"
          className="inline-flex items-center gap-2 self-start px-4 py-2.5 rounded-xl bg-stone-900 text-white dark:bg-amber-400 dark:text-zinc-950 font-medium text-sm hover:opacity-90 transition"
        >
          <PlusCircle className="w-4 h-4" />
          Add Clothing
        </Link>
      </div>

      {/* Category Filter Pills */}
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => setCategoryFilter("")}
          className={`px-3.5 py-1.5 rounded-full text-xs font-medium border transition ${
            categoryFilter === ""
              ? "bg-stone-900 text-white border-stone-900 dark:bg-amber-400 dark:text-zinc-950 dark:border-amber-400"
              : "border-stone-200 dark:border-zinc-700 text-stone-600 dark:text-zinc-300"
          }`}
        >
          All
        </button>
        {CLOTHING_CATEGORIES.map((cat) => (
          <button
            key={cat.value}
            type="button"
            onClick={() => setCategoryFilter(cat.value)}
            className={`px-3.5 py-1.5 rounded-full text-xs font-medium border transition ${
              categoryFilter === cat.value
                ? "bg-stone-900 text-white border-stone-900 dark:bg-amber-400 dark:text-zinc-950 dark:border-amber-400"
                : "border-stone-200 dark:border-zinc-700 text-stone-600 dark:text-zinc-300"
            }`}
          >
            {cat.label}
            {categoriesSummary[cat.value] ? ` (${categoriesSummary[cat.value]})` : ""}
          </button>
        ))}
      </div>

      {/* Search, Color, and Season Filters */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 rounded-2xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-4">
        <div className="relative">
          <Search className="w-4 h-4 text-stone-400 absolute left-3 top-3" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search type, brand, style..."
            className="w-full pl-9 pr-3 py-2 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm focus:outline-none focus:ring-2 focus:ring-amber-400"
          />
        </div>

        <div className="relative">
          <SlidersHorizontal className="w-4 h-4 text-stone-400 absolute left-3 top-3" />
          <input
            type="text"
            value={colorFilter}
            onChange={(e) => setColorFilter(e.target.value)}
            placeholder="Filter by color (e.g., Black, White)"
            className="w-full pl-9 pr-3 py-2 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm focus:outline-none focus:ring-2 focus:ring-amber-400"
          />
        </div>

        <select
          value={seasonFilter}
          onChange={(e) => setSeasonFilter(e.target.value)}
          className="w-full px-3 py-2 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm focus:outline-none focus:ring-2 focus:ring-amber-400"
        >
          <option value="">All Seasons</option>
          {SEASON_OPTIONS.map((sea) => (
            <option key={sea.value} value={sea.value}>
              {sea.label}
            </option>
          ))}
        </select>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900 text-rose-700 dark:text-rose-300 text-sm">
          {error}
        </div>
      )}

      {/* Gallery */}
      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {[1, 2, 3, 4].map((idx) => (
            <div
              key={idx}
              className="h-80 rounded-2xl bg-stone-200/70 dark:bg-zinc-800/70 animate-pulse"
            />
          ))}
        </div>
      ) : items.length === 0 ? (
        <div className="rounded-3xl border border-dashed border-stone-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 p-12 text-center space-y-4">
          <div className="mx-auto w-12 h-12 rounded-2xl bg-stone-100 dark:bg-zinc-800 flex items-center justify-center text-stone-500">
            <Shirt className="w-6 h-6" />
          </div>
          <div className="space-y-1">
            <h2 className="text-lg font-semibold text-stone-900 dark:text-white">
              No clothing items found
            </h2>
            <p className="text-sm text-stone-500 dark:text-zinc-400 max-w-md mx-auto">
              Upload photos of your tops, bottoms, footwear, and accessories to start building your
              personalized AI wardrobe.
            </p>
          </div>
          <Link
            to="/wardrobe/add"
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-stone-900 text-white dark:bg-amber-400 dark:text-zinc-950 font-medium text-sm"
          >
            <PlusCircle className="w-4 h-4" />
            Upload First Item
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {items.map((item) => (
            <ClothingCard
              key={item.id}
              item={item}
              onEdit={setEditingItem}
              onDelete={handleDelete}
              deleting={deletingId === item.id}
            />
          ))}
        </div>
      )}

      {editingItem && (
        <ClothingEditModal
          item={editingItem}
          onClose={() => setEditingItem(null)}
          onSave={handleSaveEdit}
        />
      )}
    </div>
  );
}
