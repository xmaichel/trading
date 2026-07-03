# Cron Jobs — Trading Automation

Este documento centraliza todos los **cron jobs automáticos** relacionados con trading.

## Arquitectura del Pipeline

```
┌──────────────────────────────────────────────────────────┐
│                   trading (repo único)                     │
│                      ~/projects/trading/                    │
│                                                             │
│  CRON JOBS (7:30am-3pm COT)    │   WEB APP (24/7)          │
│                                 │                           │
│  daily_report.py ──────────────┼──→ data/prices.json       │
│  (no_agent cron)                │      ↓ (cache)           │
│       ↓                         │   Dashboard backend       │
│    Telegram                     │   /api/dashboard          │
│    (reporte texto)              │       ↓                   │
│                                 │   Next.js frontend        │
│  SLV tracker ───────────────────│   trading.ywzal8.         │
│  (agent cron)                   │   easypanel.host          │
│       ↓                         │                           │
│    Telegram                     │                           │
│                                 │                           │
│  Portfolio tracker ─────────────│                           │
│  (no_agent cron)                │                           │
│       ↓                         │                           │
│    Telegram + data/portfolio    │                           │
└──────────────────────────────────────────────────────────┘
```

## Cron Jobs Activos (Trading)

| Job | Script / Skill | Horario CO | Último | Entrega |
|-----|---------------|------------|--------|---------|
| **daily_report** | `scripts/daily_report.py` | Lun-Vie 7:30am | ✅ | Telegram + `data/prices.json` |
| **SLV tracking** | Agent (skill: trading-coach) | Lun-Vie 1:00pm | ✅ | Telegram |
| **Check táctico** | Agent (skill: trading-coach) | Lun-Vie 2:00pm | ✅ | Telegram |
| **Portfolio tracker** | `scripts/tracker.py` | Lun-Vie 3:00pm | ✅ | Telegram |
| **Dashboard update** | `scripts/update_data.py` | Cada 30min (7am-3pm) | ✅ | `data/prices.json` (local) |
| **Trading sync** | `sync.sh` | Lun-Vie 12:00pm | ✅ | GitHub push (local) |
| **Chase AI Watchdog** | `scripts/chase-ai-watchdog.py` | Lun semanal | ✅ | Telegram |

## Secuencia del Día

```
 7:30am ── daily_report.py ──→ Reporte Telegram + caché data/prices.json
12:00pm ── sync.sh ──→ Backup automático a GitHub
 1:00pm ── SLV tracking ──→ Análisis de plata
 2:00pm ── Check táctico ──→ Análisis de mercado (tarde)
 3:00pm ── Portfolio tracker ──→ Balances y P&L del día
```

## Scripts

| Script | Descripción |
|--------|-------------|
| `scripts/daily_report.py` | Reporte matutino: precios, top 5, setups, niveles tácticos + snapshot JSON |
| `scripts/update_data.py` | Actualiza `data/prices.json` para el dashboard |
| `scripts/tastytrade.py` | Conexión a Tastytrade API — posiciones y stops |
| `scripts/tracker.py` | Portfolio tracker diario (P&L, balances) |
| `scripts/journal.py` | Trading journal |
| `scripts/fetch-prices.py` | Utilidad de consulta rápida de precios |
| `scripts/launch_dashboard.py` | Lanza el dashboard Dash (local, puerto 8050) |

## Data Flow

```
daily_report.py (7:30am)
  ├── stdout → Telegram (reporte visible)
  └── data/prices.json → Dashboard (datos estructurados)

update_data.py (cada 30min)
  └── data/prices.json → Snapshots intradiarios (caché)

tracker.py (3pm)
  └── data/journal/ → Registro diario P&L
```

## Repositorio

**GitHub:** `github.com/xmaichel/trading`
**Deploy:** `trading.ywzal8.easypanel.host` (Easypanel / Docker)

## Cómo Agregar un Nuevo Cron

1. Crear script en `scripts/` del repo
2. Copiar a `~/.hermes/scripts/`:
   ```bash
   cp scripts/mi_script.py ~/.hermes/scripts/
   ```
3. Registrar cron:
   ```bash
   hermes cron create --name "Mi Job" --schedule "0 9 * * 1-5" \
     --script scripts/mi_script.py --no-agent --deliver origin
   ```
   O para jobs con razonamiento (agent-based):
   ```bash
   hermes cron create --name "Mi Job" --schedule "0 9 * * 1-5" \
     --skill trading-coach --prompt "Analiza X mercado"
   ```
4. Actualizar este archivo

## Historial de Cambios

| Fecha | Cambio |
|-------|--------|
| 2026-07-03 | Fusión de repos: trading-dashboard + trading-tools → un solo repo `trading` |
| 2026-07-02 | Fusión daily_levels.py + daily_setup.py → daily_report.py |
| 2026-06-XX | Creación inicial del sistema de crons |
