import { Link } from "react-router-dom";
import { ArrowLeft, Layers } from "lucide-react";

/**
 * Transparent status view for routes scheduled in Phases 2–10.
 * Distinguishes implemented Phase 1 architecture from upcoming modules without faking functionality.
 */
export default function PhaseModulePage({ title, phase, summary, deliverables }) {
  return (
    <div className="max-w-3xl space-y-6">
      <Link
        to="/"
        className="inline-flex items-center gap-1.5 text-sm text-stone-600 dark:text-zinc-400 hover:text-stone-900 dark:hover:text-white"
      >
        <ArrowLeft className="w-4 h-4" />
        Back to Home
      </Link>

      <div className="rounded-3xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-8 space-y-5">
        <div className="flex items-center justify-between flex-wrap gap-3">
          <div className="flex items-center gap-3">
            <span className="p-2.5 rounded-xl bg-amber-100 dark:bg-amber-400/15 text-amber-800 dark:text-amber-300">
              <Layers className="w-5 h-5" />
            </span>
            <h1 className="font-serif text-2xl sm:text-3xl font-bold text-stone-900 dark:text-white">
              {title}
            </h1>
          </div>
          <span className="px-3 py-1 rounded-full text-xs font-semibold bg-stone-100 dark:bg-zinc-800 text-stone-700 dark:text-zinc-300">
            Scheduled: {phase}
          </span>
        </div>

        <p className="text-stone-600 dark:text-zinc-300 leading-relaxed">{summary}</p>

        <div className="pt-2">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-stone-500 dark:text-zinc-400 mb-3">
            Planned Module Deliverables
          </h2>
          <ul className="space-y-2">
            {deliverables.map((item) => (
              <li
                key={item}
                className="flex items-center gap-2.5 text-sm text-stone-700 dark:text-zinc-300"
              >
                <span className="h-1.5 w-1.5 rounded-full bg-amber-500 shrink-0" />
                {item}
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
