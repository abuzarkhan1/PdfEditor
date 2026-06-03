import { assetUrl } from "../api/client";

export function usePdfRenderer(path?: string) {
  return path ? assetUrl(path) : "";
}

