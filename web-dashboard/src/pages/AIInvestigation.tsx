import { useState } from 'react'
import { Brain, MessageSquare } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card'
import { askPrivacyQuestion, runPolicyAnalysis } from '../services/api'

interface AnalysisResult {
  summary: string
  data_categories: string[]
  sensitive_categories: string[]
  third_party_processors: string[]
  ai_training: { disclosed: boolean; status: string; explanation: string }
  findings: Array<{
    category: string
    evidence_type: string
    explanation: string
    evidence_text?: string
    confidence?: number
  }>
  method: string
}

interface QAResult {
  question: string
  answer: string
  evidence_type: string
  confidence: number
  citations: Array<{ text: string; similarity: number; source_reference: string }>
}

const SAMPLE_POLICY = `We collect your email address, precise GPS location, contacts, and advertising ID. We share information with third-party advertising partners using Google Analytics and Meta Pixel. We may use your user-generated prompts and interactions to train our AI and machine learning models. We retain account data as long as necessary. You may request deletion of your account data via settings.`

export default function AIInvestigationPage() {
  const [policyText, setPolicyText] = useState(SAMPLE_POLICY)
  const [policyUrl, setPolicyUrl] = useState('')
  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null)
  const [question, setQuestion] = useState('Do they train AI models with my data?')
  const [qa, setQa] = useState<QAResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const res = await runPolicyAnalysis({
        policy_text: policyUrl.trim() ? undefined : policyText,
        policy_url: policyUrl.trim() || undefined,
      })
      setAnalysis(res.data)
    } catch (err: unknown) {
      const axiosErr = err as { response?: { data?: { detail?: string } } }
      setError(axiosErr.response?.data?.detail || 'Policy analysis failed.')
    } finally {
      setLoading(false)
    }
  }

  const handleAsk = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!policyText.trim()) return
    setError('')
    try {
      const res = await askPrivacyQuestion({ policy_text: policyText, question })
      setQa(res.data)
    } catch {
      setError('Failed to answer question.')
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">AI Privacy Investigation</h1>
        <p className="text-sm text-slate-400">
          Evidence-grounded policy summarization, category extraction, processor detection & RAG Q&amp;A
        </p>
      </div>

      <Card className="border-slate-800 bg-slate-900/70">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base text-white">
            <Brain className="h-4 w-4 text-cyan-400" /> Policy Analyzer
          </CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleAnalyze} className="space-y-4">
            <input
              value={policyUrl}
              onChange={(e) => setPolicyUrl(e.target.value)}
              placeholder="Optional public privacy policy URL (leave blank to analyze text below)"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-cyan-500 focus:outline-none"
            />
            <textarea
              rows={5}
              value={policyText}
              onChange={(e) => setPolicyText(e.target.value)}
              placeholder="Paste privacy policy text here..."
              className="w-full rounded-lg border border-slate-700 bg-slate-950 p-3 text-sm text-white focus:border-cyan-500 focus:outline-none"
            />
            {error && <p className="text-xs text-rose-400">{error}</p>}
            <button
              type="submit"
              disabled={loading}
              className="rounded-lg bg-cyan-500 px-5 py-2 text-sm font-semibold text-slate-950 hover:bg-cyan-400 disabled:opacity-60"
            >
              {loading ? 'Analyzing...' : 'Run AI Analysis'}
            </button>
          </form>
        </CardContent>
      </Card>

      {analysis && (
        <div className="grid gap-6 lg:grid-cols-2">
          <Card className="border-slate-800 bg-slate-900/70">
            <CardHeader>
              <CardTitle className="text-base text-white">Structured Summary</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4 text-sm">
              <p className="text-slate-200">{analysis.summary}</p>
              <div className="text-[11px] text-slate-500">Method: {analysis.method}</div>
              <div>
                <div className="mb-1 text-xs font-semibold uppercase text-slate-400">Data Categories</div>
                <div className="flex flex-wrap gap-1.5">
                  {analysis.data_categories.map((c) => (
                    <span
                      key={c}
                      className={`rounded-full px-2.5 py-0.5 text-xs ${
                        analysis.sensitive_categories.includes(c)
                          ? 'bg-rose-500/15 text-rose-300'
                          : 'bg-cyan-500/15 text-cyan-300'
                      }`}
                    >
                      {c}
                    </span>
                  ))}
                </div>
              </div>
              <div>
                <div className="mb-1 text-xs font-semibold uppercase text-slate-400">Third-Party Processors</div>
                <div className="flex flex-wrap gap-1.5">
                  {analysis.third_party_processors.length ? (
                    analysis.third_party_processors.map((p) => (
                      <span key={p} className="rounded bg-slate-800 px-2 py-0.5 text-xs text-slate-200">
                        {p}
                      </span>
                    ))
                  ) : (
                    <span className="text-xs text-slate-500">None explicitly named</span>
                  )}
                </div>
              </div>
              <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200">
                <strong>AI Training Status ({analysis.ai_training.status}):</strong>{' '}
                {analysis.ai_training.explanation}
              </div>
            </CardContent>
          </Card>

          <Card className="border-slate-800 bg-slate-900/70">
            <CardHeader>
              <CardTitle className="text-base text-white">
                Extracted Evidence Findings ({analysis.findings.length})
              </CardTitle>
            </CardHeader>
            <CardContent className="max-h-96 space-y-2.5 overflow-y-auto">
              {analysis.findings.map((f, i) => (
                <div key={i} className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 text-xs">
                  <div className="flex justify-between font-semibold text-cyan-300">
                    <span className="uppercase">{f.category}</span>
                    <span className="text-slate-400">
                      {f.evidence_type} · {Math.round((f.confidence || 0) * 100)}%
                    </span>
                  </div>
                  {f.evidence_text && <p className="mt-1 italic text-slate-300">“{f.evidence_text}”</p>}
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      )}

      <Card className="border-slate-800 bg-slate-900/70">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base text-white">
            <MessageSquare className="h-4 w-4 text-emerald-400" /> Evidence-Grounded Q&amp;A (RAG)
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <form onSubmit={handleAsk} className="flex gap-2">
            <input
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
            <button
              type="submit"
              className="rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-emerald-400"
            >
              Ask
            </button>
          </form>
          {qa && (
            <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-4 text-sm space-y-2">
              <div className="flex justify-between text-xs text-slate-400">
                <span>Evidence type: {qa.evidence_type}</span>
                <span>Confidence: {Math.round(qa.confidence * 100)}%</span>
              </div>
              <p className="text-white">{qa.answer}</p>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
