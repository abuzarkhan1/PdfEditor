import { useMutation } from "@tanstack/react-query";
import { editorApi } from "../api/editorApi";

export function useHitTest() {
  return useMutation({
    mutationFn: editorApi.hitTest,
  });
}

