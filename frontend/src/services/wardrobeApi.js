import { apiRequest } from "./apiClient";

export function listWardrobeItems(filters = {}) {
  const params = new URLSearchParams();
  if (filters.category) params.set("category", filters.category);
  if (filters.color) params.set("color", filters.color);
  if (filters.season) params.set("season", filters.season);
  if (filters.occasion) params.set("occasion", filters.occasion);
  if (filters.search) params.set("search", filters.search);

  const query = params.toString();
  return apiRequest(`/api/v1/wardrobe${query ? `?${query}` : ""}`);
}

export function analyzeClothingImage(imageFile) {
  const formData = new FormData();
  formData.append("image", imageFile);

  return apiRequest("/api/v1/wardrobe/analyze", {
    method: "POST",
    body: formData,
  });
}

export function createWardrobeItem(imageFile, metadata) {
  const formData = new FormData();
  formData.append("image", imageFile);
  formData.append("metadata", JSON.stringify(metadata));

  return apiRequest("/api/v1/wardrobe", {
    method: "POST",
    body: formData,
  });
}

export function updateWardrobeItem(itemId, updates) {
  return apiRequest(`/api/v1/wardrobe/${itemId}`, {
    method: "PATCH",
    body: JSON.stringify(updates),
  });
}

export function deleteWardrobeItem(itemId) {
  return apiRequest(`/api/v1/wardrobe/${itemId}`, {
    method: "DELETE",
  });
}
