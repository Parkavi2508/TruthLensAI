import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import AppShell from "./components/layout/AppShell";
import { ToastProvider } from "./context/ToastContext";
import { VerificationProvider } from "./context/VerificationContext";

// Lazy-loaded application pages
const LandingPage = lazy(() => import("./pages/LandingPage"));
const DashboardPage = lazy(() => import("./pages/DashboardPage"));
const VerifyClaimPage = lazy(() => import("./pages/VerifyClaimPage"));
const EvidenceExplorerPage = lazy(() => import("./pages/EvidenceExplorerPage"));
const HistoryPage = lazy(() => import("./pages/HistoryPage"));
const ReportLibraryPage = lazy(() => import("./pages/ReportLibraryPage"));
const AboutPage = lazy(() => import("./pages/AboutPage"));

function PageLoadingFallback() {
  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        minHeight: "45vh",
        gap: "14px",
        color: "var(--brand-primary, #82193A)",
        fontFamily: "var(--font-sans, inherit)",
      }}
      role="status"
      aria-label="Loading page content"
    >
      <div
        style={{
          width: "36px",
          height: "36px",
          border: "3px solid var(--border-color, #ebd6c9)",
          borderTopColor: "var(--brand-primary, #82193A)",
          borderRadius: "50%",
          animation: "spin 0.75s linear infinite",
        }}
        aria-hidden="true"
      />
      <span
        style={{
          fontSize: "0.88rem",
          fontWeight: 600,
          color: "var(--text-secondary, #6e545d)",
        }}
      >
        Loading TruthLens AI...
      </span>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <VerificationProvider>
          <Suspense fallback={<PageLoadingFallback />}>
            <Routes>
              <Route path="/" element={<LandingPage />} />
              <Route
                path="/dashboard"
                element={
                  <AppShell>
                    <DashboardPage />
                  </AppShell>
                }
              />
              <Route
                path="/verify"
                element={
                  <AppShell>
                    <VerifyClaimPage />
                  </AppShell>
                }
              />
              <Route
                path="/evidence"
                element={
                  <AppShell>
                    <EvidenceExplorerPage />
                  </AppShell>
                }
              />
              <Route
                path="/history"
                element={
                  <AppShell>
                    <HistoryPage />
                  </AppShell>
                }
              />
              <Route
                path="/reports"
                element={
                  <AppShell>
                    <ReportLibraryPage />
                  </AppShell>
                }
              />
              <Route
                path="/about"
                element={
                  <AppShell>
                    <AboutPage />
                  </AppShell>
                }
              />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </Suspense>
        </VerificationProvider>
      </ToastProvider>
    </BrowserRouter>
  );
}
