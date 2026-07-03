'use client'

import { useEffect, useState, useCallback, useMemo } from 'react'
import { X, TrendingUp, TrendingDown, Wallet, BarChart3, Activity, AlertTriangle, RefreshCw, LayoutDashboard, Target, Upload } from 'lucide-react'

// ── Types ────────────────────────────────────────────────────────────────────

interface Totals {
  invested: number; value: number; pl: number; pl_pct: number
}

interface Position {
  ticker: string; qty: number; entry: number; type: string
  stop: number | null; price: number | null; value: number | null
  pl: number | null; pl_pct: number | null
}

interface Alert { ticker: string; price: number; stop: number; diff: number }

interface Signal { ticker: string; type: string; level: number; current: number; distance: number }

interface Level {
  ticker: string; price: number; change_pct: number
  buy_5: number; buy_5_dist: number; sell_5: number; sell_5_dist: number
  buy_10: number; buy_10_dist: number; sell_10: number; sell_10_dist: number
}

interface WatchItem { ticker: string; price: number | null; change_pct: number | null }

interface IndexItem { ticker: string; name: string; price: number | null; change_pct: number | null }

interface DashboardData {
  totals: Totals
  positions: Position[]
  alerts: Alert[]
  signals: Signal[]
  levels: Level[]
  watchlist: WatchItem[]
  indices: IndexItem[]
  sentiment: string
}

// ── Helpers ──────────────────────────────────────────────────────────────────

const fmt = (n: number | null | undefined, d = 2) =>
  n != null ? n.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }) : '—'

const usd = (n: number | null | undefined) =>
  n != null ? `$${fmt(n)}` : '—'

const cls = (...args: (string | false | undefined)[]) => args.filter(Boolean).join(' ')

// ── Tab Component ────────────────────────────────────────────────────────────

function TabBar({ tabs, active, onChange }: {
  tabs: { id: string; label: string; icon: React.ReactNode }[]
  active: string
  onChange: (id: string) => void
}) {
  return (
    <div className="grid grid-cols-2 gap-1 bg-[var(--bg-card)] rounded-xl p-1 border border-[var(--border)]">
      {tabs.map((t) => (
        <button
          key={t.id}
          onClick={() => onChange(t.id)}
          className={cls(
            'flex items-center justify-center gap-1.5 px-1 py-2 lg:py-2.5 rounded-lg text-[11px] lg:text-sm font-medium transition-all',
            active === t.id
              ? 'bg-[var(--accent)] text-white shadow-lg shadow-[var(--accent)]/20'
              : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-white/5'
          )}
        >
          <span className="hidden xs:inline">{t.icon}</span>
          <span className="truncate">{t.label}</span>
        </button>
      ))}
    </div>
  )
}

// ── Stat Card ────────────────────────────────────────────────────────────────

function StatCard({ label, value, subvalue, color, icon }: {
  label: string
  value: string
  subvalue?: string
  color?: 'green' | 'red' | 'yellow' | 'blue'
  icon?: React.ReactNode
}) {
  const borderColors = {
    green: 'border-l-[var(--green)]',
    red: 'border-l-[var(--red)]',
    yellow: 'border-l-[var(--yellow)]',
    blue: 'border-l-[var(--blue)]',
  }
  const textColors = {
    green: 'text-[var(--green)]',
    red: 'text-[var(--red)]',
    yellow: 'text-[var(--yellow)]',
    blue: 'text-[var(--blue)]',
  }
  return (
    <div className={cls(
      'bg-[var(--bg-card)] border border-[var(--border)] rounded-xl p-5 hover:bg-[var(--bg-card-hover)] transition-colors animate-fade-in',
      color ? `border-l-[3px] ${borderColors[color]}` : ''
    )}>
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs font-medium text-[var(--text-secondary)] uppercase tracking-wider">{label}</span>
        {icon && <span className="text-[var(--text-secondary)]">{icon}</span>}
      </div>
      <div className={cls('text-2xl font-bold', color ? textColors[color] : 'text-[var(--text-primary)]')}>
        {value}
      </div>
      {subvalue && (
        <div className={cls('text-xs mt-1', color ? textColors[color] : 'text-[var(--text-secondary)]')}>{subvalue}</div>
      )}
    </div>
  )
}

