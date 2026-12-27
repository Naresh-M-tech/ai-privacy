import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { RefreshCw, Smartphone } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../components/ui/table'
import { listDevices, listScans } from '../services/api'
import { Device, Scan } from '../types'

export default function DeviceScansPage() {
  const [devices, setDevices] = useState<Device[]>([])
  const [scans, setScans] = useState<Scan[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const hasToken = Boolean(localStorage.getItem('access_token'))

  const load = async () => {
    if (!hasToken) {
      setLoading(false)
      return
    }
    setLoading(true)
    setError('')
    try {
      const [dRes, sRes] = await Promise.all([listDevices(), listScans()])
      setDevices(dRes.data || [])
      setScans(sRes.data || [])
    } catch {
      setError('Failed to load device scans. Check authentication and backend status.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  if (!hasToken) {
    return (
      <Card className="border-slate-800 bg-slate-900/70">
        <CardContent className="py-12 text-center space-y-3">
          <Smartphone className="mx-auto h-10 w-10 text-cyan-400" />
          <h2 className="text-lg font-semibold text-white">Authentication Required</h2>
          <p className="text-sm text-slate-400">
            Device scans are isolated per user account. Sign in to inspect your devices and scan logs.
          </p>
          <Link to="/login" className="inline-block rounded-lg bg-cyan-500 px-4 py-2 text-sm font-semibold text-slate-950">
            Sign in
          </Link>
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Device Scans</h1>
          <p className="text-sm text-slate-400">Registered Android devices and submitted scan history</p>
        </div>
        <button
          onClick={load}
          className="inline-flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs font-medium text-slate-200 hover:bg-slate-800"
        >
          <RefreshCw className="h-3.5 w-3.5" /> Refresh
        </button>
      </div>

      {error && <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300">{error}</div>}

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {devices.map((d) => (
          <Card key={d.id} className="border-slate-800 bg-slate-900/70">
            <CardHeader className="pb-2">
              <CardTitle className="text-base text-white">{d.device_name || d.model || d.device_id}</CardTitle>
            </CardHeader>
            <CardContent className="space-y-1 text-xs text-slate-400">
              <div>ID: <span className="font-mono text-cyan-300">{d.device_id}</span></div>
              <div>OS: {d.os_version || 'Unknown'} (SDK {d.sdk_version ?? '—'})</div>
              <div>Hardware: {d.manufacturer || '—'} {d.model || ''}</div>
            </CardContent>
          </Card>
        ))}
        {!loading && devices.length === 0 && (
          <Card className="border-slate-800 bg-slate-900/70 md:col-span-2">
            <CardContent className="py-8 text-sm text-slate-400">
              No devices registered yet. Connect from the PrivacyScope AI Android app to upload scans.
            </CardContent>
          </Card>
        )}
      </div>

      <Card className="border-slate-800 bg-slate-900/70">
        <CardHeader>
          <CardTitle className="text-base text-white">Scan History ({scans.length})</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Type</TableHead>
                <TableHead>Apps Found</TableHead>
                <TableHead>Sensitive Perms</TableHead>
                <TableHead>Exposure Score</TableHead>
                <TableHead>Timestamp</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {scans.map((s) => (
                <TableRow key={s.id}>
                  <TableCell className="capitalize font-medium text-white">{s.scan_type}</TableCell>
                  <TableCell>{s.apps_found}</TableCell>
                  <TableCell>{s.sensitive_permissions}</TableCell>
                  <TableCell>
                    <span className="rounded-full bg-cyan-500/15 px-2.5 py-0.5 text-xs font-semibold text-cyan-300">
                      {(s.risk_score || 0).toFixed(1)}
                    </span>
                  </TableCell>
                  <TableCell className="text-xs text-slate-400">
                    {new Date(s.created_at).toLocaleString()}
                  </TableCell>
                </TableRow>
              ))}
              {!loading && scans.length === 0 && (
                <TableRow>
                  <TableCell colSpan={5} className="py-8 text-center text-slate-500">
                    No scans submitted yet.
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
