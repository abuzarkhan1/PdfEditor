interface SelectionBoxProps {
  bbox: [number, number, number, number];
  zoom: number;
}

export function SelectionBox({ bbox, zoom }: SelectionBoxProps) {
  const [x0, y0, x1, y1] = bbox;
  return (
    <div
      className="pointer-events-none absolute border border-blue-700 bg-blue-500/10"
      style={{
        left: x0 * zoom,
        top: y0 * zoom,
        width: Math.max((x1 - x0) * zoom, 2),
        height: Math.max((y1 - y0) * zoom, 2),
      }}
    />
  );
}

