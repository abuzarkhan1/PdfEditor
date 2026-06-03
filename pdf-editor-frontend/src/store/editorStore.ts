import { create } from "zustand";
import type { SelectedText, SelectionMode, ToolMode } from "../types/editor";

interface EditorStore {
  selectedPage: number;
  zoom: number;
  toolMode: ToolMode;
  selectionMode: SelectionMode;
  selectedText: SelectedText | null;
  exportOpen: boolean;
  setSelectedPage: (page: number) => void;
  setZoom: (zoom: number) => void;
  setToolMode: (toolMode: ToolMode) => void;
  setSelectionMode: (selectionMode: SelectionMode) => void;
  setSelectedText: (text: SelectedText | null) => void;
  setExportOpen: (open: boolean) => void;
}

export const useEditorStore = create<EditorStore>((set) => ({
  selectedPage: 1,
  zoom: 1,
  toolMode: "edit",
  selectionMode: "span",
  selectedText: null,
  exportOpen: false,
  setSelectedPage: (selectedPage) => set({ selectedPage, selectedText: null }),
  setZoom: (zoom) => set({ zoom }),
  setToolMode: (toolMode) => set({ toolMode, selectedText: null }),
  setSelectionMode: (selectionMode) => set({ selectionMode, selectedText: null }),
  setSelectedText: (selectedText) => set({ selectedText }),
  setExportOpen: (exportOpen) => set({ exportOpen }),
}));
