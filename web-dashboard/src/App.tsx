import { BrowserRouter, Route, Routes } from 'react-router-dom'
import Layout from './layouts/MainLayout'
import AIInvestigationPage from './pages/AIInvestigation'
import AppComparisonPage from './pages/AppComparison'
import AppDetailsPage from './pages/AppDetails'
import AppIntelligencePage from './pages/AppIntelligence'
import AppSearchPage from './pages/AppSearch'
import DeviceScansPage from './pages/DeviceScans'
import HistoricalFindingsPage from './pages/HistoricalFindings'
import LoginPage from './pages/Login'
import NetworkActivityPage from './pages/NetworkActivity'
import OverviewPage from './pages/Overview'
import PrivacyPoliciesPage from './pages/PrivacyPolicies'
import ReportsPage from './pages/Reports'
import RiskAnalyticsPage from './pages/RiskAnalytics'
import SettingsPage from './pages/Settings'
import TrackerExplorerPage from './pages/TrackerExplorer'

function AppRouter() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/" element={<Layout />}>
          <Route index element={<OverviewPage />} />
          <Route path="overview" element={<OverviewPage />} />
          <Route path="scans" element={<DeviceScansPage />} />
          <Route path="apps" element={<AppIntelligencePage />} />
          <Route path="apps/:appId" element={<AppDetailsPage />} />
          <Route path="search" element={<AppSearchPage />} />
          <Route path="policies" element={<PrivacyPoliciesPage />} />
          <Route path="ai" element={<AIInvestigationPage />} />
          <Route path="trackers" element={<TrackerExplorerPage />} />
          <Route path="network" element={<NetworkActivityPage />} />
          <Route path="risk" element={<RiskAnalyticsPage />} />
          <Route path="compare" element={<AppComparisonPage />} />
          <Route path="findings" element={<HistoricalFindingsPage />} />
          <Route path="reports" element={<ReportsPage />} />
          <Route path="settings" element={<SettingsPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}

export default AppRouter
