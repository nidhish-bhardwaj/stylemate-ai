import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  Camera,
  CheckCircle2,
  ImagePlus,
  Loader2,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import { resolveMediaUrl } from "../services/apiClient";
import { generateTryOnPreview, getTryOnStatus } from "../services/tryonApi";
import { listWardrobeItems } from "../services/wardrobeApi";
import { compressClothingImage } from "../utils/imageCompression";

export default function TryOnPage() {
  const [statusInfo, setStatusInfo] = useState(null);
  const [wardrobeItems, setWardrobeItems] = useState([]);
  const [selectedItemId, setSelectedItemId] = useState("");
  const [garmentDescription, setGarmentDescription] = useState("");
  const [autoCrop, setAutoCrop] = useState(false);
  const [personFile, setPersonFile] = useState(null);
  const [personPreview, setPersonPreview] = useState("");
  const [result, setResult] = useState(null);

  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      try {
        const [statusRes, wardrobeRes] = await Promise.all([
          getTryOnStatus(),
          listWardrobeItems(),
        ]);
        if (!active) return;
        setStatusInfo(statusRes);
        const items = wardrobeRes.items || [];
        setWardrobeItems(items);
        if (items.length > 0) {
          setSelectedItemId(items[0].id);
          setGarmentDescription(`${items[0].main_color} ${items[0].clothing_type}`);
        }
      } catch (err) {
        if (active) setError(err.message || "Could not check Virtual Try-On module status.");
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  const handleGarmentChange = (itemId) => {
    setSelectedItemId(itemId);
    const chosen = wardrobeItems.find((it) => it.id === itemId);
    if (chosen) {
      setGarmentDescription(`${chosen.main_color} ${chosen.clothing_type}`);
    }
  };

  const handlePersonPhoto = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    try {
      const compressed = await compressClothingImage(file);
      setPersonFile(compressed);
      setPersonPreview(URL.createObjectURL(compressed));
      setResult(null);
    } catch (err) {
      setError(err.message || "Invalid photograph.");
    }
  };

  const handleGenerate = async (e) => {
    e.preventDefault();
    if (!personFile || !selectedItemId) return;
    setGenerating(true);
    setError(null);
    try {
      const res = await generateTryOnPreview(
        personFile,
        selectedItemId,
        garmentDescription,
        autoCrop
      );
      setResult(res);
    } catch (err) {
      setError(err.message || "Virtual Try-On generation failed.");
    } finally {
      setGenerating(false);
    }
  };

  const selectedGarment = wardrobeItems.find((it) => it.id === selectedItemId);

  return (
    <div className="max-w-5xl space-y-6">
      <div>
        <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-amber-100/80 text-amber-900 dark:bg-amber-400/15 dark:text-amber-300 mb-3">
          <Camera className="w-3.5 h-3.5" />
          {statusInfo?.provider === "idm-vton"
            ? `IDM-VTON (${statusInfo.model})`
            : "Virtual Try-On Module"}
        </div>
        <h1 className="font-serif text-3xl font-bold text-stone-900 dark:text-white">
          Virtual Try-On
        </h1>
        <p className="text-sm text-stone-500 dark:text-zinc-400 mt-1">
          Upload a full- or half-body photograph and preview any garment from your digital wardrobe
          powered by <strong>IDM-VTON</strong>.
        </p>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900 text-rose-700 dark:text-rose-300 text-sm">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div className="py-10 text-sm text-stone-500">Checking Virtual Try-On availability...</div>
      ) : statusInfo && !statusInfo.available ? (
        <div className="rounded-3xl border border-amber-200 dark:border-amber-900/60 bg-amber-50/70 dark:bg-amber-950/20 p-6 sm:p-8 space-y-4">
          <div className="flex items-start gap-3">
            <ShieldAlert className="w-6 h-6 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
            <div className="space-y-1">
              <h2 className="font-semibold text-stone-900 dark:text-white">
                Virtual Try-On Requires Configuration
              </h2>
              <p className="text-sm text-stone-600 dark:text-zinc-300">{statusInfo.reason}</p>
            </div>
          </div>

          <div className="rounded-2xl bg-white dark:bg-zinc-900 border border-stone-200 dark:border-zinc-800 p-4 space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider text-stone-500 dark:text-zinc-400">
              Setup Checklist ({statusInfo.model})
            </p>
            <ul className="space-y-1.5 text-xs text-stone-700 dark:text-zinc-300">
              {statusInfo.setup_requirements.map((req) => (
                <li key={req} className="flex items-start gap-2">
                  <span className="h-1.5 w-1.5 rounded-full bg-amber-500 mt-1.5 shrink-0" />
                  <span>{req}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      ) : wardrobeItems.length === 0 ? (
        <div className="rounded-3xl border border-dashed border-stone-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 p-10 text-center space-y-3">
          <p className="font-semibold text-stone-900 dark:text-white">
            Add clothes to your wardrobe first
          </p>
          <p className="text-sm text-stone-500 dark:text-zinc-400">
            Select a real garment from your wardrobe to try it on virtually.
          </p>
          <Link
            to="/wardrobe/add"
            className="inline-flex px-4 py-2 rounded-xl bg-stone-900 text-white dark:bg-amber-400 dark:text-zinc-950 text-sm font-medium"
          >
            Add Clothing
          </Link>
        </div>
      ) : (
        <form onSubmit={handleGenerate} className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Person Photo */}
          <div className="lg:col-span-5 space-y-3">
            <p className="text-xs font-semibold uppercase tracking-wider text-stone-500">
              1. Your Photograph
            </p>
            <label className="block rounded-3xl border-2 border-dashed border-stone-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 p-5 cursor-pointer hover:border-amber-500 transition text-center">
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                onChange={handlePersonPhoto}
                className="hidden"
              />
              {personPreview ? (
                <img
                  src={personPreview}
                  alt="Person upload"
                  className="w-full aspect-[3/4] object-cover rounded-2xl"
                />
              ) : (
                <div className="aspect-[3/4] flex flex-col items-center justify-center gap-3 text-stone-500">
                  <ImagePlus className="w-8 h-8" />
                  <p className="text-sm font-medium text-stone-900 dark:text-white">
                    Upload clear front-facing photo
                  </p>
                  <p className="text-xs text-stone-400">JPEG, PNG, or WEBP</p>
                </div>
              )}
            </label>
          </div>

          {/* Garment Selector & Preview */}
          <div className="lg:col-span-7 space-y-5 rounded-3xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-6">
            <div className="space-y-2">
              <label className="block text-xs font-semibold uppercase tracking-wider text-stone-500">
                2. Select Garment from Your Wardrobe
              </label>
              <select
                value={selectedItemId}
                onChange={(e) => handleGarmentChange(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              >
                {wardrobeItems.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.clothing_type} ({item.main_color} • {item.category})
                  </option>
                ))}
              </select>
            </div>

            {selectedGarment?.image_url && (
              <div className="flex items-center gap-3 p-3 rounded-2xl bg-stone-50 dark:bg-zinc-950 border border-stone-200 dark:border-zinc-800">
                <img
                  src={resolveMediaUrl(selectedGarment.image_url)}
                  alt={selectedGarment.clothing_type}
                  className="w-16 h-16 rounded-xl object-cover shrink-0"
                />
                <div className="text-xs space-y-0.5">
                  <p className="font-semibold text-stone-900 dark:text-white">
                    {selectedGarment.clothing_type}
                  </p>
                  <p className="text-stone-500 dark:text-zinc-400">
                    {selectedGarment.main_color} • {selectedGarment.style}
                  </p>
                </div>
              </div>
            )}

            <div>
              <label className="block text-xs font-medium mb-1">
                Garment Description (guides IDM-VTON)
              </label>
              <input
                type="text"
                value={garmentDescription}
                onChange={(e) => setGarmentDescription(e.target.value)}
                placeholder="e.g., Maroon tailored blazer"
                className="w-full px-3.5 py-2 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-sm"
              />
            </div>

            <label className="inline-flex items-center gap-2 text-xs text-stone-600 dark:text-zinc-300 cursor-pointer">
              <input
                type="checkbox"
                checked={autoCrop}
                onChange={(e) => setAutoCrop(e.target.checked)}
                className="rounded border-stone-300 text-amber-500 focus:ring-amber-400"
              />
              <span>Auto-crop person photo to 3:4 aspect ratio</span>
            </label>

            <div>
              <button
                type="submit"
                disabled={generating || !personFile || !selectedItemId}
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-stone-900 text-white dark:bg-amber-400 dark:text-zinc-950 text-sm font-medium disabled:opacity-50"
              >
                {generating ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Sparkles className="w-4 h-4" />
                )}
                {generating ? "Running IDM-VTON (takes ~20-40s)..." : "Generate Virtual Try-On"}
              </button>
            </div>

            {result && (
              <div className="pt-4 border-t border-stone-200 dark:border-zinc-800 space-y-3">
                <div className="flex items-center gap-2 text-xs font-semibold text-emerald-700 dark:text-emerald-300">
                  <CheckCircle2 className="w-4 h-4" />
                  Try-On Preview Ready ({result.wardrobe_item_name} via {result.model})
                </div>
                <img
                  src={resolveMediaUrl(result.preview_image_url)}
                  alt="Virtual try-on result"
                  className="w-full max-w-sm rounded-2xl border border-stone-200 dark:border-zinc-700"
                />
              </div>
            )}
          </div>
        </form>
      )}
    </div>
  );
}
