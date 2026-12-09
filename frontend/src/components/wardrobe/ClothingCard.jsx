import { Pencil, Trash2 } from "lucide-react";
import { resolveMediaUrl } from "../../services/apiClient";
import {
  CLOTHING_CATEGORIES,
  OCCASION_OPTIONS,
  formatEnumLabel,
} from "../../constants/fashionOptions";

export default function ClothingCard({ item, onEdit, onDelete, deleting }) {
  return (
    <article className="group rounded-2xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 overflow-hidden shadow-sm hover:shadow-md transition flex flex-col">
      <div className="relative aspect-[4/5] bg-stone-100 dark:bg-zinc-800 overflow-hidden">
        {item.image_url ? (
          <img
            src={resolveMediaUrl(item.image_url)}
            alt={item.clothing_type}
            className="w-full h-full object-cover group-hover:scale-[1.02] transition duration-300"
            loading="lazy"
          />
        ) : (
          <div className="w-full h-full flex items-center justify-center text-xs text-stone-400">
            No preview
          </div>
        )}

        <span className="absolute top-3 left-3 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-white/90 dark:bg-zinc-900/90 text-stone-900 dark:text-stone-100 backdrop-blur">
          {formatEnumLabel(item.category, CLOTHING_CATEGORIES)}
        </span>

        <div className="absolute top-3 right-3 flex items-center gap-1.5 opacity-95">
          <button
            type="button"
            onClick={() => onEdit(item)}
            title="Edit item"
            className="p-2 rounded-full bg-white/90 dark:bg-zinc-900/90 text-stone-700 dark:text-zinc-200 hover:bg-stone-900 hover:text-white dark:hover:bg-amber-400 dark:hover:text-zinc-950 transition shadow-sm"
          >
            <Pencil className="w-3.5 h-3.5" />
          </button>
          <button
            type="button"
            disabled={deleting}
            onClick={() => onDelete(item)}
            title="Delete item"
            className="p-2 rounded-full bg-white/90 dark:bg-zinc-900/90 text-rose-600 hover:bg-rose-600 hover:text-white transition shadow-sm disabled:opacity-50"
          >
            <Trash2 className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      <div className="p-4 flex-1 flex flex-col justify-between space-y-3">
        <div>
          <div className="flex items-start justify-between gap-2">
            <h3 className="font-semibold text-stone-900 dark:text-white leading-snug">
              {item.clothing_type}
            </h3>
            <span className="text-xs font-medium px-2 py-0.5 rounded-md bg-stone-100 dark:bg-zinc-800 text-stone-600 dark:text-zinc-300 shrink-0">
              {item.main_color}
            </span>
          </div>
          <p className="text-xs text-stone-500 dark:text-zinc-400 mt-1">
            {item.style} • {item.pattern}
            {item.brand ? ` • ${item.brand}` : ""}
          </p>
        </div>

        <div className="flex flex-wrap gap-1.5">
          {(item.occasions || []).slice(0, 3).map((occ) => (
            <span
              key={occ}
              className="px-2 py-0.5 rounded-full text-[11px] bg-amber-50 text-amber-900 dark:bg-amber-400/10 dark:text-amber-300"
            >
              {formatEnumLabel(occ, OCCASION_OPTIONS)}
            </span>
          ))}
        </div>
      </div>
    </article>
  );
}
