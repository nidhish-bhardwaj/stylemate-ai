import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Heart,
  RefreshCw,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import { OCCASION_OPTIONS, formatEnumLabel } from "../constants/fashionOptions";
import { resolveMediaUrl } from "../services/apiClient";
import { logOutfitWear } from "../services/analyticsApi";
import {
  getOutfitDetails,
  toggleOutfitFavorite,
  verifyOutfit,
} from "../services/recommendationApi";

export default function OutfitDetailsPage() {
  const { outfitId } = useParams();
  const [outfit, setOutfit] = useState(null);
  const [loading, setLoading] = useState(true);
  const [verifying, setVerifying] = useState(false);
  const [loggingWear, setLoggingWear] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const data = await getOutfitDetails(outfitId);
        if (active) setOutfit(data);
      } catch (err) {
        if (active) setError(err.message || "Could not load outfit details.");
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [outfitId]);

  const handleToggleFavorite = async () => {
    if (!outfit) return;
    try {
      const updated = await toggleOutfitFavorite(outfit.id, !outfit.is_favorite);
      setOutfit(updated);
    } catch (err) {
      setError(err.message || "Failed to update favorite.");
    }
  };

  const handleReverify = async () => {
    if (!outfit) return;
    setVerifying(true);
    setError(null);
    try {
      const updated = await verifyOutfit(outfit.id, null);
      setOutfit(updated);
    } catch (err) {
      setError(err.message || "Verification failed.");
    } finally {
      setVerifying(false);
    }
  };

  const handleLogWear = async () => {
    if (!outfit) return;
    setLoggingWear(true);
    setError(null);
    try {
      const updated = await logOutfitWear(outfit.id);
      setOutfit(updated);
    } catch (err) {
      setError(err.message || "Failed to log outfit wear.");
    } finally {
      setLoggingWear(false);
    }
  };

  if (loading) {
    return (
      <div className="py-12 text-sm text-stone-500 dark:text-zinc-400">Loading outfit details...</div>
    );
  }

  if (error && !outfit) {
    return (
      <div className="space-y-4">
        <Link
          to="/recommendations"
          className="inline-flex items-center gap-1.5 text-sm text-stone-600 dark:text-zinc-400"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to Stylist
        </Link>
        <div className="flex items-center gap-2 p-4 rounded-xl bg-rose-50 dark:bg-rose-950/30 text-rose-700 dark:text-rose-300 text-sm">
          <AlertCircle className="w-4 h-4" />
          <span>{error}</span>
        </div>
      </div>
    );
  }

  if (!outfit) return null;

  const slotEntries = [
    { label: "Topwear", id: outfit.topwear_id },
    { label: "Bottomwear", id: outfit.bottomwear_id },
    { label: "One Piece", id: outfit.one_piece_id },
    { label: "Outerwear", id: outfit.outerwear_id },
    { label: "Footwear", id: outfit.footwear_id },
    ...(outfit.accessory_ids || []).map((id) => ({ label: "Accessory", id })),
  ].filter((slot) => slot.id && outfit.items?.[slot.id]);

  const report = outfit.verification_report;

  return (
    <div className="max-w-5xl space-y-6">
      <Link
        to="/recommendations"
        className="inline-flex items-center gap-1.5 text-sm text-stone-600 dark:text-zinc-400 hover:text-stone-900 dark:hover:text-white"
      >
        <ArrowLeft className="w-4 h-4" />
        Back to Outfit Stylist
      </Link>

      {error && (
        <div className="flex items-center gap-2 p-4 rounded-xl bg-rose-50 dark:bg-rose-950/30 text-rose-700 dark:text-rose-300 text-sm">
          <AlertCircle className="w-4 h-4" />
          <span>{error}</span>
        </div>
      )}

      <div className="rounded-3xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-6 sm:p-8 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="px-3 py-1 rounded-full text-xs font-semibold bg-amber-100/80 text-amber-900 dark:bg-amber-400/15 dark:text-amber-300">
                {formatEnumLabel(outfit.occasion, OCCASION_OPTIONS)}
              </span>
              <span className="text-xs font-medium text-stone-500 dark:text-zinc-400">
                {outfit.style}
              </span>
            </div>
            <h1 className="font-serif text-3xl font-bold text-stone-900 dark:text-white mt-2">
              {outfit.style_description}
            </h1>
            <p className="text-sm text-stone-500 dark:text-zinc-400 mt-1">
              Color Harmony: {outfit.color_combination}
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={loggingWear}
              onClick={handleLogWear}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-stone-900 text-white dark:bg-amber-400 dark:text-zinc-950 text-sm font-medium hover:opacity-90 disabled:opacity-50 transition"
            >
              <CheckCircle2 className="w-4 h-4" />
              {loggingWear ? "Logging..." : `Worn Today (${outfit.wear_count || 0})`}
            </button>
            <button
              type="button"
              disabled={verifying}
              onClick={handleReverify}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-stone-200 dark:border-zinc-700 text-sm font-medium hover:bg-stone-100 dark:hover:bg-zinc-800 disabled:opacity-50 transition"
            >
              <RefreshCw className={`w-4 h-4 ${verifying ? "animate-spin" : ""}`} />
              {verifying ? "Verifying..." : "Re-verify"}
            </button>
            <button
              type="button"
              onClick={handleToggleFavorite}
              className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl border text-sm font-medium transition ${
                outfit.is_favorite
                  ? "bg-rose-50 border-rose-200 text-rose-600 dark:bg-rose-950/40 dark:border-rose-900"
                  : "border-stone-200 dark:border-zinc-700 text-stone-700 dark:text-zinc-300"
              }`}
            >
              <Heart className={`w-4 h-4 ${outfit.is_favorite ? "fill-current" : ""}`} />
              {outfit.is_favorite ? "Favorited" : "Save Favorite"}
            </button>
          </div>
        </div>

        {/* Garment Breakdown */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {slotEntries.map(({ label, id }) => {
            const item = outfit.items[id];
            return (
              <div
                key={`${label}-${id}`}
                className="rounded-2xl border border-stone-200 dark:border-zinc-800 bg-stone-50 dark:bg-zinc-950 overflow-hidden"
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
                <div className="p-3.5 space-y-1">
                  <p className="text-[11px] font-semibold uppercase tracking-wide text-amber-700 dark:text-amber-400">
                    {label}
                  </p>
                  <p className="font-semibold text-sm text-stone-900 dark:text-white">
                    {item.clothing_type}
                  </p>
                  <p className="text-xs text-stone-500 dark:text-zinc-400">
                    {item.main_color} • {item.style}
                  </p>
                </div>
              </div>
            );
          })}
        </div>

        {/* Styling Rationale & Independent Verification Audit */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
          <div className="p-5 rounded-2xl bg-stone-50 dark:bg-zinc-950 border border-stone-200 dark:border-zinc-800 space-y-2">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-stone-500 dark:text-zinc-400">
              Why This Outfit Works
            </h2>
            <p className="text-sm text-stone-700 dark:text-zinc-300 leading-relaxed">
              {outfit.explanation}
            </p>
          </div>

          <div className="p-5 rounded-2xl bg-stone-50 dark:bg-zinc-950 border border-stone-200 dark:border-zinc-800 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-stone-500 dark:text-zinc-400">
                <ShieldCheck className="w-4 h-4 text-emerald-500" />
                Independent Verification Audit
              </div>
              <span className="text-xs font-semibold capitalize px-2.5 py-0.5 rounded-full bg-white dark:bg-zinc-900 border border-stone-200 dark:border-zinc-700">
                {outfit.verification_status}
              </span>
            </div>

            {report?.checks?.length ? (
              <ul className="space-y-2">
                {report.checks.map((check) => (
                  <li key={check.check_name} className="flex items-start gap-2 text-xs">
                    {check.passed ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                    ) : check.severity === "error" ? (
                      <XCircle className="w-4 h-4 text-rose-500 shrink-0 mt-0.5" />
                    ) : (
                      <AlertTriangle className="w-4 h-4 text-amber-500 shrink-0 mt-0.5" />
                    )}
                    <div>
                      <span className="font-semibold text-stone-800 dark:text-zinc-200 capitalize">
                        {check.check_name.replace(/_/g, " ")}:
                      </span>{" "}
                      <span className="text-stone-600 dark:text-zinc-400">{check.message}</span>
                    </div>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-stone-500 dark:text-zinc-400">
                Click Re-verify to run the deterministic verification audit on this outfit.
              </p>
            )}

            {report?.corrections_applied?.length > 0 && (
              <div className="pt-2 border-t border-stone-200 dark:border-zinc-800 space-y-1">
                <p className="text-[11px] font-semibold uppercase text-amber-700 dark:text-amber-400">
                  Deterministic Auto-Corrections Applied
                </p>
                {report.corrections_applied.map((note) => (
                  <p key={note} className="text-xs text-stone-600 dark:text-zinc-400">
                    • {note}
                  </p>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
