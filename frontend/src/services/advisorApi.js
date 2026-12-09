import { apiRequest } from "./apiClient";

export function sendAdvisorMessage(message, history = [], city = null) {
  return apiRequest("/api/v1/advisor/chat", {
    method: "POST",
    body: JSON.stringify({
      message,
      history: history.map((m) => ({ role: m.role, content: m.content })),
      city: city?.trim() || null,
    }),
  });
}

export function fetchAdvisorHistory() {
  return apiRequest("/api/v1/advisor/history");
}

export function clearAdvisorHistory() {
  return apiRequest("/api/v1/advisor/history", {
    method: "DELETE",
  });
}
