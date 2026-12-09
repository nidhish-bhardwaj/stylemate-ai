import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Leaf,
  Loader2,
  Recycle,
  ShoppingBag,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import { CLOTHING_CATEGORIES, formatEnumLabel } from "../constants/fashionOptions";
import { useAuth } from "../context/AuthContext";
import { resolveMediaUrl } from "../services/apiClient";
import {
  fetchSmartShopping,
  fetchSustainabilityAnalytics,
  logWardrobeItemWear,
} from "../services/analyticsApi";

export default function ShoppingPage() {
  const { profile } = useAuth();

  const [analytics, setAnalytics] = useState(null);
  const [loadingAnalytics, setLoadingAnalytics] = useState(true);
  const [loggingWearId, setLoggingWearId] = useState(null);

  const [budget, setBudget] = useState("");
  const [brandsText, setBrandsText] = useState("");
  const [preferredCategories, setPreferredCategories] = useState([]);

  const [shoppingResult, setShoppingResult] = useState(null);
  const [loadingShopping, setLoadingShopping] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (profile?.preferences?.preferred_brands?.length && !brandsText) {
      setBrandsText(profile.preferences.preferred_brands.join(", "));
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profile]);

  const loadAnalytics = useCallback(async () => {
    setLoadingAnalytics(true);
    setError(null);
    try {
      const data = await fetchSustainabilityAnalytics();
      setAnalytics(data);
    } catch (err) {
      setError(err.message || "Could not load sustainability analytics.");
    } finally {
      setLoadingAnalytics(false);
    }
  }, []);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  const toggleCategory = (cat) => {
    setPreferredCategories((prev) =>
      prev.includes(cat) ? prev.filter((c) => c !== cat) : [...prev, cat]
    );
  };

  const handleLogWear = async (itemId) => {
    setLoggingWearId(itemId);
    try {
      await logWardrobeItemWear(itemId);
      await loadAnalytics();
    } catch (err) {
      setError(err.message || "Could not log wear.");
    } finally {
      setLoggingWearId(null);
    }
  };

  const handleAnalyzeGaps = async (e) => {
    e.preventDefault();
    setLoadingShopping(true);
    setError(null);
    try {
      const res = await fetchSmartShopping({
        shopping_budget: budget !== "" ? Number(budget) : null,
        preferred_brands: brandsText
          .split(",")
          .map((b) => b.trim())
          .filter(Boolean),
        preferred_categories: preferredCategories,
      });
      setShoppingResult(res);
    } catch (err) {
      setError(err.message || "Could not generate smart shopping suggestions.");
    } finally {
      setLoadingShopping(false);
    }
  };

  return (
    <div className="space-y-8">
      <div>
        <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-emerald-100/80 text-emerald-900 dark:bg-emerald-400/15 dark:text-emerald-300 mb-3">
          <Leaf className="w-3.5 h-3.5" />
          Sustainability First • Optional Smart Shopping
        </div>
        <h1 className="font-serif text-3xl font-bold text-stone-900 dark:text-white">
          Sustainability & Smart Shopping
        </h1>
        <p className="text-sm text-stone-500 dark:text-zinc-400 mt-1">
          Maximize what you already own through utilization tracking, reuse ideas, and optional
          gap-only shopping picks.
        </p>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900 text-rose-700 dark:text-rose-300 text-sm">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Sustainability Analytics */}
      {loadingAnalytics ? (
        <div className="h-40 rounded-3xl bg-stone-200/60 dark:bg-zinc-800/60 animate-pulse" />
      ) : (
        analytics && (
          <section className="space-y-6">
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              <StatCard
                label="Wardrobe Utilization"
                value={`${analytics.utilization_rate_pct}%`}
                sub={`${analytics.worn_items_count} of ${analytics.total_items} pieces worn`}
                Icon={TrendingUp}
              />
              <StatCard
                label="Unworn Pieces"
                value={analytics.unworn_items_count}
                sub="Ready to remix in Stylist"
                Icon={Recycle}
              />
              <StatCard
                label="Total Wears Logged"
                value={analytics.total_wears_logged}
                sub="Tracked across outfits & items"
                Icon={CheckCircle2}
              />
              <StatCard
                label="Cataloged Value"
                value={`$${analytics.estimated_wardrobe_value.toFixed(0)}`}
                sub="Based on optional prices"
                Icon={Leaf}
              />
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Reuse Suggestions */}
              <div className="rounded-3xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-6 space-y-3">
                <h2 className="font-serif text-xl font-semibold text-stone-900 dark:text-white">
                  Reuse & Cost-Saving Intelligence
                </h2>
                <p className="text-xs font-medium text-emerald-700 dark:text-emerald-300 bg-emerald-50 dark:bg-emerald-950/30 px-3 py-2 rounded-xl border border-emerald-200/70 dark:border-emerald-900/60">
                  {analytics.cost_saving_tip}
                </p>
                <ul className="space-y-2 pt-1">
                  {analytics.reuse_suggestions.map((tip) => (
                    <li
                      key={tip}
                      className="flex items-start gap-2 text-sm text-stone-600 dark:text-zinc-300"
                    >
                      <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 mt-2 shrink-0" />
                      <span>{tip}</span>
                    </li>
                  ))}
                </ul>
              </div>

              {/* Least-Worn Rescue List */}
              <div className="rounded-3xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-6 space-y-3">
                <h2 className="font-serif text-xl font-semibold text-stone-900 dark:text-white">
                  Least-Worn Pieces to Re-Wear
                </h2>
                {analytics.least_worn_items.length === 0 ? (
                  <p className="text-sm text-stone-500 dark:text-zinc-400">
                    Add clothing items to track wear frequency.
                  </p>
                ) : (
                  <div className="space-y-2.5">
                    {analytics.least_worn_items.map((item) => (
                      <div
                        key={item.id}
                        className="flex items-center justify-between gap-3 p-2.5 rounded-2xl border border-stone-200 dark:border-zinc-800 bg-stone-50 dark:bg-zinc-950"
                      >
                        <div className="flex items-center gap-3 min-w-0">
                          <div className="w-11 h-11 rounded-xl bg-stone-200 dark:bg-zinc-800 overflow-hidden shrink-0">
                            {item.image_url && (
                              <img
                                src={resolveMediaUrl(item.image_url)}
                                alt={item.clothing_type}
                                className="w-full h-full object-cover"
                              />
                            )}
                          </div>
                          <div className="min-w-0">
                            <p className="text-sm font-semibold text-stone-900 dark:text-white truncate">
                              {item.clothing_type}
                            </p>
                            <p className="text-xs text-stone-500 dark:text-zinc-400">
                              {item.main_color} • Worn {item.wear_count}x
                              {item.cost_per_wear != null ? ` • $${item.cost_per_wear}/wear` : ""}
                            </p>
                          </div>
                        </div>

                        <button
                          type="button"
                          disabled={loggingWearId === item.id}
                          onClick={() => handleLogWear(item.id)}
                          className="px-3 py-1.5 rounded-xl border border-stone-200 dark:border-zinc-700 text-xs font-medium hover:bg-stone-900 hover:text-white dark:hover:bg-amber-400 dark:hover:text-zinc-950 transition shrink-0"
                        >
                          {loggingWearId === item.id ? "Saving..." : "Log Wear"}
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </section>
        )
      )}

      {/* Optional Smart Shopping Assistant */}
      <section className="rounded-3xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-6 sm:p-8 space-y-6">
        <div className="flex items-start gap-3">
          <span className="p-2.5 rounded-xl bg-amber-100/80 dark:bg-amber-400/15 text-amber-800 dark:text-amber-300">
            <ShoppingBag className="w-5 h-5" />
          </span>
          <div>
            <h2 className="font-serif text-2xl font-bold text-stone-900 dark:text-white">
              Optional Wardrobe Gap Analyzer
            </h2>
            <p className="text-sm text-stone-500 dark:text-zinc-400 mt-0.5">
              Only check this when you want to see which single missing item would unlock the most
              combinations with clothes you already own.
            </p>
          </div>
        </div>

        <form onSubmit={handleAnalyzeGaps} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium mb-1">
                Optional Shopping Budget ($)
              </label>
              <input
                type="number"
                min="0"
                value={budget}
                onChange={(e) => setBudget(e.target.value)}
                placeholder="e.g., 100"
                className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-medium mb-1">
                Preferred Brands (Optional, comma-separated)
              </label>
              <input
                type="text"
                value={brandsText}
                onChange={(e) => setBrandsText(e.target.value)}
                placeholder="Uniqlo, Zara, Veja"
                className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium mb-1.5">
              Focus Categories (Optional)
            </label>
            <div className="flex flex-wrap gap-2">
              {CLOTHING_CATEGORIES.map((cat) => (
                <button
                  key={cat.value}
                  type="button"
                  onClick={() => toggleCategory(cat.value)}
                  className={`px-3 py-1.5 rounded-full text-xs font-medium border transition ${
                    preferredCategories.includes(cat.value)
                      ? "bg-stone-900 text-white border-stone-900 dark:bg-amber-400 dark:text-zinc-950 dark:border-amber-400"
                      : "border-stone-200 dark:border-zinc-700 text-stone-600 dark:text-zinc-300"
                  }`}
                >
                  {cat.label}
                </button>
              ))}
            </div>
          </div>

          <button
            type="submit"
            disabled={loadingShopping}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-stone-900 text-white dark:bg-amber-400 dark:text-zinc-950 text-sm font-medium disabled:opacity-50"
          >
            {loadingShopping ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Sparkles className="w-4 h-4" />
            )}
            {loadingShopping ? "Analyzing Closet Gaps..." : "Analyze Wardrobe Gaps"}
          </button>
        </form>

        {shoppingResult && (
          <div className="space-y-5 pt-4 border-t border-stone-200 dark:border-zinc-800">
            <div className="p-4 rounded-2xl bg-stone-50 dark:bg-zinc-950 border border-stone-200 dark:border-zinc-800 space-y-2">
              <p className="text-sm font-medium text-stone-900 dark:text-white">
                {shoppingResult.wardrobe_summary}
              </p>
              <p className="text-xs text-emerald-700 dark:text-emerald-300">
                {shoppingResult.optional_notice}
              </p>
            </div>

            {shoppingResult.reuse_before_buying_tips?.length > 0 && (
              <div className="space-y-1.5">
                <p className="text-xs font-semibold uppercase tracking-wider text-stone-500">
                  Try These Existing Combinations First
                </p>
                {shoppingResult.reuse_before_buying_tips.map((tip) => (
                  <p key={tip} className="text-sm text-stone-600 dark:text-zinc-300">
                    • {tip}
                  </p>
                ))}
              </div>
            )}

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {shoppingResult.suggestions.map((sug) => (
                <div
                  key={sug.recommended_item}
                  className="p-5 rounded-2xl border border-stone-200 dark:border-zinc-800 bg-stone-50/70 dark:bg-zinc-950/60 space-y-2"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold uppercase text-amber-700 dark:text-amber-400">
                      {formatEnumLabel(sug.category, CLOTHING_CATEGORIES)}
                    </span>
                    <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold capitalize bg-white dark:bg-zinc-900 border border-stone-200 dark:border-zinc-700">
                      {sug.priority} priority
                    </span>
                  </div>
                  <h3 className="font-serif text-lg font-bold text-stone-900 dark:text-white">
                    {sug.recommended_item}
                  </h3>
                  <p className="text-xs text-stone-600 dark:text-zinc-300">{sug.gap_reason}</p>
                  <p className="text-xs text-stone-500 dark:text-zinc-400">
                    <strong>Pairing:</strong> {sug.pairing_potential}
                  </p>
                  <div className="flex flex-wrap items-center justify-between gap-2 pt-2 text-xs text-stone-600 dark:text-zinc-300">
                    <span>Est. {sug.estimated_price_range}</span>
                    {sug.suggested_brands?.length > 0 && (
                      <span>Brands: {sug.suggested_brands.join(", ")}</span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </section>
    </div>
  );
}

function StatCard({ label, value, sub, Icon }) {
  return (
    <div className="rounded-2xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5">
      <div className="flex items-center justify-between text-stone-500 dark:text-zinc-400 text-xs font-medium">
        <span>{label}</span>
        <Icon className="w-4 h-4" />
      </div>
      <p className="text-3xl font-bold mt-2 text-stone-900 dark:text-white">{value}</p>
      <p className="text-xs text-stone-500 dark:text-zinc-400 mt-1">{sub}</p>
    </div>
  );
}
