import { useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, Save, Sparkles } from "lucide-react";
import { useAuth } from "../context/AuthContext";

const STYLE_OPTIONS = [
  "Smart Casual",
  "Minimalist",
  "Streetwear",
  "Formal",
  "Business Casual",
  "Ethnic & Festive",
  "Athleisure",
  "Bohemian",
];

const BUDGET_OPTIONS = [
  { value: "budget", label: "Budget-Friendly" },
  { value: "mid_range", label: "Mid-Range" },
  { value: "luxury", label: "Luxury / Designer" },
];

const FIT_OPTIONS = [
  { value: "slim", label: "Slim Fit" },
  { value: "regular", label: "Regular Fit" },
  { value: "relaxed", label: "Relaxed Fit" },
  { value: "oversized", label: "Oversized" },
];

function parseCommaList(text) {
  return text
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
}

export default function ProfileSettingsPage() {
  const { user, profile, profileLoading, saveProfile } = useAuth();

  const [displayName, setDisplayName] = useState("");
  const [defaultCity, setDefaultCity] = useState("");
  const [genderPresentation, setGenderPresentation] = useState("");
  const [budgetTier, setBudgetTier] = useState("mid_range");
  const [fitPreference, setFitPreference] = useState("regular");
  const [preferredStyles, setPreferredStyles] = useState(["Smart Casual"]);
  const [favoriteColorsText, setFavoriteColorsText] = useState("");
  const [avoidColorsText, setAvoidColorsText] = useState("");
  const [preferredBrandsText, setPreferredBrandsText] = useState("");

  const [saving, setSaving] = useState(false);
  const [saveMessage, setSaveMessage] = useState(null);
  const [saveError, setSaveError] = useState(null);

  useEffect(() => {
    if (!profile) return;
    setDisplayName(profile.display_name || "");
    const prefs = profile.preferences || {};
    setDefaultCity(prefs.default_city || "");
    setGenderPresentation(prefs.gender_presentation || "");
    setBudgetTier(prefs.budget_tier || "mid_range");
    setFitPreference(prefs.fit_preference || "regular");
    setPreferredStyles(prefs.preferred_styles?.length ? prefs.preferred_styles : ["Smart Casual"]);
    setFavoriteColorsText((prefs.favorite_colors || []).join(", "));
    setAvoidColorsText((prefs.avoid_colors || []).join(", "));
    setPreferredBrandsText((prefs.preferred_brands || []).join(", "));
  }, [profile]);

  const toggleStyle = (style) => {
    setPreferredStyles((prev) =>
      prev.includes(style)
        ? prev.length > 1
          ? prev.filter((item) => item !== style)
          : prev
        : [...prev, style]
    );
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setSaveMessage(null);
    setSaveError(null);
    try {
      await saveProfile({
        display_name: displayName.trim() || "StyleMate User",
        preferences: {
          preferred_styles: preferredStyles,
          favorite_colors: parseCommaList(favoriteColorsText),
          avoid_colors: parseCommaList(avoidColorsText),
          default_city: defaultCity.trim(),
          budget_tier: budgetTier,
          preferred_brands: parseCommaList(preferredBrandsText),
          fit_preference: fitPreference,
          gender_presentation: genderPresentation.trim(),
        },
      });
      setSaveMessage("Your profile and fashion preferences have been saved to Firestore.");
    } catch (err) {
      setSaveError(err.message || "Failed to save profile.");
    } finally {
      setSaving(false);
    }
  };

  if (profileLoading && !profile) {
    return (
      <div className="flex items-center gap-3 text-sm text-stone-600 dark:text-zinc-300 py-10">
        <span className="h-5 w-5 rounded-full border-2 border-stone-300 border-t-stone-900 dark:border-zinc-700 dark:border-t-amber-400 animate-spin" />
        Loading your profile...
      </div>
    );
  }

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-amber-100/80 text-amber-900 dark:bg-amber-400/15 dark:text-amber-300 mb-3">
          <Sparkles className="w-3.5 h-3.5" />
          Personalization Profile
        </div>
        <h1 className="font-serif text-3xl font-bold text-stone-900 dark:text-white">
          Profile & Fashion Preferences
        </h1>
        <p className="text-sm text-stone-500 dark:text-zinc-400 mt-1">
          Signed in as <span className="font-medium">{user?.email || profile?.email}</span>. These
          preferences guide Gemini outfit recommendations and verification checks.
        </p>
      </div>

      {saveMessage && (
        <div className="flex items-center gap-2.5 p-4 rounded-xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-900 text-emerald-800 dark:text-emerald-300 text-sm">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{saveMessage}</span>
        </div>
      )}

      {saveError && (
        <div className="flex items-center gap-2.5 p-4 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900 text-rose-700 dark:text-rose-300 text-sm">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{saveError}</span>
        </div>
      )}

      <form
        onSubmit={handleSubmit}
        className="rounded-3xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-6 sm:p-8 space-y-6"
      >
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium text-stone-700 dark:text-zinc-300 mb-1.5">
              Display Name
            </label>
            <input
              type="text"
              required
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm focus:outline-none focus:ring-2 focus:ring-amber-400"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-stone-700 dark:text-zinc-300 mb-1.5">
              Default City (for Weather)
            </label>
            <input
              type="text"
              value={defaultCity}
              onChange={(e) => setDefaultCity(e.target.value)}
              placeholder="e.g., Bengaluru, New York, London"
              className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm focus:outline-none focus:ring-2 focus:ring-amber-400"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-medium text-stone-700 dark:text-zinc-300 mb-2">
            Preferred Aesthetics & Styles
          </label>
          <div className="flex flex-wrap gap-2">
            {STYLE_OPTIONS.map((style) => {
              const selected = preferredStyles.includes(style);
              return (
                <button
                  key={style}
                  type="button"
                  onClick={() => toggleStyle(style)}
                  className={`px-3.5 py-1.5 rounded-full text-xs font-medium border transition ${
                    selected
                      ? "bg-stone-900 text-white border-stone-900 dark:bg-amber-400 dark:text-zinc-950 dark:border-amber-400"
                      : "border-stone-200 dark:border-zinc-700 text-stone-600 dark:text-zinc-300 hover:bg-stone-100 dark:hover:bg-zinc-800"
                  }`}
                >
                  {style}
                </button>
              );
            })}
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-medium text-stone-700 dark:text-zinc-300 mb-1.5">
              Fit Preference
            </label>
            <select
              value={fitPreference}
              onChange={(e) => setFitPreference(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm focus:outline-none focus:ring-2 focus:ring-amber-400"
            >
              {FIT_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-stone-700 dark:text-zinc-300 mb-1.5">
              Shopping Budget Tier
            </label>
            <select
              value={budgetTier}
              onChange={(e) => setBudgetTier(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm focus:outline-none focus:ring-2 focus:ring-amber-400"
            >
              {BUDGET_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-stone-700 dark:text-zinc-300 mb-1.5">
              Wardrobe Focus (Optional)
            </label>
            <input
              type="text"
              value={genderPresentation}
              onChange={(e) => setGenderPresentation(e.target.value)}
              placeholder="e.g., Menswear, Womenswear, Unisex"
              className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm focus:outline-none focus:ring-2 focus:ring-amber-400"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium text-stone-700 dark:text-zinc-300 mb-1.5">
              Favorite Colors (comma-separated)
            </label>
            <input
              type="text"
              value={favoriteColorsText}
              onChange={(e) => setFavoriteColorsText(e.target.value)}
              placeholder="Navy, Cream, Olive, Charcoal"
              className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm focus:outline-none focus:ring-2 focus:ring-amber-400"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-stone-700 dark:text-zinc-300 mb-1.5">
              Colors to Avoid (comma-separated)
            </label>
            <input
              type="text"
              value={avoidColorsText}
              onChange={(e) => setAvoidColorsText(e.target.value)}
              placeholder="Neon Pink, Bright Orange"
              className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm focus:outline-none focus:ring-2 focus:ring-amber-400"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-medium text-stone-700 dark:text-zinc-300 mb-1.5">
            Preferred Brands (Optional, comma-separated)
          </label>
          <input
            type="text"
            value={preferredBrandsText}
            onChange={(e) => setPreferredBrandsText(e.target.value)}
            placeholder="Uniqlo, Zara, H&M, Fabindia"
            className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm focus:outline-none focus:ring-2 focus:ring-amber-400"
          />
        </div>

        <div className="flex justify-end pt-2">
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-stone-900 text-white dark:bg-amber-400 dark:text-zinc-950 font-medium text-sm hover:opacity-90 disabled:opacity-50 transition"
          >
            <Save className="w-4 h-4" />
            {saving ? "Saving..." : "Save Preferences"}
          </button>
        </div>
      </form>
    </div>
  );
}
