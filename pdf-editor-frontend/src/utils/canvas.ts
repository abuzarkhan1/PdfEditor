export function clampZoom(value: number) {
  return Math.min(2.2, Math.max(0.55, value));
}

