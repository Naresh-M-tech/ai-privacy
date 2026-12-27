import { useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card'
import { getRiskHistory } from '../services/api'
import { RiskAssessment } from '../types'

export default function RiskAnalyticsPage() {
  const [history, setHistory] = useState<RiskAssessment[]>([])

  useEffect(() => {
    getRiskHistory().then((res) => setHistory(res.data || []))
  }, [])

  const chartData = history.slice(0, 12).map((h, i) => ({
    label: `#${i + 1}`,
    score: h.score,
    coverage: Math.round((h.evidence_coverage || 0) * 100),
  }))

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Risk Analytics</h1>
        <p className="text-sm text-slate-400">
          Transparent scoring breakdown · Missing evidence reduces coverage rather than assuming malice
        </p>
      </div>

      <Card className="border-slate-800 bg-slate-900/70">
        <CardHeader>
          <CardTitle className="text-base text-white">Recent Risk Assessment Scores &amp; Coverage</CardTitle>
        </CardHeader>
        <CardContent className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="label" stroke="#94a3b8" fontSize={12} />
              <YAxis domain={[0, 100]} stroke="#94a3b8" fontSize={12} />
              <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #334155', color: '#f8fafc' }} />
              <Bar dataKey="score" name="Exposure Score" fill="#06b6d4" radius={[4, 4, 0, 0]} />
              <Bar dataKey="coverage" name="Evidence Coverage %" fill="#10b981" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      <div className="space-y-3">
        {history.slice(0, 10).map((item) => (
          <Card key={item.id} className="border-slate-800 bg-slate-900/70">
            <CardContent className="p-4 text-xs space-y-1">
              <div className="flex justify-between">
                <span className="font-semibold uppercase text-cyan-300">
                  {item.category} · Score {item.score.toFixed(1)}/100
                </span>
                <span className="text-slate-500">{new Date(item.created_at).toLocaleString()}</span>
              </div>
              <p className="text-slate-300">{item.explanation}</p>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  )
}
