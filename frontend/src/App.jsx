import { useCallback, useEffect, useState } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import AppShell from "./components/layout/AppShell";
import ProtectedRoute from "./components/layout/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";
import { ThemeProvider } from "./context/ThemeContext";
import AddClothingPage from "./pages/AddClothingPage";
import AdvisorPage from "./pages/AdvisorPage";
import AuthPage from "./pages/AuthPage";
import DashboardPage from "./pages/DashboardPage";
import LandingPage from "./pages/LandingPage";
import OutfitDetailsPage from "./pages/OutfitDetailsPage";
import PhaseModulePage from "./pages/PhaseModulePage";
import ProfileSettingsPage from "./pages/ProfileSettingsPage";
import RecommendationsPage from "./pages/RecommendationsPage";
import ShoppingPage from "./pages/ShoppingPage";
import TryOnPage from "./pages/TryOnPage";
import WardrobePage from "./pages/WardrobePage";
import { fetchBackendHealth } from "./services/apiClient";

export default function App() {
  const [backendStatus, setBackendStatus] = useState(null);
  const [backendError, setBackendError] = useState(null);

  const loadHealth = useCallback(async () => {
    setBackendError(null);
    try {
      const data = await fetchBackendHealth();
      setBackendStatus(data);
    } catch (err) {
      setBackendStatus(null);
      setBackendError(err.message || "Unable to connect to FastAPI backend.");
    }
  }, []);

  useEffect(() => {
    loadHealth();
  }, [loadHealth]);

  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route element={<AppShell backendStatus={backendStatus} />}>
              <Route
                path="/"
                element={
                  <LandingPage
                    backendStatus={backendStatus}
                    backendError={backendError}
                    onRetryHealth={loadHealth}
                  />
                }
              />
              <Route path="/auth" element={<AuthPage />} />
              <Route
                path="/settings"
                element={
                  <ProtectedRoute>
                    <ProfileSettingsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/dashboard"
                element={
                  <ProtectedRoute>
                    <DashboardPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/wardrobe"
                element={
                  <ProtectedRoute>
                    <WardrobePage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/wardrobe/add"
                element={
                  <ProtectedRoute>
                    <AddClothingPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/recommendations"
                element={
                  <ProtectedRoute>
                    <RecommendationsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/outfits/:outfitId"
                element={
                  <ProtectedRoute>
                    <OutfitDetailsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/advisor"
                element={
                  <ProtectedRoute>
                    <AdvisorPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/try-on"
                element={
                  <ProtectedRoute>
                    <TryOnPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/shopping"
                element={
                  <ProtectedRoute>
                    <ShoppingPage />
                  </ProtectedRoute>
                }
              />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  );
}
