import { useEffect, useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import {
  Activity,
  BarChart3,
  Brain,
  FileText,
  GitCompare,
  History,
  LayoutDashboard,
  LogIn,
  LogOut,
  Menu,
  Radar,
  ScrollText,
  Search,
  Settings,
  Shield,
  Smartphone,
  X,
} from 'lucide-react'
import { getHealth } from '../services/api'

export const NAV_ITEMS = [
  { name: 'Overview', href: '/overview', icon: LayoutDashboard },
  { name: 'Device Scans', href: '/scans', icon: Smartphone },
  { name: 'App Intelligence', href: '/apps', icon: Shield },
  { name: 'App Search', href: '/search', icon: Search },
  { name: 'Privacy Policies', href: '/policies', icon: ScrollText },
  { name: 'AI Investigation', href: '/ai', icon: Brain },
  { name: 'Tracker Explorer', href: '/trackers', icon: Radar },
  { name: 'Network Activity', href: '/network', icon: Activity },
  { name: 'Risk Analytics', href: '/risk', icon: BarChart3 },
  { name: 'App Comparison', href: '/compare', icon: GitCompare },
  { name: 'Historical Findings', href: '/findings', icon: History },
  { name: 'Reports', href: '/reports', icon: FileText },
  { name: 'Settings', href: '/settings', icon: Settings },
]

export default function Layout() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [backendOk, setBackendOk] = useState<boolean | null>(null)
  const navigate = useNavigate()
  const hasToken = Boolean(localStorage.getItem('access_token'))

  useEffect(() => {
    let active = true
    let timer: ReturnType<typeof setTimeout> | undefined
    const check = () => {
      getHealth()
        .then(() => {
          if (active) setBackendOk(true)
        })
        .catch(() => {
          if (active) {
            setBackendOk(false)
            timer = setTimeout(check, 15000)
          }
        })
    }
    check()
    return () => {
      active = false
      if (timer) clearTimeout(timer)
    }
  }, [])

  const handleLogout = () => {
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    navigate('/login')
  }

  return (
    <div className="flex h-screen overflow-hidden bg-slate-950 text-slate-100">
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-30 flex w-64 flex-col border-r border-slate-800/80 bg-slate-900/95 backdrop-blur transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-800/80 px-5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-cyan-500/15 text-cyan-400 ring-1 ring-cyan-500/30">
              <Shield className="h-5 w-5" />
            </div>
            <div>
              <div className="text-sm font-bold tracking-tight text-white">PrivacyScope AI</div>
              <div className="text-[10px] uppercase tracking-widest text-cyan-400/90">
                Intelligence Ops
              </div>
            </div>
          </div>
          <button className="lg:hidden text-slate-400 hover:text-white" onClick={() => setSidebarOpen(false)}>
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon
            return (
              <NavLink
                key={item.name}
                to={item.href}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-all ${
                    isActive
                      ? 'bg-cyan-500/15 text-cyan-300 ring-1 ring-cyan-500/30'
                      : 'text-slate-400 hover:bg-slate-800/70 hover:text-slate-100'
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span className="truncate">{item.name}</span>
              </NavLink>
            )
          })}
        </nav>

        <div className="border-t border-slate-800/80 p-3">
          {hasToken ? (
            <button
              onClick={handleLogout}
              className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-slate-400 hover:bg-slate-800 hover:text-rose-300"
            >
              <LogOut className="h-4 w-4" />
              Sign out
            </button>
          ) : (
            <button
              onClick={() => navigate('/login')}
              className="flex w-full items-center gap-2.5 rounded-lg bg-cyan-500/15 px-3 py-2 text-sm font-medium text-cyan-300 hover:bg-cyan-500/25"
            >
              <LogIn className="h-4 w-4" />
              Sign in / Register
            </button>
          )}
        </div>
      </aside>

      {sidebarOpen && (
        <div
          className="fixed inset-0 z-20 bg-black/60 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Main Content */}
      <div className="flex flex-1 flex-col overflow-hidden">
        <header className="flex h-16 shrink-0 items-center justify-between border-b border-slate-800/80 bg-slate-950/80 px-6 backdrop-blur">
          <div className="flex items-center gap-3">
            <button
              className="rounded-lg p-2 text-slate-400 hover:bg-slate-800 hover:text-white lg:hidden"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu className="h-5 w-5" />
            </button>
            <span className="hidden text-xs font-medium text-slate-400 sm:inline">
              Evidence-based mobile privacy monitoring · Verified · Disclosed · Inferred · Unknown
            </span>
          </div>
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-2 rounded-full border border-slate-800 bg-slate-900 px-3 py-1 text-xs">
              <span
                className={`h-2 w-2 rounded-full ${
                  backendOk === null
                    ? 'bg-amber-400 animate-pulse'
                    : backendOk
                      ? 'bg-emerald-400'
                      : 'bg-rose-500'
                }`}
              />
              <span className="text-slate-300">
                API {backendOk === null ? 'Checking' : backendOk ? 'Connected' : 'Offline'}
              </span>
            </div>
          </div>
        </header>

        <main className="flex-1 overflow-y-auto p-6">
          <div className="mx-auto max-w-7xl space-y-6">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  )
}
