import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Activity } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../components/ui/table'
import { listMonitoringEvents } from '../services/api'
import { NetworkEvent } from '../types'

export default function NetworkActivityPage() {
  const [events, setEvents] = useState<NetworkEvent[]>([])
  const [loading, setLoading] = useState(true)
  const hasToken = Boolean(localStorage.getItem('access_token'))

  useEffect(() => {
    if (!hasToken) {
      setLoading(false)
      return
    }
    listMonitoringEvents()
      .then((res) => setEvents(res.data || []))
      .finally(() => setLoading(false))
  }, [hasToken])

  if (!hasToken) {
    return (
      <Card className="border-slate-800 bg-slate-900/70">
        <CardContent className="py-12 text-center space-y-3">
          <Activity className="mx-auto h-10 w-10 text-cyan-400" />
          <h2 className="text-lg font-semibold text-white">Sign In Required</h2>
          <p className="text-sm text-slate-400">
            Network metadata logs are private to your account. No HTTPS payload inspection is ever performed.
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
      <div>
        <h1 className="text-2xl font-bold text-white">Network Activity Metadata</h1>
        <p className="text-sm text-slate-400">
          Consent-based VPNService metadata only · Encrypted HTTPS payloads are never inspected
        </p>
      </div>

      <Card className="border-slate-800 bg-slate-900/70">
        <CardHeader>
          <CardTitle className="text-base text-white">Observed Connections ({events.length})</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Domain / Destination</TableHead>
                <TableHead>App Attribution</TableHead>
                <TableHead>Volume (Sent / Recv)</TableHead>
                <TableHead>Tracker Match</TableHead>
                <TableHead>Timestamp</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {events.map((ev) => (
                <TableRow key={ev.id}>
                  <TableCell>
                    <div className="font-mono text-xs text-cyan-300">{ev.domain || ev.destination || '—'}</div>
                    <div className="text-[11px] text-slate-500">{ev.protocol || 'TCP'} · port {ev.port ?? '—'}</div>
                  </TableCell>
                  <TableCell className="text-xs">
                    {ev.app_attribution || 'unknown'}
                    {typeof ev.attribution_confidence === 'number' && (
                      <span className="ml-1 text-slate-500">
                        ({Math.round(ev.attribution_confidence * 100)}%)
                      </span>
                    )}
                  </TableCell>
                  <TableCell className="text-xs font-mono">
                    {ev.bytes_sent ?? 0}B / {ev.bytes_received ?? 0}B
                  </TableCell>
                  <TableCell>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[11px] font-medium ${
                        ev.is_tracker ? 'bg-rose-500/15 text-rose-300' : 'bg-slate-800 text-slate-400'
                      }`}
                    >
                      {ev.is_tracker ? 'Known Tracker' : 'Unclassified'}
                    </span>
                  </TableCell>
                  <TableCell className="text-xs text-slate-400">
                    {new Date(ev.timestamp).toLocaleString()}
                  </TableCell>
                </TableRow>
              ))}
              {!loading && events.length === 0 && (
                <TableRow>
                  <TableCell colSpan={5} className="py-8 text-center text-slate-500">
                    No network events recorded yet.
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
