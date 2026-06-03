import { Minus, Plus } from "lucide-react";
import { useEditorStore } from "../../store/editorStore";
import { clampZoom } from "../../utils/canvas";

export function ZoomControls() {
  const zoom = useEditorStore((state) => state.zoom);
  const setZoom = useEditorStore((state) => state.setZoom);

  return (
    <div className="flex items-center gap-1">
      <button className="icon-button h-8 w-8" onClick={() => setZoom(clampZoom(zoom - 0.1))} title="Zoom out">
        <Minus size={16} />
      </button>
      <span className="w-14 text-center text-sm font-medium">{Math.round(zoom * 100)}%</span>
      <button className="icon-button h-8 w-8" onClick={() => setZoom(clampZoom(zoom + 0.1))} title="Zoom in">
        <Plus size={16} />
      </button>
    </div>
  );
}

