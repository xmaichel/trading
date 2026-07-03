# 📊 Trading Dashboard

Dashboard de trading personal + scripts de automatización para **Tastytrade**.
Un solo proyecto que combina el dashboard web (Next.js + FastAPI + Docker) 
con los cron jobs de análisis diario.

> 🌐 **Publicado:** [trading.ywzal8.easypanel.host](https://trading.ywzal8.easypanel.host)
> 
> 📦 **GitHub:** [github.com/xmaichel/trading](https://github.com/xmaichel/trading)

---

## 📋 Estructura del Proyecto

```
trading/
├── frontend/                  ← Next.js 15 App (page.tsx, layout.tsx)
│   ├── app/
│   ├── Dockerfile
│   └── ...
├── backend/                   ← FastAPI REST API
│   ├── main.py                ← Endpoints /api/dashboard, /api/levels, etc.
│   ├── ingest_tastytrade.py   ← Ingesta de CSV de Tastytrade
│   └── ...
├── modules/                   ← Módulos Python compartidos
│   ├── config.py              ← Portfolio, watchlist, índices
│   ├── portfolio.py           ← P&L en vivo desde Yahoo Finance
│   ├── signals.py             ← Niveles tácticos ±5%, ±10%
│   └── market.py              ← PriceFetcher (Yahoo Finance)
├── scripts/                   ← Cron jobs de automatización
│   ├── daily_report.py        ← Reporte diario (data + Telegram)
│   ├── tastytrade.py          ← API Tastytrade
│   ├── tracker.py             ← Portfolio tracker diario
│   ├── journal.py             ← Trading journal
│   ├── fetch-prices.py        ← Utilidad de precios
│   ├── update_data.py         ← Actualiza data/prices.json (caché)
│   └── launch_dashboard.py    ← Lanza dashboard Dash local
├── data/                      ← Datos persistentes
│   ├── prices.json            ← Snapshot de precios (caché para dashboard)
│   └── journal/               ← Trading journal entries
├── docs/
│   ├── CRON.md                ← Documentación de cron jobs
│   └── strategies/            ← Notas de estrategia
├── config/
│   └── .env                   ← Credenciales (NO versionado)
├── docker-compose.yml         ← Deploy en Easypanel (Traefik + TLS)
├── Dockerfile*                ← Imágenes Docker
├── Makefile
├── sync.sh
└── README.md
```

## 🎯 Componentes

### Web App (trading.ywzal8.easypanel.host)

| Componente | Tecnología | Puerto |
|-----------|-----------|--------|
| Frontend | Next.js 15 / React 19 / Tailwind 4 / Recharts | 3000 |
| Backend API | FastAPI (Python 3.11) / Uvicorn | 8000 |
| Dash App (local) | Plotly Dash | 8050 |

**4 Tabs:**
- **Portfolio** — Posiciones, P&L en vivo, alertas de stop
- **Niveles Tácticos** — Compra/Venta al ±5% y ±10%
- **Journal** — Bitácora de operaciones
- **AI Analysis** — Análisis por IA del portafolio

### Cron Jobs Automáticos

| Horario CO | Script | Qué hace |
|-----------|--------|----------|
| **7:30am** | `scripts/daily_report.py` | Reporte diario → Telegram + `data/prices.json` |
| **12:00pm** | `sync.sh` | Backup a GitHub |
| **1:00pm** | Agent (SLV tracking) | Análisis de plata |
| **2:00pm** | Agent (check táctico) | Análisis de mercado |
| **3:00pm** | `scripts/tracker.py` | Portfolio tracker (P&L) |

### Portfolio Actual (Jul 2026)

SLV, SPY, QQQ, SMH, IBIT, GDX, EWY, XLE, JETS — Estrategia Core+Táctica.

## 🚀 Deseables

- [ ] Leer `data/prices.json` como fuente primaria en el dashboard backend (evitar fetch duplicado)
- [ ] Dashboard web con Flask para mostrar datos en tiempo real
- [ ] Alertas por SMS/WhatsApp cuando un ticker cruce nivel táctico
- [ ] Backtesting de señales de setup (Pullback/Oversold accuracy)
- [ ] Integración Google Sheets para el trading journal
- [ ] Gráfico semanal de P&L acumulado
- [ ] Notificaciones push vía Telegram inline buttons

## Stack Tecnológico

| Capa | Tecnología |
|------|-----------|
| Frontend | Next.js 15, React 19, TypeScript, Tailwind 4, Recharts |
| Backend | FastAPI, Python 3.11, Uvicorn |
| Deploy | Docker Compose, Easypanel, Traefik (TLS) |
| Datos | Yahoo Finance API, Tastytrade API |
| Automación | Hermes Agent cron jobs (no_agent + agent-based) |
