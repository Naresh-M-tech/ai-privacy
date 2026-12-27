import { useEffect, useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card'
import { getHealthReady } from '../services/api'

export default function SettingsPage() {
  const [status, setStatus] = useState<{ status: string; database?: string } | null>(null)

  useEffect(() => {
    getHealthReady()
      .then((res) => setStatus(res.data))
      .catch(() => setStatus({ status: 'offline' }))
  }, [])

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Settings &amp; Platform Status</h1>
        <p className="text-sm text-slate-400">Backend health, security posture, and honest limitations</p>
      </div>

      <Card className="border-slate-800 bg-slate-900/70">
        <CardHeader>
          <CardTitle className="text-base text-white">Backend Connectivity</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-sm text-slate-300">
          <div>Status: <span className="font-mono text-cyan-300">{status?.status || 'checking...'}</span></div>
          <div>Database: <span className="font-mono text-emerald-300">{status?.database || 'unknown'}</span></div>
          <div>API Base URL: <span className="font-mono text-slate-400">{import.meta.env.VITE_API_BASE_URL || '/api (Vite proxy)'}</span></div>
        </CardContent>
      </Card>

      <Card className="border-slate-800 bg-slate-900/70">
        <CardHeader>
          <CardTitle className="text-base text-white">Security &amp; Methodology Disclosures</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-xs text-slate-300 list-disc list-inside">
          <li>Permissions indicate technical capability — they do NOT prove data collection.</li>
          <li>Missing privacy policy disclosures lower evidence coverage; they are NOT treated as malicious intent.</li>
          <li>Encrypted HTTPS payloads are never intercepted, decrypted, or inspected.</li>
          <li>AI analysis uses TF-IDF extractive NLP + structured rule taxonomy when no external LLM API key is configured.</li>
          <li>Seeded “(Demo)” applications are clearly labeled development research datasets.</li>
        </CardContent>
      </Card>
    </div>
  )
}
