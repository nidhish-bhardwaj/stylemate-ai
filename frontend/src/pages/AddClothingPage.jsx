import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertCircle,
  CheckCircle2,
  ImagePlus,
  Loader2,
  Sparkles,
  Upload,
  Wand2,
} from "lucide-react";
import {
  CLOTHING_CATEGORIES,
  FABRIC_WEIGHT_OPTIONS,
  OCCASION_OPTIONS,
  SEASON_OPTIONS,
  STYLE_PRESETS,
} from "../constants/fashionOptions";
import { analyzeClothingImage, createWardrobeItem } from "../services/wardrobeApi";
import { compressClothingImage } from "../utils/imageCompression";

export default function AddClothingPage() {
  const navigate = useNavigate();

  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [category, setCategory] = useState("topwear");
  const [clothingType, setClothingType] = useState("");
  const [mainColor, setMainColor] = useState("");
  const [secondaryColorsText, setSecondaryColorsText] = useState("");
  const [pattern, setPattern] = useState("solid");
  const [style, setStyle] = useState("Smart Casual");
  const [occasions, setOccasions] = useState(["casual_outing"]);
  const [seasons, setSeasons] = useState(["all_season"]);
  const [fabricWeight, setFabricWeight] = useState("medium");
  const [brand, setBrand] = useState("");
  const [purchasePrice, setPurchasePrice] = useState("");
  const [notes, setNotes] = useState("");

  const [analyzing, setAnalyzing] = useState(false);
  const [analysisModel, setAnalysisModel] = useState(null);
  const [analysisWarning, setAnalysisWarning] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);
  const [successMsg, setSuccessMsg] = useState(null);

  const runGeminiAnalysis = async (fileToAnalyze) => {
    setAnalyzing(true);
    setAnalysisWarning(null);
    setAnalysisModel(null);
    try {
      const res = await analyzeClothingImage(fileToAnalyze);
      const a = res?.analysis;
      if (!a) return;

      if (a.category) setCategory(a.category);
      if (a.clothing_type) setClothingType(a.clothing_type);
      if (a.main_color) setMainColor(a.main_color);
      setSecondaryColorsText((a.secondary_colors || []).join(", "));
      if (a.pattern) setPattern(a.pattern);
      if (a.style) setStyle(a.style);
      if (a.occasions?.length) setOccasions(a.occasions);
      if (a.seasons?.length) setSeasons(a.seasons);
      if (a.fabric_weight) setFabricWeight(a.fabric_weight);
      if (a.notes) setNotes(a.notes);
      setAnalysisModel(res.model || "Gemini Vision");
    } catch (err) {
      setAnalysisWarning(
        `${err.message || "Gemini Vision analysis unavailable."} You can still fill the details manually.`
      );
    } finally {
      setAnalyzing(false);
    }
  };

  const handleFileChange = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    setSuccessMsg(null);
    try {
      const compressed = await compressClothingImage(file);
      setSelectedFile(compressed);
      setPreviewUrl(URL.createObjectURL(compressed));
      await runGeminiAnalysis(compressed);
    } catch (err) {
      setError(err.message || "Invalid image file.");
    }
  };

  const toggleMulti = (setter, current, value) => {
    setter(
      current.includes(value)
        ? current.length > 1
          ? current.filter((x) => x !== value)
          : current
        : [...current, value]
    );
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      setError("Please select a clothing photo first.");
      return;
    }

    setSubmitting(true);
    setError(null);
    setSuccessMsg(null);

    try {
      const metadata = {
        category,
        clothing_type: clothingType.trim(),
        main_color: mainColor.trim(),
        secondary_colors: secondaryColorsText
          .split(",")
          .map((c) => c.trim())
          .filter(Boolean),
        pattern: pattern.trim() || "solid",
        style: style.trim() || "Casual",
        occasions,
        seasons,
        fabric_weight: fabricWeight,
        brand: brand.trim(),
        purchase_price: purchasePrice !== "" ? Number(purchasePrice) : null,
        notes: notes.trim(),
      };

      await createWardrobeItem(selectedFile, metadata);
      setSuccessMsg("Clothing item uploaded and saved to your digital wardrobe.");
      setTimeout(() => navigate("/wardrobe"), 900);
    } catch (err) {
      setError(err.message || "Failed to save clothing item.");
    } finally {
      setSubmitting(false);
    }
  };

  const styleOptions = STYLE_PRESETS.includes(style) ? STYLE_PRESETS : [style, ...STYLE_PRESETS];

  return (
    <div className="max-w-4xl space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-amber-100/80 text-amber-900 dark:bg-amber-400/15 dark:text-amber-300 mb-3">
            <Sparkles className="w-3.5 h-3.5" />
            Gemini Vision Auto-Tagging Active
          </div>
          <h1 className="font-serif text-3xl font-bold text-stone-900 dark:text-white">
            Add Clothing Item
          </h1>
          <p className="text-sm text-stone-500 dark:text-zinc-400 mt-1">
            Upload a garment photo—Gemini Vision extracts category, colors, pattern, style,
            occasions, and seasonal suitability for your review.
          </p>
        </div>

        {selectedFile && (
          <button
            type="button"
            disabled={analyzing}
            onClick={() => runGeminiAnalysis(selectedFile)}
            className="inline-flex items-center gap-2 self-start px-3.5 py-2 rounded-xl border border-stone-200 dark:border-zinc-700 text-xs font-semibold hover:bg-stone-100 dark:hover:bg-zinc-800 disabled:opacity-50 transition"
          >
            {analyzing ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <Wand2 className="w-3.5 h-3.5" />
            )}
            {analyzing ? "Analyzing..." : "Re-analyze with Gemini"}
          </button>
        )}
      </div>

      {error && (
        <div className="flex items-center gap-2.5 p-4 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900 text-rose-700 dark:text-rose-300 text-sm">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {analysisWarning && (
        <div className="flex items-center gap-2.5 p-4 rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900 text-amber-800 dark:text-amber-300 text-sm">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{analysisWarning}</span>
        </div>
      )}

      {analysisModel && !analyzing && (
        <div className="flex items-center gap-2.5 p-4 rounded-xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-900 text-emerald-800 dark:text-emerald-300 text-sm">
          <Sparkles className="w-4 h-4 shrink-0" />
          <span>
            Attributes auto-filled by <strong>{analysisModel}</strong>. Review or adjust any field
            before saving.
          </span>
        </div>
      )}

      {successMsg && (
        <div className="flex items-center gap-2.5 p-4 rounded-xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-900 text-emerald-800 dark:text-emerald-300 text-sm">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Image Uploader */}
        <div className="lg:col-span-5">
          <label className="relative block rounded-3xl border-2 border-dashed border-stone-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 p-6 cursor-pointer hover:border-amber-500 transition text-center space-y-4 overflow-hidden">
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp"
              onChange={handleFileChange}
              className="hidden"
            />
            {previewUrl ? (
              <div className="relative">
                <img
                  src={previewUrl}
                  alt="Clothing preview"
                  className="w-full aspect-[4/5] object-cover rounded-2xl"
                />
                {analyzing && (
                  <div className="absolute inset-0 rounded-2xl bg-black/50 backdrop-blur-sm flex flex-col items-center justify-center gap-2 text-white p-4">
                    <Loader2 className="w-7 h-7 animate-spin text-amber-400" />
                    <p className="text-sm font-medium">Analyzing garment with Gemini Vision...</p>
                  </div>
                )}
              </div>
            ) : (
              <div className="aspect-[4/5] flex flex-col items-center justify-center gap-3 text-stone-500 dark:text-zinc-400">
                <span className="p-4 rounded-2xl bg-stone-100 dark:bg-zinc-800">
                  <ImagePlus className="w-8 h-8" />
                </span>
                <div>
                  <p className="font-medium text-stone-900 dark:text-white text-sm">
                    Click to upload garment photo
                  </p>
                  <p className="text-xs mt-1">
                    JPEG, PNG, or WEBP • Auto-tagged by Gemini Vision
                  </p>
                </div>
              </div>
            )}
          </label>
        </div>

        {/* Metadata Form */}
        <div className="lg:col-span-7 rounded-3xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-6 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium mb-1">Category *</label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              >
                {CLOTHING_CATEGORIES.map((c) => (
                  <option key={c.value} value={c.value}>
                    {c.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Clothing Type *</label>
              <input
                type="text"
                required
                value={clothingType}
                onChange={(e) => setClothingType(e.target.value)}
                placeholder="e.g., Oxford Shirt, Slim Jeans, White Sneakers"
                className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium mb-1">Main Color *</label>
              <input
                type="text"
                required
                value={mainColor}
                onChange={(e) => setMainColor(e.target.value)}
                placeholder="e.g., Navy, Ivory, Black"
                className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Secondary Colors</label>
              <input
                type="text"
                value={secondaryColorsText}
                onChange={(e) => setSecondaryColorsText(e.target.value)}
                placeholder="White, Tan (comma-separated)"
                className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-medium mb-1">Style</label>
              <select
                value={style}
                onChange={(e) => setStyle(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              >
                {styleOptions.map((s) => (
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
                placeholder="solid, striped, plaid..."
                className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Fabric Weight</label>
              <select
                value={fabricWeight}
                onChange={(e) => setFabricWeight(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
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
                  className={`px-3 py-1 rounded-full text-xs font-medium border transition ${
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
            <label className="block text-xs font-medium mb-1.5">Seasonal Suitability</label>
            <div className="flex flex-wrap gap-1.5">
              {SEASON_OPTIONS.map((sea) => (
                <button
                  key={sea.value}
                  type="button"
                  onClick={() => toggleMulti(setSeasons, seasons, sea.value)}
                  className={`px-3 py-1 rounded-full text-xs font-medium border transition ${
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
              <label className="block text-xs font-medium mb-1">Brand (Optional)</label>
              <input
                type="text"
                value={brand}
                onChange={(e) => setBrand(e.target.value)}
                placeholder="e.g., Zara, Uniqlo"
                className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Purchase Price (Optional)</label>
              <input
                type="number"
                min="0"
                step="0.01"
                value={purchasePrice}
                onChange={(e) => setPurchasePrice(e.target.value)}
                placeholder="0.00"
                className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium mb-1">Notes (Optional)</label>
            <input
              type="text"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Fit notes, fabric care, or favorite pairings"
              className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
            />
          </div>

          <div className="flex justify-end pt-2">
            <button
              type="submit"
              disabled={submitting || analyzing}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-stone-900 text-white dark:bg-amber-400 dark:text-zinc-950 font-medium text-sm hover:opacity-90 disabled:opacity-50 transition"
            >
              <Upload className="w-4 h-4" />
              {submitting ? "Uploading..." : "Save to Wardrobe"}
            </button>
          </div>
        </div>
      </form>
    </div>
  );
}