// ── Position Row ─────────────────────────────────────────────────────────────

function PositionRow({ p }: { p: Position }) {
  const isUp = p.pl_pct != null && p.pl_pct >= 0
  const isDown = p.pl_pct != null && p.pl_pct < 0

  // P&L bar: clamp pl_pct to ±30%, map to percentage width
  const plPctRaw = p.pl_pct ?? 0
  const clamped = Math.max(-30, Math.min(30, plPctRaw))
  // For positive: bar grows from center to right; for negative: from center to left
  const barPct = Math.abs(clamped) / 30 * 100

  return (
    <tr className="border-b border-[var(--border)] hover:bg-white/[0.02] transition-colors">
      <td className="py-3 px-3">
        <div className="flex items-center gap-2">
          <span className="font-semibold text-sm">{p.ticker}</span>
          <span className="text-[10px] px-1.5 py-0.5 rounded bg-white/5 text-[var(--text-secondary)]">{p.type}</span>
        </div>
      </td>
      <td className="py-3 px-3 text-sm text-right">{p.qty}</td>
      <td className="py-3 px-3 text-sm text-right text-[var(--text-secondary)]">{usd(p.entry)}</td>
      <td className="py-3 px-3 text-sm text-right font-medium">{usd(p.price)}</td>
      <td className="py-3 px-3 text-sm text-right text-[var(--text-secondary)]">{p.stop ? usd(p.stop) : '—'}</td>
      <td className={cls('py-3 px-3 text-sm text-right font-semibold tabular-nums', isUp && 'text-[var(--green)]', isDown && 'text-[var(--red)]')}>
        {p.pl != null ? `${p.pl >= 0 ? '+' : ''}${usd(p.pl)}` : '—'}
      </td>
      <td className={cls('py-3 px-3 text-sm text-right font-semibold tabular-nums', isUp && 'text-[var(--green)]', isDown && 'text-[var(--red)]')}>
        <div className="flex items-center justify-end gap-2">
          {/* P&L visual bar */}
          <div className="relative w-16 h-1.5 bg-white/5 rounded-full overflow-hidden shrink-0">
            {p.pl_pct != null && (
              <>
                {/* Center line */}
                <div className="absolute inset-y-0 left-1/2 w-px bg-white/10" />
                {isUp && (
                  <div
                    className="absolute inset-y-0 left-1/2 bg-[var(--green)] rounded-full pl-bar-right"
                    style={{ width: `${barPct / 2}%`, '--bar-width': `${barPct / 2}%` } as React.CSSProperties}
                  />
                )}
                {isDown && (
                  <div
                    className="absolute inset-y-0 right-1/2 bg-[var(--red)] rounded-full pl-bar-left"
                    style={{ width: `${barPct / 2}%`, '--bar-width': `${barPct / 2}%` } as React.CSSProperties}
                  />
                )}
              </>
            )}
          </div>
          <span>{p.pl_pct != null ? `${p.pl_pct >= 0 ? '+' : ''}${fmt(p.pl_pct, 1)}%` : '—'}</span>
        </div>
      </td>
    </tr>
  )
}

// ── Index Card ───────────────────────────────────────────────────────────────

function IndexCard({ ix }: { ix: IndexItem }) {
  const isUp = (ix.change_pct ?? 0) >= 0
  const isDown = (ix.change_pct ?? 0) < 0
  return (
    <div className={cls(
      'relative rounded-xl p-4 border transition-all overflow-hidden',
      isUp
        ? 'bg-gradient-to-br from-[var(--green-subtle)] to-[var(--bg-card)] border-[var(--green)]/15'
        : isDown
        ? 'bg-gradient-to-br from-[var(--red-subtle)] to-[var(--bg-card)] border-[var(--red)]/15'
        : 'bg-[var(--bg-card)] border-[var(--border)]'
    )}>
      <div className="flex items-center justify-between mb-2">
        <span className="text-[10px] font-medium text-[var(--text-secondary)] uppercase tracking-wider">{ix.name}</span>
        {ix.change_pct != null && (
          isUp
            ? <TrendingUp size={14} className="text-[var(--green)]" />
            : <TrendingDown size={14} className="text-[var(--red)]" />
        )}
      </div>
      <div className="text-lg lg:text-xl font-bold tabular-nums mb-1">
        {ix.price != null ? ix.price.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : '—'}
      </div>
      {ix.price != null && (
        <div className="text-[10px] text-[var(--text-secondary)]">USD</div>
      )}
      <div className={cls('text-xs font-semibold mt-1', isUp ? 'text-[var(--green)]' : isDown ? 'text-[var(--red)]' : 'text-[var(--text-secondary)]')}>
        {ix.change_pct != null ? `${ix.change_pct >= 0 ? '+' : ''}${fmt(ix.change_pct, 2)}%` : '—'}
      </div>
    </div>
  )
}

