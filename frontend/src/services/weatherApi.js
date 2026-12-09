import { apiRequest } from "./apiClient";

export function fetchWeather(city) {
  const query = city?.trim() ? `?city=${encodeURIComponent(city.trim())}` : "";
  return apiRequest(`/api/v1/weather${query}`);
}
