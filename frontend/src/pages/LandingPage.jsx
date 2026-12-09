import { Link } from "react-router-dom";
import {
  CheckCircle2,
  CloudSun,
  Layers,
  ShieldCheck,
  Sparkles,
  AlertCircle,
  RefreshCw,
} from "lucide-react";

const PILLARS = [
  {
    icon: Layers,
    title: "Digital Wardrobe + Gemini Vision",
    description:
      "Upload photos of your real clothes. Gemini extracts category, colors, patterns, and seasonal suitability into structured Firestore records.",
    phase: "Phases 3–4",
  },
  {
    icon: ShieldCheck,
    title: "Independent Outfit Verification",
    description:
      "Every AI recommendation passes deterministic checks for real wardrobe IDs, dress code rules, and weather suitability before you see it.",
    phase: "Phases 5–6",
  },
  {
    icon: CloudSun,
    title: "Weather & Occasion Intelligence",
    description:
      "Matches your wardrobe to real-time temperature, rain, and humidity across College, Office, Interviews, Weddings, and Parties.",
    phase: "Phase 7",
  },
];

export default function LandingPage({ backendStatus, backendError, onRetryHealth }) {
  const isConnected = backendStatus?.status === "ok";

  return (
    <div className="space-y-12">
      {/* Hero Section */}
      <section className="relative overflow-hidden rounded-3xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-8 sm:p-12 shadow-sm">
        <div className="max-w-3xl space-y-6">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full text-xs font-semibold tracking-wide uppercase bg-amber-100/80 text-amber-900 dark:bg-amber-400/15 dark:text-amber-300">
            <Sparkles className="w-3.5 h-3.5" />
            Phase 1 Foundation Active
          </div>

          <h1 className="font-serif text-4xl sm:text-5xl font-bold tracking-tight text-stone-900 dark:text-white leading-tight">
            Your Wardrobe. Your Style.{" "}
            <span className="italic text-amber-700 dark:text-amber-400">Your AI Stylist.</span>
          </h1>

          <p className="text-base sm:text-lg text-stone-600 dark:text-zinc-300 leading-relaxed">
            StyleMate AI builds complete, verified outfits strictly from the clothes you already own—tailored
            to your occasion, live weather, and sustainable fashion goals.
          </p>

          <div className="flex flex-wrap gap-3 pt-2">
            <Link
              to="/wardrobe"
              className="px-5 py-2.5 rounded-xl bg-stone-900 text-white dark:bg-amber-400 dark:text-zinc-950 font-medium text-sm hover:opacity-90 transition"
            >
              Explore Workspace
            </Link>
            <Link
              to="/recommendations"
              className="px-5 py-2.5 rounded-xl border border-stone-300 dark:border-zinc-700 text-stone-800 dark:text-zinc-200 font-medium text-sm hover:bg-stone-100 dark:hover:bg-zinc-800 transition"
            >
              View Stylist Roadmap
            </Link>
          </div>
        </div>
      </section>

      {/* Live Frontend <-> Backend Connectivity Card */}
      <section className="rounded-2xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-5">
          <div>
            <h2 className="text-lg font-semibold text-stone-900 dark:text-white">
              System & Backend Connectivity
            </h2>
            <p className="text-sm text-stone-500 dark:text-zinc-400">
              Live response from FastAPI endpoint <code>/api/v1/health</code>
            </p>
          </div>
          <button
            type="button"
            onClick={onRetryHealth}
            className="inline-flex items-center gap-2 self-start px-3.5 py-2 rounded-xl border border-stone-200 dark:border-zinc-700 text-xs font-medium hover:bg-stone-100 dark:hover:bg-zinc-800 transition"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh Status
          </button>
        </div>

        {backendError ? (
          <div className="flex items-start gap-3 p-4 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900 text-rose-800 dark:text-rose-300 text-sm">
            <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold">Backend Unreachable</p>
              <p className="mt-0.5">{backendError}</p>
            </div>
          </div>
        ) : isConnected ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <StatusTile label="API Status" value="Online (200 OK)" active />
            <StatusTile
              label="Environment"
              value={`${backendStatus.environment} (v${backendStatus.version})`}
              active
            />
            <StatusTile
              label="Gemini Vision & AI"
              value={backendStatus.services.gemini_configured ? "Configured" : "Pending Key (Phase 4)"}
              active={backendStatus.services.gemini_configured}
            />
            <StatusTile
              label="Firebase Auth & DB"
              value={
                backendStatus.services.firebase_configured
                  ? "Configured"
                  : "Pending Config (Phase 2)"
              }
              active={backendStatus.services.firebase_configured}
            />
          </div>
        ) : (
          <p className="text-sm text-stone-500 dark:text-zinc-400">Connecting to FastAPI backend...</p>
        )}
      </section>

      {/* Architecture Highlights */}
      <section className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {PILLARS.map(({ icon: Icon, title, description, phase }) => (
          <div
            key={title}
            className="rounded-2xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-6 space-y-3"
          >
            <div className="flex items-center justify-between">
              <span className="p-2.5 rounded-xl bg-stone-100 dark:bg-zinc-800 text-stone-800 dark:text-amber-400">
                <Icon className="w-5 h-5" />
              </span>
              <span className="text-xs font-medium px-2.5 py-1 rounded-full bg-stone-100 dark:bg-zinc-800 text-stone-600 dark:text-zinc-300">
                {phase}
              </span>
            </div>
            <h3 className="font-semibold text-stone-900 dark:text-white">{title}</h3>
            <p className="text-sm text-stone-600 dark:text-zinc-400 leading-relaxed">
              {description}
            </p>
          </div>
        ))}
      </section>
    </div>
  );
}

function StatusTile({ label, value, active }) {
  return (
    <div className="p-4 rounded-xl border border-stone-200 dark:border-zinc-800 bg-stone-50/70 dark:bg-zinc-950/60">
      <p className="text-xs text-stone-500 dark:text-zinc-400">{label}</p>
      <div className="flex items-center gap-1.5 mt-1.5">
        <CheckCircle2
          className={`w-4 h-4 ${
            active ? "text-emerald-600 dark:text-emerald-400" : "text-amber-500"
          }`}
        />
        <span className="text-sm font-semibold text-stone-900 dark:text-white">{value}</span>
      </div>
    </div>
  );
}
