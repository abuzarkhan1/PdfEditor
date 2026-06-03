import { ShieldCheck } from "lucide-react";
import type { QualitySummary } from "../../types/editor";
import { readableQualityColor } from "../../utils/colors";

interface QualityStatusProps {
  quality?: QualitySummary;
}

export function QualityStatus({ quality }: QualityStatusProps) {
  const status = quality?.status ?? "Excellent";
  return (
    <div className="flex items-center gap-2 text-sm">
      <ShieldCheck size={17} className={readableQualityColor(status)} />
      <span className="text-slate-500">Export Quality:</span>
      <span className={`font-semibold ${readableQualityColor(status)}`}>{status}</span>
    </div>
  );
}

