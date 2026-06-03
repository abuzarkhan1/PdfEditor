export function readableQualityColor(status: string) {
  if (status.toLowerCase().includes("excellent")) {
    return "text-emerald-700";
  }
  return "text-amber-700";
}

