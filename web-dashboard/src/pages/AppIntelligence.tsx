import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../components/ui/table'
import { listIntelligenceApps } from '../services/api'
import { AppItem } from '../types'

export default function AppIntelligencePage() {
  const [apps, setApps] = useState<AppItem[]>([])
  const [sortBy, setSortBy] = useState<'risk' | 'name'>('risk')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    listIntelligenceApps()
      .then((res) => setApps(res.data || []))
      .finally(() => setLoading(false))
  }, [])

  const sorted = [...apps].sort((a, b) =>
    sortBy === 'risk'
      ? (b.risk_score || 0) - (a.risk_score || 0)
      : (a.app_name || a.package_name).localeCompare(b.app_name || b.package_name),
  )

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">App Intelligence</h1>
          <p className="text-sm text-slate-400">
            Evidence-backed privacy profiles independent of device installation
          </p>
        </div>
        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value as 'risk' | 'name')}
          className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-slate-200"
        >
          <option value="risk">Sort by Risk Score</option>
          <option value="name">Sort by Name</option>
        </select>
      </div>

      <Card className="border-slate-800 bg-slate-900/70">
        <CardHeader>
          <CardTitle className="text-base text-white">Indexed Applications ({apps.length})</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Application</TableHead>
                <TableHead>Category</TableHead>
                <TableHead>Trackers</TableHead>
                <TableHead>Data Categories</TableHead>
                <TableHead>AI Training</TableHead>
                <TableHead>Score</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {sorted.map((app) => (
                <TableRow key={app.id}>
                  <TableCell>
                    <Link to={`/apps/${app.id}`} className="font-semibold text-cyan-300 hover:underline">
                      {app.app_name || app.package_name}
                    </Link>
                    <div className="text-xs text-slate-500">{app.package_name}</div>
                  </TableCell>
                  <TableCell className="text-xs">{app.category || 'Uncategorized'}</TableCell>
                  <TableCell className="text-xs">{app.trackers_detected?.length || 0}</TableCell>
                  <TableCell className="text-xs">{app.data_collected?.length || 0}</TableCell>
                  <TableCell>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[11px] font-medium ${
                        app.ai_training_disclosed
                          ? 'bg-amber-500/15 text-amber-300'
                          : 'bg-slate-800 text-slate-400'
                      }`}
                    >
                      {app.ai_training_disclosed ? 'Disclosed' : 'Not Disclosed'}
                    </span>
                  </TableCell>
                  <TableCell className="font-bold text-white">{(app.risk_score || 0).toFixed(1)}</TableCell>
                </TableRow>
              ))}
              {!loading && apps.length === 0 && (
                <TableRow>
                  <TableCell colSpan={6} className="py-8 text-center text-slate-500">
                    No applications found.
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  )
}
