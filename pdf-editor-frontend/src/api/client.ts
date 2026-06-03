import axios from "axios";

export const API_BASE_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000/api";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 120000,
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("exactpdf:access-token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export function assetUrl(path: string) {
  const token = localStorage.getItem("exactpdf:access-token");
  if (path.startsWith("http")) {
    return withToken(path, token);
  }

  try {
    const origin = new URL(API_BASE_URL).origin;
    if (path.startsWith("/api")) {
      return withToken(`${origin}${path}`, token);
    }
    return withToken(`${API_BASE_URL}${path}`, token);
  } catch {
    return path;
  }
}

function withToken(url: string, token: string | null) {
  if (!token) {
    return url;
  }
  const separator = url.includes("?") ? "&" : "?";
  return `${url}${separator}access_token=${encodeURIComponent(token)}`;
}

export function apiErrorMessage(error: unknown) {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as { message?: string } | undefined;
    return data?.message ?? error.message;
  }
  return "Something went wrong while processing this PDF.";
}
