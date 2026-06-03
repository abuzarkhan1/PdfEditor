import { useMutation } from "@tanstack/react-query";
import type { ProcessingJob } from "../api/ocrApi";
import { ocrApi } from "../api/ocrApi";

export function useOcr(documentId: string) {
  return useMutation<ProcessingJob, Error, boolean>({
    mutationFn: (force = false) => ocrApi.run(documentId, force),
  });
}
