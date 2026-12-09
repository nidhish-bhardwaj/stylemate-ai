import { apiRequest } from "./apiClient";

export function fetchSustainabilityAnalytics() {
  return apiRequest("/api/v1/analytics/sustainability");
}

export function fetchSmartShopping(payload = {}) {
  return apiRequest("/api/v1/shopping/recommendations", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function logWardrobeItemWear(itemId) {
  return apiRequest(`/api/v1/wardrobe/${itemId}/wear`, {
    method: "POST",
  });
}

export function logOutfitWear(outfitId) {
  return apiRequest(`/api/v1/outfits/${outfitId}/wear`, {
    method: "POST",
  });
}
