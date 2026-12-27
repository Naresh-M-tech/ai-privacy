export interface User {
  id: string
  email: string
  full_name?: string
  is_active: boolean
  created_at: string
}

export interface Device {
  id: string
  device_id: string
  device_name?: string
  os_version?: string
  sdk_version?: number
  manufacturer?: string
  model?: string
  is_active: boolean
  registered_at: string
  last_seen_at?: string
}

export interface Scan {
  id: string
  device_id: string
  scan_type: string
  apps_found: number
  sensitive_permissions: number
  risk_score?: number
  scan_metadata?: Record<string, unknown>
  created_at: string
}

export interface AppItem {
  id: string
  package_name: string
  app_name?: string
  developer?: string
  category?: string
  version_name?: string
  is_installed: boolean
  privacy_policy_url?: string
  data_collected?: string[]
  data_shared?: string[]
  trackers_detected?: string[]
  ai_training_disclosed?: boolean
  risk_score?: number
  created_at?: string
}

export interface Permission {
  id: string
  permission_name: string
  permission_group?: string
  is_sensitive: boolean
  is_granted: boolean
  is_runtime: boolean
  description?: string
}

export interface Finding {
  id: string
  app_id?: string
  category: string
  explanation: string
  evidence_text?: string
  source_reference?: string
  confidence?: number
  evidence_type: string
  model_method?: string
  processing_timestamp: string
}

export interface RiskAssessment {
  id: string
  app_id: string
  score: number
  category: string
  evidence_coverage?: number
  confidence_level?: number
  finding_breakdown?: Record<string, number | Record<string, number>>
  explanation?: string
  created_at: string
}

export interface TrackerItem {
  id: string
  name: string
  domain?: string
  company?: string
  category?: string
  description?: string
  apps_count: number
}

export interface PolicyItem {
  id: string
  app_id: string
  source_url: string
  version?: string
  crawl_status: string
  is_ai_processing_disclosed: boolean
  fetched_at: string
  error_message?: string
  excerpt?: string
}

export interface NetworkEvent {
  id: string
  session_id?: string
  timestamp: string
  destination?: string
  domain?: string
  port?: number
  protocol?: string
  bytes_sent?: number
  bytes_received?: number
  app_attribution?: string
  attribution_confidence?: number
  is_tracker?: boolean
}

export interface ReportItem {
  id: string
  app_id?: string
  scan_id?: string
  title: string
  report_type: string
  content: Record<string, unknown>
  generated_at: string
}
