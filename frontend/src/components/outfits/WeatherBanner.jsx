import { useEffect, useState } from "react";
import { CloudRain, CloudSun, Droplets, MapPin, RefreshCw, Wind } from "lucide-react";
import { fetchWeather } from "../../services/weatherApi";

export default function WeatherBanner({ defaultCity = "", onWeatherLoaded }) {
  const [cityInput, setCityInput] = useState(defaultCity);
  const [weather, setWeather] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const loadWeather = async (targetCity) => {
    const queryCity = (targetCity ?? cityInput).trim();
    if (!queryCity) return;
    setLoading(true);
    setError(null);
    try {
      const data = await fetchWeather(queryCity);
      setWeather(data);
      onWeatherLoaded?.(data);
    } catch (err) {
      setError(err.message || "Could not fetch weather.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (defaultCity?.trim()) {
      setCityInput(defaultCity);
      loadWeather(defaultCity);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [defaultCity]);

  const handleSubmit = (e) => {
    e.preventDefault();
    loadWeather(cityInput);
  };

  return (
    <div className="rounded-2xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5 space-y-3">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <span className="p-2 rounded-xl bg-amber-100/80 dark:bg-amber-400/15 text-amber-800 dark:text-amber-300">
            {weather?.rain_expected ? (
              <CloudRain className="w-5 h-5" />
            ) : (
              <CloudSun className="w-5 h-5" />
            )}
          </span>
          <div>
            <h2 className="text-sm font-semibold text-stone-900 dark:text-white">
              Live Weather Context
            </h2>
            <p className="text-xs text-stone-500 dark:text-zinc-400">
              Open-Meteo real-time forecast for outfit & verification rules
            </p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="flex items-center gap-2">
          <div className="relative">
            <MapPin className="w-3.5 h-3.5 text-stone-400 absolute left-3 top-2.5" />
            <input
              type="text"
              value={cityInput}
              onChange={(e) => setCityInput(e.target.value)}
              placeholder="Enter city..."
              className="pl-8 pr-3 py-1.5 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 text-xs focus:outline-none focus:ring-2 focus:ring-amber-400"
            />
          </div>
          <button
            type="submit"
            disabled={loading || !cityInput.trim()}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-stone-900 text-white dark:bg-amber-400 dark:text-zinc-950 text-xs font-medium disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
            {loading ? "Loading..." : "Check"}
          </button>
        </form>
      </div>

      {error && <p className="text-xs text-rose-600 dark:text-rose-400">{error}</p>}

      {weather ? (
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 pt-2 border-t border-stone-100 dark:border-zinc-800">
          <div className="flex flex-wrap items-center gap-4">
            <div>
              <p className="text-2xl font-bold text-stone-900 dark:text-white">
                {weather.temperature_c}°C
              </p>
              <p className="text-xs text-stone-500 dark:text-zinc-400">
                {weather.city}
                {weather.country ? `, ${weather.country}` : ""} • {weather.condition}
              </p>
            </div>
            <div className="flex items-center gap-3 text-xs text-stone-600 dark:text-zinc-300">
              <span className="inline-flex items-center gap-1">
                <Droplets className="w-3.5 h-3.5 text-sky-500" />
                {weather.humidity_pct}% humidity
              </span>
              <span className="inline-flex items-center gap-1">
                <Wind className="w-3.5 h-3.5 text-stone-400" />
                {weather.wind_kmh} km/h
              </span>
            </div>
          </div>
          <p className="text-xs text-amber-800 dark:text-amber-300 bg-amber-50 dark:bg-amber-950/30 px-3 py-2 rounded-xl border border-amber-200/70 dark:border-amber-900/60">
            {weather.advisory}
          </p>
        </div>
      ) : (
        !loading &&
        !error && (
          <p className="text-xs text-stone-500 dark:text-zinc-400">
            Enter a city above (or save a Default City in Profile & Settings) to automatically adapt
            recommendations to local weather.
          </p>
        )
      )}
    </div>
  );
}
