import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Download, FileText, Plus } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card'
import { exportReportMarkdown, generateReport, listReports } from '../services/api'
import { ReportItem } from '../types'

export default function ReportsPage() {
  const [reports, setReports] = useState<ReportItem[]>([])
  const [loading, setLoading] = useState(true)
  const hasToken = Boolean(localStorage.getItem('access_token'))

  const load = async () => {
    if (!hasToken) {
      setLoading(false)
      return
    }
    try {
      const res = await listReports()
      setReports(res.data || [])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const handleGenerate = async () => {
    await generateReport({ report_type: 'portfolio' })
    await load()
  }

  const handleDownloadMd = async (id: string, title: string) => {
    const res = await exportReportMarkdown(id)
    const blob = new Blob([res.data], { type: 'text/markdown' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${title.replace(/\s+/g, '_').toLowerCase()}.md`
    a.click()
    URL.revokeObjectURL(url)
  }

  if (!hasToken) {
    return (
      <Card className="border-slate-800 bg-slate-900/70">
        <CardContent className="py-12 text-center space-y-3">
          <FileText className="mx-auto h-10 w-10 text-cyan-400" />
          <h2 className="text-lg font-semibold text-white">Sign In Required</h2>
          <p className="text-sm text-slate-400">Sign in to generate and export privacy reports.</p>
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
          <h1 className="text-2xl font-bold text-white">Privacy Reports</h1>
          <p className="text-sm text-slate-400">Generated JSON &amp; Markdown intelligence exports</p>
        </div>
        <button
          onClick={handleGenerate}
          className="inline-flex items-center gap-2 rounded-lg bg-cyan-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-cyan-400"
        >
          <Plus className="h-4 w-4" /> Generate Portfolio Report
        </button>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {reports.map((r) => (
          <Card key={r.id} className="border-slate-800 bg-slate-900/70">
            <CardHeader className="pb-2">
              <CardTitle className="text-base text-white">{r.title}</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-xs text-slate-400">
              <div>Type: <span className="text-cyan-300 uppercase">{r.report_type}</span></div>
              <div>Generated: {new Date(r.generated_at).toLocaleString()}</div>
              <button
                onClick={() => handleDownloadMd(r.id, r.title)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-white hover:border-cyan-500"
              >
                <Download className="h-3.5 w-3.5" /> Export Markdown
              </button>
            </CardContent>
          </Card>
        ))}
        {!loading && reports.length === 0 && (
          <p className="text-sm text-slate-500">No reports generated yet.</p>
        )}
      </div>
    </div>
  )
}
