import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { AlertTriangle, Radar, Shield, Smartphone } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card'
import { listApps, listDevices, listScans, listTrackers } from '../services/api'
import { AppItem, TrackerItem } from '../types'

const RISK_COLORS = {
  Low: '#10b981',
  Medium: '#f59e0b',
  High: '#f97316',
  Critical: '#f43f5e',
}

export default function OverviewPage() {
  const [apps, setApps] = useState<AppItem[]>([])
  const [trackers, setTrackers] = useState<TrackerItem[]>([])
  const [scanCount, setScanCount] = useState(0)
  const [deviceCount, setDeviceCount] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    const load = async () => {
      try {
        const [appsRes, trackersRes] = await Promise.all([listApps(), listTrackers()])
        setApps(appsRes.data || [])
        setTrackers(trackersRes.data || [])
        if (localStorage.getItem('access_token')) {
          const [scansRes, devsRes] = await Promise.allSettled([listScans(), listDevices()])
          if (scansRes.status === 'fulfilled') setScanCount(scansRes.value.data.length)
          if (devsRes.status === 'fulfilled') setDeviceCount(devsRes.value.data.length)
        }
      } catch {
        const apiTarget = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'
        setError(`Unable to reach backend API at ${apiTarget}. Verify the backend is live and allows this origin in BACKEND_CORS_ORIGINS.`)
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  if (loading) {
    return <div className="py-16 text-center text-sm text-slate-400">Loading intelligence overview...</div>
  }

  if (error) {
    return (
      <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-6 text-sm text-rose-200">
        {error}
      </div>
    )
  }

  const avgRisk = apps.length
    ? (apps.reduce((sum, a) => sum + (a.risk_score || 0), 0) / apps.length).toFixed(1)
    : '0.0'
  const highRiskCount = apps.filter((a) => (a.risk_score || 0) >= 50).length
  const aiTrainingApps = apps.filter((a) => a.ai_training_disclosed).length

  const distData = [
    { name: 'Low', value: apps.filter((a) => (a.risk_score || 0) < 25).length },
    { name: 'Medium', value: apps.filter((a) => (a.risk_score || 0) >= 25 && (a.risk_score || 0) < 50).length },
    { name: 'High', value: apps.filter((a) => (a.risk_score || 0) >= 50 && (a.risk_score || 0) < 75).length },
    { name: 'Critical', value: apps.filter((a) => (a.risk_score || 0) >= 75).length },
  ].filter((d) => d.value > 0)

  const appBarData = apps.slice(0, 8).map((a) => ({
    name: (a.app_name || a.package_name).replace(' (Demo)', '').slice(0, 14),
    score: Number((a.risk_score || 0).toFixed(1)),
  }))

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">Security Overview</h1>
          <p className="text-sm text-slate-400">
            Unified device scanner & global application privacy intelligence
          </p>
        </div>
        <Link
          to="/ai"
          className="rounded-lg bg-cyan-500 px-4 py-2 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400"
        >
          Analyze Privacy Policy
        </Link>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="border-slate-800 bg-slate-900/70">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Apps Indexed
            </CardTitle>
            <Shield className="h-4 w-4 text-cyan-400" />
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-white">{apps.length}</div>
            <p className="mt-1 text-xs text-slate-400">{aiTrainingApps} disclose AI training</p>
          </CardContent>
        </Card>
        <Card className="border-slate-800 bg-slate-900/70">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Average Exposure
            </CardTitle>
            <AlertTriangle className="h-4 w-4 text-amber-400" />
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-white">{avgRisk}</div>
            <p className="mt-1 text-xs text-slate-400">{highRiskCount} high / critical apps</p>
          </CardContent>
        </Card>
        <Card className="border-slate-800 bg-slate-900/70">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Device Scans
            </CardTitle>
            <Smartphone className="h-4 w-4 text-emerald-400" />
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-white">{scanCount}</div>
            <p className="mt-1 text-xs text-slate-400">
              {localStorage.getItem('access_token')
                ? `${deviceCount} registered device(s)`
                : 'Sign in to view personal scans'}
            </p>
          </CardContent>
        </Card>
        <Card className="border-slate-800 bg-slate-900/70">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Tracker Catalog
            </CardTitle>
            <Radar className="h-4 w-4 text-violet-400" />
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-white">{trackers.length}</div>
            <p className="mt-1 text-xs text-slate-400">Known SDK/domain signatures</p>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="border-slate-800 bg-slate-900/70 lg:col-span-2">
          <CardHeader>
            <CardTitle className="text-base text-white">App Exposure Scores (0–100)</CardTitle>
          </CardHeader>
          <CardContent className="h-72">
            {appBarData.length ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={appBarData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="name" stroke="#94a3b8" fontSize={12} />
                  <YAxis domain={[0, 100]} stroke="#94a3b8" fontSize={12} />
                  <Tooltip
                    contentStyle={{ background: '#0f172a', border: '1px solid #334155', color: '#f8fafc' }}
                  />
                  <Bar dataKey="score" fill="#06b6d4" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex h-full items-center justify-center text-sm text-slate-500">
                No apps indexed yet.
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="border-slate-800 bg-slate-900/70">
          <CardHeader>
            <CardTitle className="text-base text-white">Risk Distribution</CardTitle>
          </CardHeader>
          <CardContent className="h-72">
            {distData.length ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={distData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={52}
                    outerRadius={84}
                    paddingAngle={4}
                  >
                    {distData.map((entry) => (
                      <Cell
                        key={entry.name}
                        fill={RISK_COLORS[entry.name as keyof typeof RISK_COLORS]}
                      />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{ background: '#0f172a', border: '1px solid #334155', color: '#f8fafc' }}
                  />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex h-full items-center justify-center text-sm text-slate-500">
                No risk assessments recorded.
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      <Card className="border-slate-800 bg-slate-900/70">
        <CardHeader>
          <CardTitle className="text-base text-white">Tracked Applications Snapshot</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid gap-3 md:grid-cols-2">
            {apps.slice(0, 6).map((app) => {
              const score = app.risk_score || 0
              const badge =
                score >= 75
                  ? 'bg-rose-500/15 text-rose-300'
                  : score >= 50
                    ? 'bg-orange-500/15 text-orange-300'
                    : score >= 25
                      ? 'bg-amber-500/15 text-amber-300'
                      : 'bg-emerald-500/15 text-emerald-300'
              return (
                <Link
                  key={app.id}
                  to={`/apps/${app.id}`}
                  className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950/60 p-4 transition hover:border-cyan-500/40"
                >
                  <div className="min-w-0">
                    <div className="truncate font-semibold text-white">
                      {app.app_name || app.package_name}
                    </div>
                    <div className="truncate text-xs text-slate-400">
                      {app.developer || 'Unknown developer'} · {app.package_name}
                    </div>
                  </div>
                  <span className={`ml-3 shrink-0 rounded-full px-3 py-1 text-xs font-bold ${badge}`}>
                    {score.toFixed(1)}
                  </span>
                </Link>
              )
            })}
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
