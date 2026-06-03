import { useMutation } from "@tanstack/react-query";
import { exportApi } from "../api/exportApi";

export function useExport(documentId: string) {
  return useMutation({
    mutationFn: () => exportApi.exportDocument(documentId),
  });
}

