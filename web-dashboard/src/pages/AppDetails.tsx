import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, FileText, RefreshCw } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card'
import { assessRisk, generateReport, getAppDetails } from '../services/api'
import { AppItem, Finding, Permission, PolicyItem, RiskAssessment } from '../types'

interface DetailsPayload {
  app: AppItem
  permissions: Permission[]
  findings: Finding[]
  policies: PolicyItem[]
  risk_history: RiskAssessment[]
}

export default function AppDetailsPage() {
  const { appId } = useParams<{ appId: string }>()
  const [data, setData] = useState<DetailsPayload | null>(null)
  const [loading, setLoading] = useState(true)
  const [statusMsg, setStatusMsg] = useState('')

  const load = async () => {
    if (!appId) return
    setLoading(true)
    try {
      const res = await getAppDetails(appId)
      setData(res.data)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [appId])

  const handleReassess = async () => {
    if (!appId) return
    setStatusMsg('Recalculating risk assessment...')
    await assessRisk(appId)
    await load()
    setStatusMsg('Risk assessment updated.')
  }

  const handleReport = async () => {
    if (!appId) return
    try {
      await generateReport({ app_id: appId, report_type: 'privacy' })
      setStatusMsg('Report generated! View it on the Reports page.')
    } catch {
      setStatusMsg('Sign in first to generate and save reports.')
    }
  }

  if (loading) return <div className="py-12 text-center text-sm text-slate-400">Loading app profile...</div>
  if (!data) return <div className="py-12 text-center text-sm text-rose-400">Application not found.</div>

  const { app, permissions, findings, risk_history } = data
  const latestRisk = risk_history[0]

  return (
    <div className="space-y-6">
      <Link to="/apps" className="inline-flex items-center gap-1.5 text-xs text-cyan-400 hover:underline">
        <ArrowLeft className="h-3.5 w-3.5" /> Back to App Intelligence
      </Link>

      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">{app.app_name || app.package_name}</h1>
          <p className="font-mono text-xs text-cyan-400">{app.package_name}</p>
          <p className="mt-1 text-sm text-slate-400">
            {app.developer || 'Unknown developer'} · {app.category || 'Uncategorized'} · v{app.version_name || '—'}
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={handleReassess}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs font-medium text-white hover:bg-slate-800"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Re-assess Risk
          </button>
          <button
            onClick={handleReport}
            className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 px-3 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-400"
          >
            <FileText className="h-3.5 w-3.5" /> Generate Report
          </button>
        </div>
      </div>

      {statusMsg && (
        <div className="rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-4 py-2 text-xs text-cyan-200">
          {statusMsg}
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-3">
        <Card className="border-slate-800 bg-slate-900/70">
          <CardHeader className="pb-2">
            <CardTitle className="text-xs uppercase tracking-wider text-slate-400">Exposure Score</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-4xl font-bold text-white">{(latestRisk?.score ?? app.risk_score ?? 0).toFixed(1)}</div>
            <div className="text-xs uppercase text-cyan-400">{latestRisk?.category || 'unknown'}</div>
          </CardContent>
        </Card>
        <Card className="border-slate-800 bg-slate-900/70">
          <CardHeader className="pb-2">
            <CardTitle className="text-xs uppercase tracking-wider text-slate-400">Evidence Coverage</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-4xl font-bold text-white">
              {Math.round((latestRisk?.evidence_coverage || 0) * 100)}%
            </div>
            <div className="text-xs text-slate-400">
              Confidence: {Math.round((latestRisk?.confidence_level || 0) * 100)}%
            </div>
          </CardContent>
        </Card>
        <Card className="border-slate-800 bg-slate-900/70">
          <CardHeader className="pb-2">
            <CardTitle className="text-xs uppercase tracking-wider text-slate-400">Trackers & AI</CardTitle>
          </CardHeader>
          <CardContent className="space-y-1 text-sm">
            <div className="text-white">{app.trackers_detected?.length || 0} known tracker(s)</div>
            <div className="text-xs text-amber-300">
              AI training: {app.ai_training_disclosed ? 'Disclosed' : 'Not disclosed / unknown'}
            </div>
          </CardContent>
        </Card>
      </div>

      {latestRisk?.explanation && (
        <Card className="border-slate-800 bg-slate-900/70">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm text-white">Risk Explanation</CardTitle>
          </CardHeader>
          <CardContent className="text-sm text-slate-300">{latestRisk.explanation}</CardContent>
        </Card>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="border-slate-800 bg-slate-900/70">
          <CardHeader>
            <CardTitle className="text-base text-white">Permissions ({permissions.length})</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {permissions.map((p) => (
              <div
                key={p.id}
                className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/60 px-3 py-2 text-xs"
              >
                <span className="truncate font-mono text-slate-200">{p.permission_name}</span>
                <div className="ml-2 flex shrink-0 gap-1.5">
                  {p.is_sensitive && (
                    <span className="rounded bg-amber-500/15 px-1.5 py-0.5 text-amber-300">sensitive</span>
                  )}
                  <span
                    className={`rounded px-1.5 py-0.5 ${
                      p.is_granted ? 'bg-rose-500/15 text-rose-300' : 'bg-slate-800 text-slate-400'
                    }`}
                  >
                    {p.is_granted ? 'granted' : 'requested'}
                  </span>
                </div>
              </div>
            ))}
            {permissions.length === 0 && <p className="text-xs text-slate-500">No permissions recorded.</p>}
          </CardContent>
        </Card>

        <Card className="border-slate-800 bg-slate-900/70">
          <CardHeader>
            <CardTitle className="text-base text-white">Evidence-Backed Findings ({findings.length})</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {findings.slice(0, 8).map((f) => (
              <div key={f.id} className="rounded-lg border border-slate-800 bg-slate-950/60 p-3 text-xs">
                <div className="mb-1 flex items-center justify-between">
                  <span className="font-semibold uppercase text-cyan-300">{f.category}</span>
                  <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] uppercase text-slate-300">
                    {f.evidence_type} · {Math.round((f.confidence || 0) * 100)}%
                  </span>
                </div>
                <p className="text-slate-300">{f.explanation}</p>
                {f.evidence_text && (
                  <blockquote className="mt-1.5 border-l-2 border-cyan-500/40 pl-2 italic text-slate-400">
                    “{f.evidence_text}”
                  </blockquote>
                )}
              </div>
            ))}
            {findings.length === 0 && <p className="text-xs text-slate-500">No findings extracted yet.</p>}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
