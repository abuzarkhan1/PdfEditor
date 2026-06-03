import { useQuery } from "@tanstack/react-query";
import { documentApi } from "../api/documentApi";
import { editorApi } from "../api/editorApi";
import { exportApi } from "../api/exportApi";

export function useDocument(documentId: string) {
  const documentQuery = useQuery({
    queryKey: ["document", documentId],
    queryFn: () => documentApi.get(documentId),
    refetchInterval: (query) => (query.state.data?.analysis_status === "ready" ? false : 1500),
  });

  const statusQuery = useQuery({
    queryKey: ["document-status", documentId],
    queryFn: () => documentApi.status(documentId),
    refetchInterval: (query) => {
      const status = query.state.data;
      if (!status || status.analysis_status !== "ready") {
        return 1500;
      }
      return status.ocr_status === "pending" || status.ocr_status === "running" ? 1500 : false;
    },
  });

  const pagesQuery = useQuery({
    queryKey: ["pages", documentId],
    queryFn: () => documentApi.pages(documentId),
    refetchInterval: () => {
      if (documentQuery.data?.analysis_status !== "ready") {
        return 1500;
      }
      return statusQuery.data?.ocr_status === "pending" || statusQuery.data?.ocr_status === "running" ? 1500 : false;
    },
  });

  const operationsQuery = useQuery({
    queryKey: ["operations", documentId],
    queryFn: () => editorApi.operations(documentId),
  });

  const qualityQuery = useQuery({
    queryKey: ["quality", documentId],
    queryFn: () => exportApi.previewQuality(documentId),
  });

  return { documentQuery, statusQuery, pagesQuery, operationsQuery, qualityQuery };
}
