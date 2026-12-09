import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Heart, Leaf, PlusCircle, Shirt, Sparkles } from "lucide-react";
import OutfitCard from "../components/outfits/OutfitCard";
import WeatherBanner from "../components/outfits/WeatherBanner";
import { useAuth } from "../context/AuthContext";
import { resolveMediaUrl } from "../services/apiClient";
import { fetchSustainabilityAnalytics } from "../services/analyticsApi";
import { listSavedOutfits, toggleOutfitFavorite } from "../services/recommendationApi";
import { listWardrobeItems } from "../services/wardrobeApi";

export default function DashboardPage() {
  const { profile } = useAuth();
  const [wardrobe, setWardrobe] = useState({ items: [], total: 0, categories_summary: {} });
  const [outfits, setOutfits] = useState([]);
  const [sustainability, setSustainability] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      try {
        const [wardrobeData, outfitsData, analyticsData] = await Promise.all([
          listWardrobeItems(),
          listSavedOutfits(),
          fetchSustainabilityAnalytics(),
        ]);
        if (active) {
          setWardrobe(wardrobeData);
          setOutfits(outfitsData || []);
          setSustainability(analyticsData);
        }
      } catch (err) {
        if (active) setError(err.message || "Could not load dashboard data.");
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  const handleToggleFavorite = async (outfit) => {
    try {
      const updated = await toggleOutfitFavorite(outfit.id, !outfit.is_favorite);
      setOutfits((prev) => prev.map((o) => (o.id === updated.id ? updated : o)));
    } catch (err) {
      setError(err.message || "Could not update favorite.");
    }
  };

  const recentItems = (wardrobe.items || []).slice(0, 4);
  const favoriteOutfits = outfits.filter((o) => o.is_favorite);
  const displayedOutfits = (favoriteOutfits.length > 0 ? favoriteOutfits : outfits).slice(0, 3);

  return (
    <div className="space-y-8">
      {/* Greeting & Quick Actions */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="font-serif text-3xl font-bold text-stone-900 dark:text-white">
            Welcome back{profile?.display_name ? `, ${profile.display_name}` : ""}
          </h1>
          <p className="text-sm text-stone-500 dark:text-zinc-400 mt-1">
            Your real-time wardrobe inventory and AI outfit workspace.
          </p>
        </div>

        <div className="flex flex-wrap gap-2.5">
          <Link
            to="/wardrobe/add"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 text-sm font-medium hover:bg-stone-100 dark:hover:bg-zinc-800 transition"
          >
            <PlusCircle className="w-4 h-4" />
            Add Clothing
          </Link>
          <Link
            to="/recommendations"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-stone-900 text-white dark:bg-amber-400 dark:text-zinc-950 font-medium text-sm hover:opacity-90 transition"
          >
            <Sparkles className="w-4 h-4" />
            Get Outfit Ideas
          </Link>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900 text-rose-700 dark:text-rose-300 text-sm">
          {error}
        </div>
      )}

      {/* Live Weather Banner */}
      <WeatherBanner defaultCity={profile?.preferences?.default_city || ""} />

      {/* Key Metrics */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-2xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5">
          <div className="flex items-center justify-between text-stone-500 dark:text-zinc-400 text-xs font-medium">
            <span>Total Wardrobe Items</span>
            <Shirt className="w-4 h-4" />
          </div>
          <p className="text-3xl font-bold mt-2 text-stone-900 dark:text-white">
            {loading ? "—" : wardrobe.total}
          </p>
        </div>

        <div className="rounded-2xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5">
          <div className="flex items-center justify-between text-stone-500 dark:text-zinc-400 text-xs font-medium">
            <span>Saved Outfits</span>
            <Sparkles className="w-4 h-4" />
          </div>
          <p className="text-3xl font-bold mt-2 text-stone-900 dark:text-white">
            {loading ? "—" : outfits.length}
          </p>
        </div>

        <div className="rounded-2xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5">
          <div className="flex items-center justify-between text-stone-500 dark:text-zinc-400 text-xs font-medium">
            <span>Favorite Looks</span>
            <Heart className="w-4 h-4" />
          </div>
          <p className="text-3xl font-bold mt-2 text-stone-900 dark:text-white">
            {loading ? "—" : favoriteOutfits.length}
          </p>
        </div>

        <div className="rounded-2xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5">
          <div className="flex items-center justify-between text-stone-500 dark:text-zinc-400 text-xs font-medium">
            <span>Wardrobe Utilization</span>
            <Leaf className="w-4 h-4 text-emerald-500" />
          </div>
          <p className="text-3xl font-bold mt-2 text-stone-900 dark:text-white">
            {loading ? "—" : `${sustainability?.utilization_rate_pct ?? 0}%`}
          </p>
        </div>
      </div>

      {/* Recommended / Favorite Outfits */}
      {displayedOutfits.length > 0 && (
        <section className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-serif text-xl font-semibold text-stone-900 dark:text-white">
              {favoriteOutfits.length > 0 ? "Favorite Outfits" : "Recent Outfit Recommendations"}
            </h2>
            <Link
              to="/recommendations"
              className="text-sm font-medium text-amber-700 dark:text-amber-400 hover:underline"
            >
              Open Stylist
            </Link>
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            {displayedOutfits.map((outfit) => (
              <OutfitCard
                key={outfit.id}
                outfit={outfit}
                onToggleFavorite={handleToggleFavorite}
              />
            ))}
          </div>
        </section>
      )}

      {/* Recently Added Clothes */}
      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="font-serif text-xl font-semibold text-stone-900 dark:text-white">
            Recently Added Clothes
          </h2>
          <Link
            to="/wardrobe"
            className="text-sm font-medium text-amber-700 dark:text-amber-400 hover:underline"
          >
            View all
          </Link>
        </div>

        {loading ? (
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            {[1, 2, 3, 4].map((idx) => (
              <div
                key={idx}
                className="h-56 rounded-2xl bg-stone-200/70 dark:bg-zinc-800/70 animate-pulse"
              />
            ))}
          </div>
        ) : recentItems.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-stone-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 p-8 text-center text-sm text-stone-500 dark:text-zinc-400">
            Your closet is empty. Add your first clothing item to see it here!
          </div>
        ) : (
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            {recentItems.map((item) => (
              <div
                key={item.id}
                className="rounded-2xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 overflow-hidden"
              >
                <div className="aspect-[4/5] bg-stone-100 dark:bg-zinc-800">
                  {item.image_url && (
                    <img
                      src={resolveMediaUrl(item.image_url)}
                      alt={item.clothing_type}
                      className="w-full h-full object-cover"
                    />
                  )}
                </div>
                <div className="p-3">
                  <p className="font-semibold text-sm text-stone-900 dark:text-white truncate">
                    {item.clothing_type}
                  </p>
                  <p className="text-xs text-stone-500 dark:text-zinc-400">
                    {item.main_color} • {item.style}
                  </p>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
