import { useEffect, useState } from 'react'
import { ExternalLink, ScrollText } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card'
import { listPolicies } from '../services/api'
import { PolicyItem } from '../types'

export default function PrivacyPoliciesPage() {
  const [policies, setPolicies] = useState<PolicyItem[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    listPolicies()
      .then((res) => setPolicies(res.data || []))
      .finally(() => setLoading(false))
  }, [])

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Privacy Policies</h1>
        <p className="text-sm text-slate-400">
          Crawled policy documents, version hashes, and AI training disclosure flags
        </p>
      </div>

      <div className="space-y-4">
        {policies.map((p) => (
          <Card key={p.id} className="border-slate-800 bg-slate-900/70">
            <CardHeader className="pb-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <CardTitle className="flex items-center gap-2 text-sm text-white">
                  <ScrollText className="h-4 w-4 text-cyan-400" />
                  <a
                    href={p.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 hover:text-cyan-300"
                  >
                    {p.source_url}
                    <ExternalLink className="h-3 w-3" />
                  </a>
                </CardTitle>
                <div className="flex gap-2 text-[11px]">
                  <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-slate-300">
                    {p.version || 'v1'}
                  </span>
                  <span
                    className={`rounded px-2 py-0.5 font-medium ${
                      p.crawl_status === 'completed'
                        ? 'bg-emerald-500/15 text-emerald-300'
                        : 'bg-rose-500/15 text-rose-300'
                    }`}
                  >
                    {p.crawl_status}
                  </span>
                  {p.is_ai_processing_disclosed && (
                    <span className="rounded bg-amber-500/15 px-2 py-0.5 font-medium text-amber-300">
                      AI Training Disclosed
                    </span>
                  )}
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-2">
              {p.excerpt && <p className="text-xs leading-relaxed text-slate-300">{p.excerpt}...</p>}
              {p.error_message && <p className="text-xs text-rose-400">Error: {p.error_message}</p>}
              <p className="text-[11px] text-slate-500">
                Fetched {new Date(p.fetched_at).toLocaleString()}
              </p>
            </CardContent>
          </Card>
        ))}
        {!loading && policies.length === 0 && (
          <Card className="border-slate-800 bg-slate-900/70">
            <CardContent className="py-10 text-center text-sm text-slate-500">
              No privacy policies analyzed yet. Use AI Investigation to analyze one.
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  )
}
