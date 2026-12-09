import { Link } from "react-router-dom";
import { ArrowRight, Heart, ShieldCheck, ShieldAlert } from "lucide-react";
import { OCCASION_OPTIONS, formatEnumLabel } from "../../constants/fashionOptions";
import { resolveMediaUrl } from "../../services/apiClient";

const STATUS_BADGE = {
  verified: {
    label: "Verified",
    cls: "bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-300 dark:border-emerald-900",
    Icon: ShieldCheck,
  },
  corrected: {
    label: "Auto-Corrected",
    cls: "bg-amber-50 text-amber-800 border-amber-200 dark:bg-amber-950/40 dark:text-amber-300 dark:border-amber-900",
    Icon: ShieldCheck,
  },
  rejected: {
    label: "Flagged",
    cls: "bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-950/40 dark:text-rose-300 dark:border-rose-900",
    Icon: ShieldAlert,
  },
  pending: {
    label: "Pending Verification",
    cls: "bg-stone-100 text-stone-700 border-stone-200 dark:bg-zinc-800 dark:text-zinc-300 dark:border-zinc-700",
    Icon: ShieldCheck,
  },
};

export default function OutfitCard({ outfit, onToggleFavorite }) {
  const slotEntries = [
    { label: "Top", id: outfit.topwear_id },
    { label: "Bottom", id: outfit.bottomwear_id },
    { label: "One Piece", id: outfit.one_piece_id },
    { label: "Outerwear", id: outfit.outerwear_id },
    { label: "Footwear", id: outfit.footwear_id },
    ...(outfit.accessory_ids || []).map((id) => ({ label: "Accessory", id })),
  ].filter((slot) => slot.id && outfit.items?.[slot.id]);

  const badge = STATUS_BADGE[outfit.verification_status] || STATUS_BADGE.pending;
  const BadgeIcon = badge.Icon;

  return (
    <article className="rounded-3xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5 shadow-sm flex flex-col justify-between space-y-4">
      <div className="space-y-4">
        {/* Header */}
        <div className="flex items-start justify-between gap-2">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-100/80 text-amber-900 dark:bg-amber-400/15 dark:text-amber-300">
                {formatEnumLabel(outfit.occasion, OCCASION_OPTIONS)}
              </span>
              <span className="text-xs text-stone-500 dark:text-zinc-400">{outfit.style}</span>
            </div>
            <h3 className="font-serif text-lg font-bold text-stone-900 dark:text-white mt-1.5">
              {outfit.style_description}
            </h3>
          </div>

          <button
            type="button"
            onClick={() => onToggleFavorite?.(outfit)}
            aria-label={outfit.is_favorite ? "Remove from favorites" : "Save to favorites"}
            className={`p-2 rounded-full border transition ${
              outfit.is_favorite
                ? "bg-rose-50 border-rose-200 text-rose-600 dark:bg-rose-950/40 dark:border-rose-900"
                : "border-stone-200 dark:border-zinc-700 text-stone-400 hover:text-rose-500"
            }`}
          >
            <Heart className={`w-4 h-4 ${outfit.is_favorite ? "fill-current" : ""}`} />
          </button>
        </div>

        {/* Garment Slots Grid */}
        <div className="grid grid-cols-3 gap-2.5">
          {slotEntries.map(({ label, id }) => {
            const item = outfit.items[id];
            return (
              <div
                key={`${label}-${id}`}
                className="rounded-xl border border-stone-200 dark:border-zinc-800 bg-stone-50 dark:bg-zinc-950 overflow-hidden"
              >
                <div className="aspect-square bg-stone-100 dark:bg-zinc-800">
                  {item.image_url && (
                    <img
                      src={resolveMediaUrl(item.image_url)}
                      alt={item.clothing_type}
                      className="w-full h-full object-cover"
                    />
                  )}
                </div>
                <div className="p-2">
                  <p className="text-[10px] font-semibold uppercase text-stone-400">{label}</p>
                  <p className="text-xs font-medium text-stone-900 dark:text-white truncate">
                    {item.clothing_type}
                  </p>
                </div>
              </div>
            );
          })}
        </div>

        {/* Palette & Explanation */}
        <div className="space-y-1.5">
          <p className="text-xs font-medium text-stone-700 dark:text-zinc-300">
            Palette: <span className="text-stone-500 dark:text-zinc-400">{outfit.color_combination}</span>
          </p>
          <p className="text-sm text-stone-600 dark:text-zinc-300 leading-relaxed">
            {outfit.explanation}
          </p>
        </div>
      </div>

      {/* Footer */}
      <div className="pt-3 border-t border-stone-100 dark:border-zinc-800 flex items-center justify-between gap-2">
        <span
          className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium border ${badge.cls}`}
        >
          <BadgeIcon className="w-3.5 h-3.5" />
          {badge.label}
        </span>

        <Link
          to={`/outfits/${outfit.id}`}
          className="inline-flex items-center gap-1 text-xs font-semibold text-stone-900 dark:text-amber-400 hover:underline"
        >
          View Details
          <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      </div>
    </article>
  );
}
