import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Search } from 'lucide-react'
import { Card, CardContent } from '../components/ui/card'
import { searchApps } from '../services/api'
import { AppItem } from '../types'

export default function AppSearchPage() {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<AppItem[]>([])
  const [searched, setSearched] = useState(false)
  const [loading, setLoading] = useState(false)

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!query.trim()) return
    setLoading(true)
    setSearched(true)
    try {
      const res = await searchApps(query.trim())
      setResults(res.data || [])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Global App Search</h1>
        <p className="text-sm text-slate-400">Search by app name, package ID, developer, or category</p>
      </div>

      <form onSubmit={handleSearch} className="flex gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-3 h-4 w-4 text-slate-500" />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="e.g., SocialConnect, com.example, Nova, Health..."
            className="w-full rounded-xl border border-slate-700 bg-slate-900 py-2.5 pl-10 pr-4 text-sm text-white focus:border-cyan-500 focus:outline-none"
          />
        </div>
        <button
          type="submit"
          disabled={loading}
          className="rounded-xl bg-cyan-500 px-6 py-2.5 text-sm font-semibold text-slate-950 hover:bg-cyan-400 disabled:opacity-60"
        >
          {loading ? 'Searching...' : 'Search'}
        </button>
      </form>

      <div className="grid gap-4 md:grid-cols-2">
        {results.map((app) => (
          <Link key={app.id} to={`/apps/${app.id}`}>
            <Card className="h-full border-slate-800 bg-slate-900/70 transition hover:border-cyan-500/50">
              <CardContent className="p-5">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="font-semibold text-white">{app.app_name || app.package_name}</div>
                    <div className="text-xs font-mono text-cyan-400">{app.package_name}</div>
                    <div className="mt-1 text-xs text-slate-400">
                      {app.developer || 'Unknown developer'} · {app.category || 'General'}
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-800 px-2.5 py-1 text-sm font-bold text-white">
                    {(app.risk_score || 0).toFixed(1)}
                  </div>
                </div>
              </CardContent>
            </Card>
          </Link>
        ))}
        {searched && !loading && results.length === 0 && (
          <p className="text-sm text-slate-500">No applications matched “{query}”.</p>
        )}
      </div>
    </div>
  )
}