// ── Main Component ───────────────────────────────────────────────────────────

const TABS = [
  { id: 'portfolio', label: 'Portfolio', icon: <LayoutDashboard size={16} /> },
  { id: 'levels', label: 'Niveles Tácticos', icon: <Target size={16} /> },
]

export default function Dashboard() {
  const [data, setData] = useState<DashboardData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [tab, setTab] = useState('portfolio')
  const [lastUpdate, setLastUpdate] = useState<string>('')
  const [timeLeft, setTimeLeft] = useState(0)
  const [dismissedAlerts, setDismissedAlerts] = useState<Set<string>>(new Set())
  const [dismissingAlerts, setDismissingAlerts] = useState<Set<string>>(new Set())
  const [ingesting, setIngesting] = useState(false)
  const [ingestResult, setIngestResult] = useState<string | null>(null)

  // Determinar si el mercado está abierto (simplificado: entre 9:30 y 16:00 ET)
  const marketHours = useMemo(() => {
    const now = new Date()
    const et = new Date(now.toLocaleString('en-US', { timeZone: 'America/New_York' }))
    const hour = et.getHours()
    const min = et.getMinutes()
    const totalMin = hour * 60 + min
    const open = 9 * 60 + 30
    const close = 16 * 60
    return { isOpen: totalMin >= open && totalMin < close, hour: et.getHours(), min: et.getMinutes() }
  }, [timeLeft])

  const fetchData = useCallback(async () => {
    try {
      const res = await fetch('/api/dashboard')
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      const d: DashboardData = await res.json()
      setData(d)
      setError(null)
      setLastUpdate(new Date().toLocaleTimeString('es-CO', { hour: '2-digit', minute: '2-digit' }))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Error de conexión')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchData()
    const interval = setInterval(fetchData, 5 * 60 * 1000) // cada 5 min
    const tick = setInterval(() => setTimeLeft((t) => t + 1), 1000)
    return () => { clearInterval(interval); clearInterval(tick) }
  }, [fetchData])

  const dismissAlert = useCallback((ticker: string) => {
    setDismissingAlerts((prev) => new Set(prev).add(ticker))
    setTimeout(() => {
      setDismissedAlerts((prev) => new Set(prev).add(ticker))
    }, 350)
  }, [])

  const handleIngest = useCallback(async () => {
    setIngesting(true)
    setIngestResult(null)
    try {
      const res = await fetch('/api/ingest-tastytrade', { method: 'POST' })
      const data = await res.json()
      if (data.success) {
        const { positions, transactions_history, year_to_date_history } = data.results
        let msg = '✅ Ingesta completada: '
        const parts = []
        if (positions.processed) parts.push(`${positions.count} posiciones (${positions.file})`)
        if (transactions_history.processed) parts.push(`${transactions_history.count} transacciones (${transactions_history.file})`)
        if (year_to_date_history.processed) parts.push(`${year_to_date_history.count} YTD (${year_to_date_history.file})`)
        msg += parts.join(', ') || 'sin archivos nuevos'
        setIngestResult(msg)
        // Refrescar dashboard tras ingesta exitosa
        await fetchData()
      } else {
        setIngestResult(`❌ Error: ${data.message}`)
      }
    } catch (e) {
      setIngestResult(`❌ Error de conexión: ${e instanceof Error ? e.message : 'desconocido'}`)
    } finally {
      setIngesting(false)
      // Limpiar mensaje tras 5s
      setTimeout(() => setIngestResult(null), 5000)
    }
  }, [fetchData])

  // Filtrar alerts descartados
  const visibleAlerts = useMemo(() => {
    if (!data) return []
    return data.alerts.filter((a) => !dismissedAlerts.has(a.ticker))
  }, [data, dismissedAlerts])

  // ── Render ──────────────────────────────────────────────────────────────

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[var(--bg-primary)]">
        <div className="text-center space-y-4">
          <div className="w-12 h-12 border-2 border-[var(--accent)] border-t-transparent rounded-full animate-spin mx-auto" />
          <p className="text-[var(--text-secondary)] text-sm">Cargando dashboard...</p>
        </div>
      </div>
    )
  }

  if (error && !data) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[var(--bg-primary)]">
        <div className="text-center space-y-4 max-w-md">
          <AlertTriangle size={48} className="text-[var(--red)] mx-auto" />
          <h2 className="text-xl font-bold">Error de conexión</h2>
          <p className="text-[var(--text-secondary)] text-sm">{error}</p>
          <button onClick={fetchData} className="px-4 py-2 bg-[var(--accent)] rounded-lg text-sm hover:opacity-90 transition-opacity">
            Reintentar
          </button>
        </div>
      </div>
    )
  }

  const d = data!
  const { totals, positions, alerts, signals, levels, watchlist, indices, sentiment } = d

  return (
    <div className="min-h-screen bg-[var(--bg-primary)]">
      {/* Header */}
      <header className="sticky top-0 z-50 border-b border-[var(--border)] bg-[var(--bg-primary)]/80 backdrop-blur-xl">
        <div className="max-w-7xl mx-auto px-3 lg:px-6">
          <div className="flex items-center justify-between h-14 lg:h-16">
            <div className="flex items-center gap-2 min-w-0">
              <div className="w-7 h-7 lg:w-8 lg:h-8 bg-gradient-to-br from-[var(--accent)] to-purple-500 rounded-lg flex items-center justify-center shrink-0">
                <BarChart3 size={16} className="text-white" />
              </div>
              <div className="min-w-0">
                <h1 className="text-sm lg:text-lg font-bold truncate">Trading Dashboard</h1>
                <p className="text-[9px] lg:text-[10px] text-[var(--text-secondary)] truncate">Esteban · {lastUpdate && `Última actualización ${lastUpdate}`}</p>
              </div>
            </div>
            <div className="flex items-center gap-1.5 lg:gap-3 shrink-0">
              <div className="hidden sm:flex items-center gap-1 px-2 py-1 rounded-full bg-white/5 text-[10px]">
                <Activity size={10} className={timeLeft % 60 < 30 ? 'text-[var(--green)]' : 'text-[var(--text-secondary)]'} />
                <span className="text-[var(--text-secondary)]">{5 - Math.floor(timeLeft / 60) % 5}min</span>
              </div>
              <div className={cls(
                'px-2 py-1 rounded-full text-[10px] lg:text-xs font-medium truncate max-w-[140px] lg:max-w-none',
                sentiment.includes('Positivo') ? 'bg-[var(--green)]/10 text-[var(--green)]' :
                sentiment.includes('Negativo') ? 'bg-[var(--red)]/10 text-[var(--red)]' :
                'bg-[var(--yellow)]/10 text-[var(--yellow)]'
              )}>
                {sentiment}
              </div>
              <button onClick={fetchData} className="p-1.5 rounded-lg hover:bg-white/5 transition-colors" title="Actualizar datos">
                <RefreshCw size={14} className="text-[var(--text-secondary)]" />
              </button>
              <button onClick={handleIngest} disabled={ingesting} className="px-3 py-1.5 rounded-lg text-[10px] lg:text-xs font-medium bg-[var(--accent)] text-white hover:opacity-90 transition-opacity disabled:opacity-50 disabled:cursor-not-allowed" title="Ingestar CSV de Tastytrade">
                {ingesting ? (
                  <>
                    <span className="inline-block w-3 h-3 border-2 border-white/30 border-t-white rounded-full animate-spin mr-1" />
                    Procesando...
                  </>
                ) : (
                  <>
                    <Upload size={12} className="inline-block mr-1" />
                    Ingestar CSV
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Ingest result toast */}
      {ingestResult && (
        <div className="max-w-7xl mx-auto px-3 lg:px-6 py-2 animate-fade-in">
          <div className="px-4 py-2 rounded-lg bg-[var(--bg-card)] border border-[var(--border)] text-sm text-[var(--text-secondary)] flex items-center gap-2">
            <span>{ingestResult}</span>
          </div>
        </div>
      )}

      <main className="max-w-7xl mx-auto px-3 lg:px-6 py-4 lg:py-6 space-y-3 lg:space-y-6">
        {/* Summary Cards */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard
            label="Invertido"
            value={usd(totals.invested)}
            icon={<Wallet size={16} />}
            color="blue"
          />
          <StatCard
            label="Valor Actual"
            value={usd(totals.value)}
            icon={<TrendingUp size={16} />}
            color={totals.pl >= 0 ? 'green' : 'red'}
          />
          <StatCard
            label="P&L Total"
            value={`${totals.pl >= 0 ? '+' : ''}${usd(totals.pl)}`}
            subvalue={`${totals.pl_pct >= 0 ? '+' : ''}${fmt(totals.pl_pct, 2)}%`}
            color={totals.pl >= 0 ? 'green' : 'red'}
            icon={totals.pl >= 0 ? <TrendingUp size={16} /> : <TrendingDown size={16} />}
          />
          <StatCard
            label="Posiciones"
            value={String(positions.filter(p => p.price != null).length)}
            subvalue={`${positions.length - positions.filter(p => p.price != null).length} inactivas`}
            icon={<Activity size={16} />}
            color="yellow"
          />
        </div>

        {/* Alerts with dismiss */}
        {visibleAlerts.length > 0 && (
          <div className="animate-fade-in space-y-2">
            {visibleAlerts.map((a) => (
              <div
                key={`alert-${a.ticker}`}
                className={cls(
                  'flex items-center gap-3 px-4 py-3 rounded-xl bg-[var(--red)]/5 border border-[var(--red)]/20 text-sm',
                  dismissingAlerts.has(a.ticker) && 'animate-fade-out'
                )}
              >
                <AlertTriangle size={16} className="text-[var(--red)] shrink-0" />
                <span className="font-medium">🔴 {a.ticker}</span>
                <span className="text-[var(--text-secondary)]">en stop —</span>
                <span className="tabular-nums">${a.price.toFixed(2)} (stop ${a.stop.toFixed(2)})</span>
                <button
                  onClick={() => dismissAlert(a.ticker)}
                  className="ml-auto p-1 rounded-md hover:bg-white/10 transition-colors shrink-0"
                  title="Descartar alerta"
                >
                  <X size={14} className="text-[var(--text-secondary)]" />
                </button>
              </div>
            ))}
          </div>
        )}

        {/* Signals (always shown if present) */}
        {signals.length > 0 && (
          <div className="animate-fade-in space-y-2">
            {signals.map((s) => (
              <div key={`signal-${s.ticker}-${s.type}`} className="flex items-center gap-3 px-4 py-3 rounded-xl bg-[var(--yellow)]/5 border border-[var(--yellow)]/20 text-sm">
                <Activity size={16} className="text-[var(--yellow)] shrink-0" />
                <span className="font-medium">Señal de {s.type}</span>
                <span className="tabular-nums">{s.ticker} — nivel ${s.level.toFixed(2)}</span>
                <span className="text-[var(--text-secondary)]">(actual ${s.current.toFixed(2)}, distancia {s.distance > 0 ? '+' : ''}{s.distance.toFixed(1)}%)</span>
              </div>
            ))}
          </div>
        )}

        {/* Tab Bar */}
        <TabBar tabs={TABS} active={tab} onChange={setTab} />

        {/* Tab Content */}
        <div className="animate-fade-in">
          {tab === 'portfolio' && (
            <div className="space-y-6">
              {/* Indices */}
              {indices.length > 0 && (
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  {indices.map((ix) => (
                    <IndexCard key={ix.ticker} ix={ix} />
                  ))}
                </div>
              )}

              {/* Portfolio Table */}
              <div className="bg-[var(--bg-card)] border border-[var(--border)] rounded-xl overflow-hidden">
                <div className="px-5 py-4 border-b border-[var(--border)]">
                  <h3 className="text-sm font-semibold">Posiciones Activas</h3>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-[var(--border)] text-[var(--text-secondary)] text-xs uppercase tracking-wider">
                        <th className="text-left py-3 px-3 font-medium">Ticker</th>
                        <th className="text-right py-3 px-3 font-medium">Qty</th>
                        <th className="text-right py-3 px-3 font-medium">Entry</th>
                        <th className="text-right py-3 px-3 font-medium">Precio</th>
                        <th className="text-right py-3 px-3 font-medium">Stop</th>
                        <th className="text-right py-3 px-3 font-medium">P&L $</th>
                        <th className="text-right py-3 px-3 font-medium">P&L %</th>
                      </tr>
                    </thead>
                    <tbody>
                      {positions.filter(p => p.price != null).map((p) => (
                        <PositionRow key={p.ticker} p={p} />
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Watchlist */}
              {watchlist.length > 0 && (
                <div className="bg-[var(--bg-card)] border border-[var(--border)] rounded-xl overflow-hidden">
                  <div className="px-5 py-4 border-b border-[var(--border)]">
                    <h3 className="text-sm font-semibold">Watchlist</h3>
                  </div>
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b border-[var(--border)] text-[var(--text-secondary)] text-xs uppercase tracking-wider">
                          <th className="text-left py-3 px-3 font-medium">Ticker</th>
                          <th className="text-right py-3 px-3 font-medium">Precio</th>
                          <th className="text-right py-3 px-3 font-medium">Cambio</th>
                        </tr>
                      </thead>
                      <tbody>
                        {watchlist.map((w) => (
                          <tr key={w.ticker} className="border-b border-[var(--border)] hover:bg-white/[0.02] transition-colors">
                            <td className="py-3 px-3 font-medium">{w.ticker}</td>
                            <td className="py-3 px-3 text-right">{usd(w.price)}</td>
                            <td className={cls('py-3 px-3 text-right', (w.change_pct ?? 0) >= 0 ? 'text-[var(--green)]' : 'text-[var(--red)]')}>
                              {w.change_pct != null ? `${w.change_pct >= 0 ? '+' : ''}${fmt(w.change_pct, 2)}%` : '—'}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          )}

          {tab === 'levels' && (
            <div className="space-y-6">
              {signals.length > 0 && (
                <div className="space-y-2">
                  {signals.map((s) => (
                    <div key={s.ticker} className="flex items-center gap-3 px-4 py-3 rounded-xl bg-[var(--yellow)]/5 border border-[var(--yellow)]/20 text-sm">
                      <Activity size={16} className="text-[var(--yellow)] shrink-0" />
                      <span className="font-medium">{s.type} {s.ticker}</span>
                      <span className="tabular-nums">nivel ${s.level.toFixed(2)}</span>
                      <span className="text-[var(--text-secondary)]">(distancia {s.distance > 0 ? '+' : ''}{s.distance.toFixed(1)}%)</span>
                    </div>
                  ))}
                </div>
              )}

              {/* Levels Table */}
              <div className="bg-[var(--bg-card)] border border-[var(--border)] rounded-xl overflow-hidden">
                <div className="px-5 py-4 border-b border-[var(--border)]">
                  <h3 className="text-sm font-semibold">Niveles Tácticos</h3>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-[var(--border)] text-[var(--text-secondary)] text-xs uppercase tracking-wider">
                        <th className="text-left py-3 px-3 font-medium">Ticker</th>
                        <th className="text-right py-3 px-3 font-medium">Precio</th>
                        <th className="text-right py-3 px-3 font-medium">Cambio</th>
                        <th className="text-right py-3 px-3 font-medium">Compra -5%</th>
                        <th className="text-right py-3 px-3 font-medium">Dist.</th>
                        <th className="text-right py-3 px-3 font-medium">Venta +5%</th>
                        <th className="text-right py-3 px-3 font-medium">Dist.</th>
                        <th className="text-right py-3 px-3 font-medium">Compra -10%</th>
                        <th className="text-right py-3 px-3 font-medium">Dist.</th>
                        <th className="text-right py-3 px-3 font-medium">Venta +10%</th>
                        <th className="text-right py-3 px-3 font-medium">Dist.</th>
                      </tr>
                    </thead>
                    <tbody>
                      {levels.map((r) => (
                        <tr key={r.ticker} className="border-b border-[var(--border)] hover:bg-white/[0.02] transition-colors">
                          <td className="py-3 px-3 font-medium">{r.ticker}</td>
                          <td className="py-3 px-3 text-right font-medium tabular-nums">{usd(r.price)}</td>
                          <td className={cls('py-3 px-3 text-right tabular-nums', r.change_pct >= 0 ? 'text-[var(--green)]' : 'text-[var(--red)]')}>
                            {r.change_pct >= 0 ? '+' : ''}{fmt(r.change_pct, 2)}%
                          </td>
                          {/* buy_5 */}
                          <td className="py-3 px-3 text-right text-[var(--green)] tabular-nums">{usd(r.buy_5)}</td>
                          <td className={cls('py-3 px-3 text-right tabular-nums', Math.abs(r.buy_5_dist) <= 2 ? 'text-[var(--yellow)]' : 'text-[var(--text-secondary)]')}>
                            {r.buy_5_dist > 0 ? '+' : ''}{fmt(r.buy_5_dist, 1)}%
                          </td>
                          {/* sell_5 */}
                          <td className="py-3 px-3 text-right text-[var(--red)] tabular-nums">{usd(r.sell_5)}</td>
                          <td className={cls('py-3 px-3 text-right tabular-nums', Math.abs(r.sell_5_dist) <= 2 ? 'text-[var(--yellow)]' : 'text-[var(--text-secondary)]')}>
                            {r.sell_5_dist > 0 ? '+' : ''}{fmt(r.sell_5_dist, 1)}%
                          </td>
                          {/* buy_10 */}
                          <td className="py-3 px-3 text-right text-[var(--green)] tabular-nums">{usd(r.buy_10)}</td>
                          <td className={cls('py-3 px-3 text-right tabular-nums', Math.abs(r.buy_10_dist) <= 2 ? 'text-[var(--yellow)]' : 'text-[var(--text-secondary)]')}>
                            {r.buy_10_dist > 0 ? '+' : ''}{fmt(r.buy_10_dist, 1)}%
                          </td>
                          {/* sell_10 */}
                          <td className="py-3 px-3 text-right text-[var(--red)] tabular-nums">{usd(r.sell_10)}</td>
                          <td className={cls('py-3 px-3 text-right tabular-nums', Math.abs(r.sell_10_dist) <= 2 ? 'text-[var(--yellow)]' : 'text-[var(--text-secondary)]')}>
                            {r.sell_10_dist > 0 ? '+' : ''}{fmt(r.sell_10_dist, 1)}%
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-[var(--border)] py-4 mt-12">
        <div className="max-w-7xl mx-auto px-4 lg:px-6 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-[var(--text-secondary)]">
          <div className="flex items-center gap-1.5">
            <span>Trading Dashboard v2 · Esteban</span>
            <span className="hidden sm:inline">·</span>
            <span className="hidden sm:inline text-[var(--text-secondary)]/70">Metodología <a href="https://joseluiscava.com" target="_blank" rel="noopener noreferrer" className="text-[var(--accent)] hover:underline">José Luis Cava</a></span>
          </div>
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-1">
              <span className={`inline-block w-1.5 h-1.5 rounded-full ${marketHours.isOpen ? 'bg-[var(--green)] animate-pulse' : 'bg-[var(--text-secondary)]'}`} />
              <span>{marketHours.isOpen ? 'Mercado abierto' : 'Mercado cerrado'}</span>
            </div>
            <span>{lastUpdate ? `Actualizado ${lastUpdate} COT` : 'Cargando...'}</span>
          </div>
        </div>
      </footer>
    </div>
  )
}
