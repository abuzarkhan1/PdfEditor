import { useCallback, useEffect, useState } from "react";
import { ConverterPage } from "./pages/ConverterPage";
import { AdminConverterPage } from "./pages/AdminConverterPage";
import { ConversionHistoryPage } from "./pages/ConversionHistoryPage";
import { EditorPage } from "./pages/EditorPage";
import { LandingPage } from "./pages/LandingPage";
import { LoginPage } from "./pages/LoginPage";
import { SignupPage } from "./pages/SignupPage";
import { UploadPage } from "./pages/UploadPage";

const LAST_DOCUMENT_KEY = "exactpdf:last-document-id";
export type AppRoute = string;

function currentRoute(): AppRoute {
  return window.location.pathname || "/";
}

export default function App() {
  const [route, setRoute] = useState<AppRoute>(currentRoute);
  const [documentId, setDocumentId] = useState<string | null>(() => localStorage.getItem(LAST_DOCUMENT_KEY));

  useEffect(() => {
    function handlePopState() {
      setRoute(currentRoute());
    }

    window.addEventListener("popstate", handlePopState);
    return () => window.removeEventListener("popstate", handlePopState);
  }, []);

  useEffect(() => {
    if (documentId) {
      localStorage.setItem(LAST_DOCUMENT_KEY, documentId);
    } else {
      localStorage.removeItem(LAST_DOCUMENT_KEY);
    }
  }, [documentId]);

  const navigate = useCallback((nextRoute: AppRoute) => {
    if (window.location.pathname !== nextRoute) {
      window.history.pushState(null, "", nextRoute);
    }
    setRoute(nextRoute);
  }, []);

  const openDocument = useCallback(
    (nextDocumentId: string) => {
      setDocumentId(nextDocumentId);
      navigate("/app");
    },
    [navigate],
  );

  const closeDocument = useCallback(() => {
    setDocumentId(null);
    navigate("/app");
  }, [navigate]);

  if (route === "/login") {
    return <LoginPage onNavigate={navigate} />;
  }

  if (route === "/signup") {
    return <SignupPage onNavigate={navigate} />;
  }

  if (route === "/admin/converter") {
    return <AdminConverterPage onNavigate={navigate} />;
  }

  if (route === "/app/history/conversions") {
    return <ConversionHistoryPage onNavigate={navigate} />;
  }

  if (route.startsWith("/convert/jobs/")) {
    return <ConverterPage onNavigate={navigate} focusJobId={route.replace("/convert/jobs/", "")} />;
  }

  if (route === "/convert" || route.startsWith("/convert/")) {
    const match = route.match(/^\/convert\/([a-z0-9_-]+)-to-([a-z0-9_-]+)$/i);
    return <ConverterPage onNavigate={navigate} initialSource={match?.[1]} initialTarget={match?.[2]} />;
  }

  if (route !== "/app") {
    return <LandingPage onNavigate={navigate} />;
  }

  if (!documentId) {
    return <UploadPage onDocumentReady={openDocument} onNavigate={navigate} />;
  }

  return <EditorPage documentId={documentId} onCloseDocument={closeDocument} />;
}
