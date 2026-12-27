import { useEffect, useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../components/ui/table'
import { listTrackers } from '../services/api'
import { TrackerItem } from '../types'

export default function TrackerExplorerPage() {
  const [trackers, setTrackers] = useState<TrackerItem[]>([])
  const [filter, setFilter] = useState('')

  useEffect(() => {
    listTrackers().then((res) => setTrackers(res.data || []))
  }, [])

  const filtered = trackers.filter(
    (t) =>
      t.name.toLowerCase().includes(filter.toLowerCase()) ||
      (t.company || '').toLowerCase().includes(filter.toLowerCase()) ||
      (t.domain || '').toLowerCase().includes(filter.toLowerCase()),
  )

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Tracker &amp; SDK Explorer</h1>
          <p className="text-sm text-slate-400">
            Cataloged advertising, analytics, attribution, and crash-reporting SDK signatures
          </p>
        </div>
        <input
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          placeholder="Filter trackers..."
          className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white"
        />
      </div>

      <Card className="border-slate-800 bg-slate-900/70">
        <CardHeader>
          <CardTitle className="text-base text-white">Known Trackers ({filtered.length})</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Tracker Name</TableHead>
                <TableHead>Company</TableHead>
                <TableHead>Category</TableHead>
                <TableHead>Domain Signature</TableHead>
                <TableHead>Apps Observed</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filtered.map((t) => (
                <TableRow key={t.id}>
                  <TableCell className="font-semibold text-white">{t.name}</TableCell>
                  <TableCell>{t.company || '—'}</TableCell>
                  <TableCell>
                    <span className="rounded-full bg-violet-500/15 px-2.5 py-0.5 text-xs text-violet-300">
                      {t.category || 'unknown'}
                    </span>
                  </TableCell>
                  <TableCell className="font-mono text-xs text-cyan-400">{t.domain || '—'}</TableCell>
                  <TableCell className="font-bold text-white">{t.apps_count}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  )
}
