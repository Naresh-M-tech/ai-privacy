import { useEffect, useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card'
import { listFindings } from '../services/api'
import { Finding } from '../types'

export default function HistoricalFindingsPage() {
  const [findings, setFindings] = useState<Finding[]>([])
  const [evidenceFilter, setEvidenceFilter] = useState('')

  useEffect(() => {
    listFindings(evidenceFilter ? { evidence_type: evidenceFilter } : undefined).then((res) =>
      setFindings(res.data || []),
    )
  }, [evidenceFilter])

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Historical Findings</h1>
          <p className="text-sm text-slate-400">Provenance-linked privacy findings across all analyses</p>
        </div>
        <select
          value={evidenceFilter}
          onChange={(e) => setEvidenceFilter(e.target.value)}
          className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white"
        >
          <option value="">All evidence types</option>
          <option value="verified">Verified</option>
          <option value="disclosed">Disclosed</option>
          <option value="inferred">Inferred</option>
          <option value="unknown">Unknown</option>
        </select>
      </div>

      <div className="space-y-3">
        {findings.map((f) => (
          <Card key={f.id} className="border-slate-800 bg-slate-900/70">
            <CardHeader className="pb-2">
              <div className="flex justify-between">
                <CardTitle className="text-sm uppercase text-cyan-300">{f.category}</CardTitle>
                <span className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-300">
                  {f.evidence_type} · {Math.round((f.confidence || 0) * 100)}%
                </span>
              </div>
            </CardHeader>
            <CardContent className="space-y-1.5 text-xs">
              <p className="text-slate-200">{f.explanation}</p>
              {f.evidence_text && (
                <blockquote className="border-l-2 border-cyan-500/40 pl-2 italic text-slate-400">
                  “{f.evidence_text}”
                </blockquote>
              )}
              <div className="text-[11px] text-slate-500">
                Source: {f.source_reference || 'N/A'} · Method: {f.model_method || 'rule-based'}
              </div>
            </CardContent>
          </Card>
        ))}
        {findings.length === 0 && (
          <p className="py-8 text-center text-sm text-slate-500">No findings match the current filter.</p>
        )}
      </div>
    </div>
  )
}
