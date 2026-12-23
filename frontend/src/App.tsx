// REQ-1204 + REQ-2003 + REQ-3001: Routing + Toast-Container + Navigation (Seitenleiste)
// REQ-3062: System theme sync
// B-45: ErrorBoundary um alle Routes
// REQ-6005: I18nextProvider
import { useEffect, useState, lazy, Suspense } from "react";
import { Routes, Route, useLocation } from "react-router-dom";
import { I18nextProvider } from "react-i18next";
import i18n from "./i18n";
import ProtectedRoute from "./components/ProtectedRoute";
import TopNav from "./components/TopNav";
import { ToastContainer } from "./components/Toast";
import ErrorBoundary from "./components/ErrorBoundary";
import { setupSystemThemeSync } from "./lib/theme";
import TourPanel, { TourWelcome } from "./components/TourPanel";
import { useAuthStore } from "./store/authStore";
import { useTourStore } from "./store/tourStore";
import { pageTitleKey } from "./lib/pageTitle";

// Code-Splitting: jede Seite wird erst beim ersten Aufruf geladen (kleineres Start-Bundle);
// HelpPage bringt zusaetzlich react-markdown und das Handbuch mit
const HomePage = lazy(() => import("./pages/HomePage"));
const ProjectsPage = lazy(() => import("./pages/ProjectsPage"));
const ProjectDetailPage = lazy(() => import("./pages/ProjectDetailPage"));
const DataClassesPage = lazy(() => import("./pages/DataClassesPage"));
const GenerationsPage = lazy(() => import("./pages/GenerationsPage"));
const AnalysisListPage = lazy(() => import("./pages/AnalysisListPage"));
const AnalysisDetailPage = lazy(() => import("./pages/AnalysisDetailPage"));
const AnalysisRunPage = lazy(() => import("./pages/AnalysisRunPage"));
const ReviewsPage = lazy(() => import("./pages/ReviewsPage"));
const ReviewDetailPage = lazy(() => import("./pages/ReviewDetailPage"));
const ReviewRunPage = lazy(() => import("./pages/ReviewRunPage"));
const SplitDetailPage = lazy(() => import("./pages/SplitDetailPage"));
const SettingsPage = lazy(() => import("./pages/SettingsPage"));
const LoginPage = lazy(() => import("./pages/LoginPage"));
const ChangePasswordPage = lazy(() => import("./pages/ChangePasswordPage"));
const HelpPage = lazy(() => import("./pages/HelpPage"));

export default function App() {
  const [, setThemeUpdate] = useState(0);
  const location = useLocation();
  const isPublicPage = location.pathname === "/login";
  // Einsteiger-Tour: Fortschritt laden, sobald ein Nutzer angemeldet ist (vor dem Pflicht-Passwortwechsel gesperrt)
  const userId = useAuthStore((s) => s.user?.user_id);
  const passwordChangeRequired = useAuthStore((s) => s.passwordChangeRequired);
  useEffect(() => {
    if (userId && !passwordChangeRequired) useTourStore.getState().load();
  }, [userId, passwordChangeRequired]);

  // Seitentitel je Route, auch nach Sprachwechsel
  const [lang, setLang] = useState(i18n.language);
  useEffect(() => {
    const onLang = (lng: string) => setLang(lng);
    i18n.on("languageChanged", onLang);
    return () => i18n.off("languageChanged", onLang);
  }, []);
  useEffect(() => {
    document.title = `${i18n.t(pageTitleKey(location.pathname))} – ${i18n.t("pageTitle.app")}`;
  }, [location.pathname, lang]);

  useEffect(() => {
    // REQ-3062: Listen for OS theme changes
    const cleanup = setupSystemThemeSync(() => {
      setThemeUpdate(prev => prev + 1);
    });
    return cleanup;
  }, []);

  return (
    // REQ-6005: I18nextProvider um alles wrappen
    <I18nextProvider i18n={i18n}>
      {/* Redesign: linke Seitenleiste + Inhaltsbereich */}
      <div className="min-h-screen bg-theme-bg text-theme-text flex">
        {!isPublicPage && <TopNav />}
        <ErrorBoundary>
          <div className="flex-1 min-w-0">
            <Suspense fallback={
              <div role="status" className="flex items-center justify-center h-[calc(100vh-80px)]">
                <span className="text-theme-text-secondary text-sm">{i18n.t('common.loading')}</span>
              </div>
            }>
            <Routes>
              {/* REQ-4001 / REQ-4028: Login ist oeffentlich, alles andere nur mit Anmeldung */}
              <Route path="/login" element={<LoginPage />} />
              <Route element={<ProtectedRoute />}>
                {/* REQ-4028 AK-1: Pflicht-Passwortwechsel (Ziel der Route-Sperre) */}
                <Route path="/account/password" element={<ChangePasswordPage />} />
                <Route path="/" element={<HomePage />} />
                <Route path="/projects" element={<ProjectsPage />} />
                <Route path="/app" element={<HomePage />} />
                <Route path="/app/*" element={<HomePage />} />
                <Route path="/projects/:id" element={<ProjectDetailPage />} />
                <Route path="/dataclasses" element={<DataClassesPage />} />
                <Route path="/generations" element={<GenerationsPage />} />
                <Route path="/analysis" element={<AnalysisListPage />} />
                <Route path="/analysis/:id" element={<AnalysisDetailPage />} />
                <Route path="/analysis/:id/runs/:runId" element={<AnalysisRunPage />} />
                <Route path="/reviews" element={<ReviewsPage />} />
                <Route path="/reviews/:id" element={<ReviewDetailPage />} />
                <Route path="/reviews/:id/runs/:runId" element={<ReviewRunPage />} />
                <Route path="/reviews/splits/:id" element={<SplitDetailPage />} />
                <Route path="/settings" element={<SettingsPage />} />
                <Route path="/help" element={<HelpPage />} />
              </Route>
            </Routes>
            </Suspense>
          </div>
        </ErrorBoundary>
        {!isPublicPage && userId && <TourWelcome />}
        {!isPublicPage && userId && <TourPanel />}
        <ToastContainer />
      </div>
    </I18nextProvider>
  );
}