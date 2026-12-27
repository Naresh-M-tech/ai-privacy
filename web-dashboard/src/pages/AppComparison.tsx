import { useEffect, useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card'
import { compareApps, listApps } from '../services/api'
import { AppItem } from '../types'

interface ComparisonResult {
  apps: AppItem[]
  summary: string
  common_data_collected: string[]
  ai_training_apps: string[]
  note: string
}

export default function AppComparisonPage() {
  const [apps, setApps] = useState<AppItem[]>([])
  const [selected, setSelected] = useState<string[]>([])
  const [result, setResult] = useState<ComparisonResult | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    listApps().then((res) => setApps(res.data || []))
  }, [])

  const toggle = (id: string) => {
    setSelected((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]))
  }

  const runCompare = async () => {
    if (selected.length < 2) {
      setError('Select at least 2 applications to compare.')
      return
    }
    setError('')
    const res = await compareApps(selected)
    setResult(res.data)
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">App Comparison</h1>
        <p className="text-sm text-slate-400">
          Side-by-side privacy exposure, tracker footprint, and data collection comparison
        </p>
      </div>

      <Card className="border-slate-800 bg-slate-900/70">
        <CardHeader>
          <CardTitle className="text-base text-white">Select Applications ({selected.length} selected)</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-2 md:grid-cols-2 lg:grid-cols-3">
            {apps.map((app) => {
              const active = selected.includes(app.id)
              return (
                <button
                  key={app.id}
                  onClick={() => toggle(app.id)}
                  className={`rounded-lg border p-3 text-left text-xs transition ${
                    active
                      ? 'border-cyan-500 bg-cyan-500/15 text-white'
                      : 'border-slate-800 bg-slate-950/60 text-slate-300 hover:border-slate-600'
                  }`}
                >
                  <div className="font-semibold">{app.app_name || app.package_name}</div>
                  <div className="text-slate-400">Score: {(app.risk_score || 0).toFixed(1)}</div>
                </button>
              )
            })}
          </div>
          {error && <p className="text-xs text-rose-400">{error}</p>}
          <button
            onClick={runCompare}
            className="rounded-lg bg-cyan-500 px-5 py-2 text-sm font-semibold text-slate-950 hover:bg-cyan-400"
          >
            Compare Selected
          </button>
        </CardContent>
      </Card>

      {result && (
        <div className="space-y-4">
          <div className="rounded-xl border border-cyan-500/30 bg-cyan-500/10 p-4 text-sm text-cyan-100">
            {result.summary}
          </div>
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {result.apps.map((a) => (
              <Card key={a.id} className="border-slate-800 bg-slate-900/70">
                <CardHeader className="pb-2">
                  <CardTitle className="text-base text-white">{a.app_name || a.package_name}</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2 text-xs text-slate-300">
                  <div className="text-2xl font-bold text-white">{(a.risk_score || 0).toFixed(1)}/100</div>
                  <div>Trackers: {a.trackers_detected?.join(', ') || 'None detected'}</div>
                  <div>Collected: {a.data_collected?.join(', ') || 'Unknown'}</div>
                  <div>AI Training: {a.ai_training_disclosed ? 'Disclosed' : 'Not disclosed'}</div>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
