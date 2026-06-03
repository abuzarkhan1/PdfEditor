export function pageToScreen(value: number, zoom: number) {
  return value * zoom;
}

export function screenToPage(value: number, zoom: number) {
  return value / (zoom || 1);
}

