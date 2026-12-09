import { apiRequest } from "./apiClient";

export function getTryOnStatus() {
  return apiRequest("/api/v1/tryon/status");
}

export function generateTryOnPreview(
  personImageFile,
  wardrobeItemId,
  garmentDescription = "",
  autoCrop = false
) {
  const formData = new FormData();
  formData.append("person_image", personImageFile);
  formData.append("wardrobe_item_id", wardrobeItemId);
  if (garmentDescription?.trim()) {
    formData.append("garment_description", garmentDescription.trim());
  }
  formData.append("auto_crop", String(Boolean(autoCrop)));

  return apiRequest("/api/v1/tryon/preview", {
    method: "POST",
    body: formData,
  });
}
