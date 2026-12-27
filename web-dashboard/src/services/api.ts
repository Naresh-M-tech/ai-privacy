import axios from 'axios'

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '')

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Health
export const getHealth = () => api.get('/health')
export const getHealthReady = () => api.get('/health/ready')

// Auth
export const login = (email: string, password: string) =>
  api.post('/api/v1/auth/login', { email, password })
export const register = (email: string, password: string, full_name?: string) =>
  api.post('/api/v1/auth/register', { email, password, full_name })
export const getMe = () => api.get('/api/v1/auth/me')

// Devices
export const registerDevice = (data: Record<string, unknown>) =>
  api.post('/api/v1/devices/register', data)
export const listDevices = () => api.get('/api/v1/devices')
export const deleteDevice = (deviceId: string) =>
  api.delete(`/api/v1/devices/${deviceId}`)

// Scans
export const createScan = (data: Record<string, unknown>) =>
  api.post('/api/v1/scans', data)
export const listScans = () => api.get('/api/v1/scans')
export const getScanReport = (scanId: string) =>
  api.get(`/api/v1/scans/${scanId}/report`)

// Apps
export const listApps = (params?: { category?: string; installed_only?: boolean }) =>
  api.get('/api/v1/apps', { params })
export const createApp = (data: Record<string, unknown>) =>
  api.post('/api/v1/apps', data)
export const getApp = (id: string) => api.get(`/api/v1/apps/${id}`)
export const getAppDetails = (id: string) => api.get(`/api/v1/apps/${id}/details`)
export const searchApps = (q: string, limit = 30) =>
  api.get('/api/v1/apps/search', { params: { q, limit } })

// Permissions
export const getAppPermissions = (appId: string) =>
  api.get(`/api/v1/permissions/apps/${appId}`)
export const analyzePermissions = (data: {
  package_name: string
  permissions: string[]
  granted_permissions?: string[]
}) => api.post('/api/v1/permissions/analyze', data)

// Intelligence
export const listIntelligenceApps = () => api.get('/api/v1/intelligence/apps')
export const listFindings = (params?: { app_id?: string; evidence_type?: string }) =>
  api.get('/api/v1/intelligence/findings', { params })
export const listTrackers = () => api.get('/api/v1/intelligence/trackers')
export const listPolicies = (app_id?: string) =>
  api.get('/api/v1/intelligence/policies', { params: app_id ? { app_id } : {} })
export const analyzeAppIntelligence = (data: {
  app_id: string
  policy_url?: string
  policy_text?: string
}) => api.post('/api/v1/intelligence/analyze', data)

// AI
export const runPolicyAnalysis = (data: {
  policy_url?: string
  policy_text?: string
  app_id?: string
}) => api.post('/api/v1/ai/policy-analysis', data)
export const extractDataCategories = (policy_text: string) =>
  api.post('/api/v1/ai/data-category-extraction', { policy_text })
export const askPrivacyQuestion = (data: {
  question: string
  policy_text?: string
  app_id?: string
}) => api.post('/api/v1/ai/question', data)
export const compareApps = (app_ids: string[]) =>
  api.post('/api/v1/ai/compare-apps', { app_ids })

// Risk
export const assessRisk = (appId: string) =>
  api.post('/api/v1/risk/assess', { app_id: appId })
export const getRisk = (appId: string) => api.get(`/api/v1/risk/${appId}`)
export const getRiskHistory = (appId?: string) =>
  api.get('/api/v1/risk/history', { params: appId ? { app_id: appId } : {} })

// Monitoring
export const listMonitoringSessions = () => api.get('/api/v1/monitoring/sessions')
export const createMonitoringSession = (deviceId: string) =>
  api.post('/api/v1/monitoring/sessions', { device_id: deviceId })
export const stopMonitoringSession = (sessionId: string) =>
  api.post('/api/v1/monitoring/sessions/stop', { session_id: sessionId })
export const listMonitoringEvents = (sessionId?: string) =>
  api.get('/api/v1/monitoring/events', { params: sessionId ? { session_id: sessionId } : {} })

// Reports
export const generateReport = (data: {
  app_id?: string
  scan_id?: string
  report_type?: string
  title?: string
}) => api.post('/api/v1/reports/generate', data)
export const listReports = () => api.get('/api/v1/reports')
export const getReport = (reportId: string) => api.get(`/api/v1/reports/${reportId}`)
export const exportReportMarkdown = (reportId: string) =>
  api.get(`/api/v1/reports/${reportId}/export/markdown`, { responseType: 'text' })
