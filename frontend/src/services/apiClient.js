import { auth } from "./firebase";

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/+$/, "");

/**
 * Resolve relative backend media URLs (`/api/v1/wardrobe/media?...`) against VITE_API_BASE_URL
 * so images load both through Vite's local dev proxy and across separate production origins.
 */
export function resolveMediaUrl(url) {
  if (!url) return "";
  if (url.startsWith("http://") || url.startsWith("https://") || url.startsWith("blob:") || url.startsWith("data:")) {
    return url;
  }
  return `${API_BASE_URL}${url.startsWith("/") ? url : `/${url}`}`;
}

/**
 * Send an HTTP request to the StyleMate AI FastAPI backend.
 * Automatically attaches the signed-in user's Firebase ID token when available.
 */
export async function apiRequest(path, options = {}) {
  const url = `${API_BASE_URL}${path}`;
  let authHeader = {};

  if (options.token) {
    authHeader = { Authorization: `Bearer ${options.token}` };
  } else if (auth?.currentUser) {
    const idToken = await auth.currentUser.getIdToken();
    authHeader = { Authorization: `Bearer ${idToken}` };
  }

  const headers = {
    ...(options.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
    ...authHeader,
    ...(options.headers || {}),
  };

  const response = await fetch(url, {
    ...options,
    headers,
  });

  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json")
    ? await response.json()
    : await response.text();

  if (!response.ok) {
    const message =
      data?.error?.message || data?.detail || `Request failed with status ${response.status}`;
    throw new Error(message);
  }

  return data;
}

export function fetchBackendHealth() {
  return apiRequest("/api/v1/health");
}
