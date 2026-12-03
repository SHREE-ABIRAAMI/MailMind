import React, { useCallback, useEffect, useState } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { ApplicationDetailDrawer } from "./components/ApplicationDetailDrawer";
import { EmailDetailDrawer } from "./components/EmailDetailDrawer";
import { JobDetailDrawer } from "./components/JobDetailDrawer";
import { AppLayout } from "./layouts/AppLayout";
import { ApplicationsPage } from "./pages/ApplicationsPage";
import { CategoriesPage } from "./pages/CategoriesPage";
import { InboxPage } from "./pages/InboxPage";
import { JobDiscoveryPage } from "./pages/JobDiscoveryPage";
import { JobPreferencesPage } from "./pages/JobPreferencesPage";
import { MlInsightsPage } from "./pages/MlInsightsPage";
import { OverviewPage } from "./pages/OverviewPage";
import { ProfilePage } from "./pages/ProfilePage";
import { RecommendedJobsPage } from "./pages/RecommendedJobsPage";
import { RecruitmentIntelPage } from "./pages/RecruitmentIntelPage";
import { RecruitmentTimelinePage } from "./pages/RecruitmentTimelinePage";
import { SettingsPage } from "./pages/SettingsPage";
import { mailmindApi } from "./services/api";
import type { Category, DashboardOverview } from "./types/email";

export const App: React.FC = () => {
  const [overview, setOverview] = useState<DashboardOverview | null>(null);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [syncing, setSyncing] = useState(false);
  const [selectedEmailId, setSelectedEmailId] = useState<string | null>(null);
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null);
  const [selectedApplicationId, setSelectedApplicationId] = useState<string | null>(null);
  const [refreshToken, setRefreshToken] = useState(0);

  const loadCoreData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [ov, cats] = await Promise.all([
        mailmindApi.getOverview(),
        mailmindApi.getCategories(),
      ]);
      setOverview(ov);
      setCategories(cats);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to connect to backend API.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadCoreData();
  }, [loadCoreData, refreshToken]);

  const handleTriggerSync = async (fullSync = false) => {
    setSyncing(true);
    try {
      await mailmindApi.triggerSync(fullSync);
      setTimeout(() => {
        setRefreshToken((n) => n + 1);
        setSyncing(false);
      }, 2500);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Synchronization trigger failed.");
      setSyncing(false);
    }
  };

  return (
    <BrowserRouter>
      <AppLayout
        gmailStatus={overview?.connected_account ?? null}
        syncing={syncing}
        onTriggerSync={() => handleTriggerSync(false)}
      >
        <Routes>
          <Route
            path="/"
            element={
              <OverviewPage
                overview={overview}
                loading={loading}
                error={error}
                onSelectEmail={setSelectedEmailId}
              />
            }
          />
          <Route
            path="/inbox"
            element={
              <InboxPage
                categories={categories}
                refreshToken={refreshToken}
                onSelectEmail={setSelectedEmailId}
              />
            }
          />
          <Route
            path="/categories"
            element={
              <CategoriesPage
                categories={categories}
                distribution={overview?.category_distribution ?? []}
              />
            }
          />
          <Route
            path="/jobs"
            element={
              <JobDiscoveryPage
                onSelectJob={setSelectedJobId}
                refreshToken={refreshToken}
              />
            }
          />
          <Route
            path="/recommended"
            element={<RecommendedJobsPage onSelectJob={setSelectedJobId} />}
          />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="/preferences" element={<JobPreferencesPage />} />
          <Route path="/ml-insights" element={<MlInsightsPage />} />
          <Route
            path="/recruitment"
            element={<RecruitmentIntelPage onSelectEmail={setSelectedEmailId} />}
          />
          <Route
            path="/applications"
            element={
              <ApplicationsPage
                onSelectApplication={setSelectedApplicationId}
                onSelectEmail={setSelectedEmailId}
                refreshToken={refreshToken}
              />
            }
          />
          <Route
            path="/timeline"
            element={
              <RecruitmentTimelinePage
                onSelectApplication={setSelectedApplicationId}
                onSelectEmail={setSelectedEmailId}
              />
            }
          />
          <Route
            path="/settings"
            element={
              <SettingsPage
                gmailStatus={overview?.connected_account ?? null}
                syncing={syncing}
                onTriggerSync={handleTriggerSync}
                onRefreshStatus={() => setRefreshToken((n) => n + 1)}
              />
            }
          />
        </Routes>
      </AppLayout>

      <EmailDetailDrawer
        emailId={selectedEmailId}
        categories={categories}
        onClose={() => setSelectedEmailId(null)}
        onUpdated={() => setRefreshToken((n) => n + 1)}
      />
      <JobDetailDrawer
        jobId={selectedJobId}
        onClose={() => setSelectedJobId(null)}
        onUpdated={() => setRefreshToken((n) => n + 1)}
      />
      <ApplicationDetailDrawer
        applicationId={selectedApplicationId}
        onClose={() => setSelectedApplicationId(null)}
        onUpdated={() => setRefreshToken((n) => n + 1)}
        onSelectEmail={(eid) => setSelectedEmailId(eid)}
      />
    </BrowserRouter>
  );
};

export default App;

