import { apiRequest } from "./apiClient";

export function fetchMyProfile(token) {
  return apiRequest("/api/v1/users/me", { method: "GET", token });
}

export function updateMyProfile(payload, token) {
  return apiRequest("/api/v1/users/me", {
    method: "PUT",
    token,
    body: JSON.stringify(payload),
  });
}
