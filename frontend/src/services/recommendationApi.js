import { apiRequest } from "./apiClient";

export function generateRecommendations(payload) {
  return apiRequest("/api/v1/recommendations", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listSavedOutfits() {
  return apiRequest("/api/v1/outfits");
}

export function getOutfitDetails(outfitId) {
  return apiRequest(`/api/v1/outfits/${outfitId}`);
}

export function verifyOutfit(outfitId, weather = null) {
  return apiRequest(`/api/v1/outfits/${outfitId}/verify`, {
    method: "POST",
    body: JSON.stringify(weather),
  });
}

export function toggleOutfitFavorite(outfitId, isFavorite) {
  return apiRequest(`/api/v1/outfits/${outfitId}/favorite`, {
    method: "PATCH",
    body: JSON.stringify({ is_favorite: isFavorite }),
  });
}
