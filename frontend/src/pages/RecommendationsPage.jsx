import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertCircle, CloudSun, Loader2, PlusCircle, Sparkles } from "lucide-react";
import OutfitCard from "../components/outfits/OutfitCard";
import { OCCASION_OPTIONS, STYLE_PRESETS } from "../constants/fashionOptions";
import { useAuth } from "../context/AuthContext";
import {
  generateRecommendations,
  listSavedOutfits,
  toggleOutfitFavorite,
} from "../services/recommendationApi";
import { listWardrobeItems } from "../services/wardrobeApi";
import { fetchWeather } from "../services/weatherApi";

export default function RecommendationsPage() {
  const { profile } = useAuth();

  const [occasion, setOccasion] = useState("college");
  const [preferredStyle, setPreferredStyle] = useState("Smart Casual");
  const [dressCode, setDressCode] = useState("");
  const [city, setCity] = useState("");
  const [temperatureC, setTemperatureC] = useState("");
  const [weatherCondition, setWeatherCondition] = useState("");
  const [rainExpected, setRainExpected] = useState(false);
  const [fetchingWeather, setFetchingWeather] = useState(false);
  const [weatherAdvisory, setWeatherAdvisory] = useState("");
  const [numOutfits, setNumOutfits] = useState(3);
  const [selectedItemIds, setSelectedItemIds] = useState([]);

  const [wardrobeItems, setWardrobeItems] = useState([]);
  const [generatedOutfits, setGeneratedOutfits] = useState([]);
  const [verificationNotices, setVerificationNotices] = useState([]);
  const [savedOutfits, setSavedOutfits] = useState([]);
  const [loadingInitial, setLoadingInitial] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (profile?.preferences?.preferred_styles?.length) {
      setPreferredStyle(profile.preferences.preferred_styles[0]);
    }
    if (profile?.preferences?.default_city) {
      setCity(profile.preferences.default_city);
    }
  }, [profile]);

  const handleFetchWeather = async () => {
    if (!city.trim()) return;
    setFetchingWeather(true);
    setError(null);
    try {
      const w = await fetchWeather(city);
      setTemperatureC(String(w.temperature_c));
      setWeatherCondition(w.condition);
      setRainExpected(Boolean(w.rain_expected));
      setWeatherAdvisory(w.advisory || "");
    } catch (err) {
      setError(err.message || "Could not fetch live weather.");
    } finally {
      setFetchingWeather(false);
    }
  };

  const loadData = useCallback(async () => {
    setLoadingInitial(true);
    try {
      const [wardrobeRes, outfitsRes] = await Promise.all([
        listWardrobeItems(),
        listSavedOutfits(),
      ]);
      setWardrobeItems(wardrobeRes.items || []);
      setSavedOutfits(outfitsRes || []);
    } catch (err) {
      setError(err.message || "Failed to load wardrobe and saved outfits.");
    } finally {
      setLoadingInitial(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const toggleSelectedItem = (itemId) => {
    setSelectedItemIds((prev) =>
      prev.includes(itemId) ? prev.filter((id) => id !== itemId) : [...prev, itemId]
    );
  };

  const hasTopwear = wardrobeItems.some((item) => item.category === "topwear");
  const hasBottomwear = wardrobeItems.some((item) => item.category === "bottomwear");
  const hasOnePiece = wardrobeItems.some((item) => item.category === "one_piece");
  const hasCompleteCoreCloset = (hasTopwear && hasBottomwear) || hasOnePiece;

  const handleGenerate = async (e) => {
    e.preventDefault();
    setGenerating(true);
    setError(null);
    try {
      const weatherPayload =
        temperatureC !== "" || weatherCondition.trim() || rainExpected
          ? {
              temperature_c: temperatureC !== "" ? Number(temperatureC) : null,
              condition: weatherCondition.trim() || null,
              rain_expected: rainExpected,
            }
          : null;

      const res = await generateRecommendations({
        occasion,
        preferred_style: preferredStyle,
        dress_code: dressCode.trim() || null,
        city: city.trim() || null,
        weather: weatherPayload,
        selected_item_ids: selectedItemIds,
        num_outfits: Number(numOutfits),
      });

      if (res.weather_context) {
        setTemperatureC(String(res.weather_context.temperature_c));
        setWeatherCondition(res.weather_context.condition);
        setRainExpected(Boolean(res.weather_context.rain_expected));
        setWeatherAdvisory(res.weather_context.advisory || "");
      }

      setGeneratedOutfits(res.outfits || []);
      setVerificationNotices(res.rejection_notes || []);
      const refreshed = await listSavedOutfits();
      setSavedOutfits(refreshed || []);
    } catch (err) {
      setError(err.message || "Could not generate recommendations.");
    } finally {
      setGenerating(false);
    }
  };

  const handleToggleFavorite = async (outfit) => {
    try {
      const updated = await toggleOutfitFavorite(outfit.id, !outfit.is_favorite);
      setGeneratedOutfits((prev) => prev.map((o) => (o.id === updated.id ? updated : o)));
      setSavedOutfits((prev) => prev.map((o) => (o.id === updated.id ? updated : o)));
    } catch (err) {
      setError(err.message || "Failed to update favorite status.");
    }
  };

  return (
    <div className="space-y-8">
      <div>
        <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-amber-100/80 text-amber-900 dark:bg-amber-400/15 dark:text-amber-300 mb-3">
          <Sparkles className="w-3.5 h-3.5" />
          Powered by Your Real Wardrobe + Gemini AI
        </div>
        <h1 className="font-serif text-3xl font-bold text-stone-900 dark:text-white">
          AI Outfit Stylist
        </h1>
        <p className="text-sm text-stone-500 dark:text-zinc-400 mt-1">
          Select your occasion, style, and weather conditions to generate complete outfits from
          your uploaded clothes only.
        </p>
      </div>

      {error && (
        <div className="flex items-center gap-2.5 p-4 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900 text-rose-700 dark:text-rose-300 text-sm">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {!loadingInitial && wardrobeItems.length > 0 && !hasCompleteCoreCloset && (
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-4 rounded-2xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900 text-amber-900 dark:text-amber-300 text-sm">
          <div>
            <p className="font-semibold">
              Missing core garment category for complete outfits
            </p>
            <p className="text-xs mt-0.5">
              You currently have{" "}
              {!hasTopwear && !hasBottomwear
                ? "no topwear or bottomwear"
                : !hasTopwear
                ? "no topwear (shirt, t-shirt, polo)"
                : "no bottomwear (jeans, trousers)"}
              {!hasOnePiece ? " and no one-piece items" : ""}. Upload a{" "}
              {!hasTopwear ? "topwear" : "bottomwear"} item or edit an existing item&apos;s category
              (such as changing a Two-Piece Suit to One Piece) in My Wardrobe.
            </p>
          </div>
          <div className="flex gap-2 shrink-0">
            <Link
              to="/wardrobe/add"
              className="px-3 py-1.5 rounded-xl bg-stone-900 text-white dark:bg-amber-400 dark:text-zinc-950 text-xs font-semibold"
            >
              Add Clothing
            </Link>
            <Link
              to="/wardrobe"
              className="px-3 py-1.5 rounded-xl border border-amber-300 dark:border-amber-800 text-xs font-semibold"
            >
              My Wardrobe
            </Link>
          </div>
        </div>
      )}

      {!loadingInitial && wardrobeItems.length === 0 ? (
        <div className="rounded-3xl border border-dashed border-stone-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 p-10 text-center space-y-4">
          <h2 className="text-lg font-semibold text-stone-900 dark:text-white">
            Your wardrobe is empty
          </h2>
          <p className="text-sm text-stone-500 dark:text-zinc-400 max-w-md mx-auto">
            StyleMate AI never invents fake clothes. Upload a few tops, bottoms, and shoes first so
            the stylist can build real combinations for you.
          </p>
          <Link
            to="/wardrobe/add"
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-stone-900 text-white dark:bg-amber-400 dark:text-zinc-950 text-sm font-medium"
          >
            <PlusCircle className="w-4 h-4" />
            Add Clothing Items
          </Link>
        </div>
      ) : (
        <form
          onSubmit={handleGenerate}
          className="rounded-3xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-6 space-y-5"
        >
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div>
              <label className="block text-xs font-medium mb-1">Occasion</label>
              <select
                value={occasion}
                onChange={(e) => setOccasion(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              >
                {OCCASION_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium mb-1">Preferred Style</label>
              <select
                value={preferredStyle}
                onChange={(e) => setPreferredStyle(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              >
                {STYLE_PRESETS.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium mb-1">Dress Code (Optional)</label>
              <input
                type="text"
                value={dressCode}
                onChange={(e) => setDressCode(e.target.value)}
                placeholder="e.g., Business Formal, Festive"
                className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-medium mb-1">Outfits to Generate</label>
              <select
                value={numOutfits}
                onChange={(e) => setNumOutfits(Number(e.target.value))}
                className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              >
                <option value={1}>1 Outfit</option>
                <option value={2}>2 Outfits</option>
                <option value={3}>3 Outfits</option>
              </select>
            </div>
          </div>

          {/* Weather Context (Live Open-Meteo or Manual Override) */}
          <div className="space-y-3 pt-1">
            <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
              <div>
                <label className="block text-xs font-medium mb-1">City (Live Weather)</label>
                <div className="flex gap-1.5">
                  <input
                    type="text"
                    value={city}
                    onChange={(e) => setCity(e.target.value)}
                    placeholder="e.g., Bengaluru"
                    className="w-full px-3 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
                  />
                  <button
                    type="button"
                    disabled={fetchingWeather || !city.trim()}
                    onClick={handleFetchWeather}
                    title="Fetch live weather"
                    className="px-3 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 hover:bg-stone-100 dark:hover:bg-zinc-800 disabled:opacity-50"
                  >
                    {fetchingWeather ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <CloudSun className="w-4 h-4" />
                    )}
                  </button>
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Temperature °C</label>
                <input
                  type="number"
                  value={temperatureC}
                  onChange={(e) => setTemperatureC(e.target.value)}
                  placeholder="Auto or manual"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Weather Condition</label>
                <input
                  type="text"
                  value={weatherCondition}
                  onChange={(e) => setWeatherCondition(e.target.value)}
                  placeholder="e.g., Clear Sky, Rain"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
                />
              </div>
              <div className="flex items-end pb-2">
                <label className="inline-flex items-center gap-2 text-sm cursor-pointer">
                  <input
                    type="checkbox"
                    checked={rainExpected}
                    onChange={(e) => setRainExpected(e.target.checked)}
                    className="rounded border-stone-300 text-amber-500 focus:ring-amber-400"
                  />
                  <span>Rain expected</span>
                </label>
              </div>
            </div>
            {weatherAdvisory && (
              <p className="text-xs text-amber-800 dark:text-amber-300">{weatherAdvisory}</p>
            )}
          </div>

          {/* Optional Anchor Items */}
          {wardrobeItems.length > 0 && (
            <div className="space-y-2">
              <p className="text-xs font-medium text-stone-700 dark:text-zinc-300">
                Anchor Pieces (Optional — click items you want to build around):
              </p>
              <div className="flex flex-wrap gap-2">
                {wardrobeItems.slice(0, 12).map((item) => {
                  const selected = selectedItemIds.includes(item.id);
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => toggleSelectedItem(item.id)}
                      className={`px-3 py-1.5 rounded-full text-xs font-medium border transition ${
                        selected
                          ? "bg-stone-900 text-white border-stone-900 dark:bg-amber-400 dark:text-zinc-950 dark:border-amber-400"
                          : "border-stone-200 dark:border-zinc-700 text-stone-600 dark:text-zinc-300 hover:bg-stone-100 dark:hover:bg-zinc-800"
                      }`}
                    >
                      {item.clothing_type} ({item.main_color})
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={generating || loadingInitial}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-stone-900 text-white dark:bg-amber-400 dark:text-zinc-950 font-medium text-sm hover:opacity-90 disabled:opacity-50 transition"
            >
              {generating ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Sparkles className="w-4 h-4" />
              )}
              {generating ? "Styling Outfits..." : "Generate Outfits"}
            </button>
          </div>
        </form>
      )}

      {/* Newly Generated Results */}
      {verificationNotices.length > 0 && (
        <div className="p-4 rounded-2xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900 text-amber-900 dark:text-amber-300 text-xs space-y-1">
          <p className="font-semibold">
            Verification Engine filtered invalid AI candidates before display:
          </p>
          {verificationNotices.map((note) => (
            <p key={note}>• {note}</p>
          ))}
        </div>
      )}

      {generatedOutfits.length > 0 && (
        <section className="space-y-4">
          <h2 className="font-serif text-2xl font-bold text-stone-900 dark:text-white">
            Freshly Styled For You
          </h2>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            {generatedOutfits.map((outfit) => (
              <OutfitCard
                key={outfit.id}
                outfit={outfit}
                onToggleFavorite={handleToggleFavorite}
              />
            ))}
          </div>
        </section>
      )}

      {/* Saved / Previous Outfits */}
      {savedOutfits.length > 0 && (
        <section className="space-y-4">
          <h2 className="font-serif text-xl font-semibold text-stone-900 dark:text-white">
            Saved & Recent Outfits ({savedOutfits.length})
          </h2>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            {savedOutfits.map((outfit) => (
              <OutfitCard
                key={outfit.id}
                outfit={outfit}
                onToggleFavorite={handleToggleFavorite}
              />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
