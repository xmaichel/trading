"""Config — Portfolio holdings y configuración del dashboard."""

# ── Portfolio (desde Tastytrade CSV + tracker.py) ───────────────────────────
POSITIONS = [
    {"ticker": "QQQ",  "qty": 5,   "entry": 520.00, "type": "CORE+TÁCTICA", "stop": None},
    {"ticker": "SPY",  "qty": 2,   "entry": 735.00, "type": "CORE",         "stop": None},
    {"ticker": "EWY",  "qty": 1,   "entry": 186.44, "type": "TÁCTICA",      "stop": 197.00},
    {"ticker": "IBIT", "qty": 84,  "entry": 40.51,  "type": "TÁCTICA",      "stop": 34.00},
    {"ticker": "SMH",  "qty": 3,   "entry": 210.00, "type": "CORE+TÁCTICA", "stop": None},
    {"ticker": "SLV",  "qty": 100, "entry": 28.00,  "type": "TÁCTICA",      "stop": 26.50},
    {"ticker": "GDX",  "qty": 50,  "entry": 38.50,  "type": "TÁCTICA",      "stop": 35.00},
    {"ticker": "VOO",  "qty": 4,   "entry": 541.50, "type": "CORE",         "stop": None},
    {"ticker": "XLE",  "qty": 20,  "entry": 87.00, "type": "TÁCTICA",      "stop": 78.00},
    {"ticker": "FCX",  "qty": 30,  "entry": 44.50, "type": "TÁCTICA",      "stop": 40.00},
    {"ticker": "JETS", "qty": 50,  "entry": 62.00, "type": "TÁCTICA",      "stop": 56.00},
]

# Watchlist para seguimiento
WATCHLIST = ["AVGO", "NVDA", "MSFT", "GOOGL", "AAPL", "AMZN", "META",
             "XOM", "CVX", "JPM", "BAC", "XLF", "XLU", "XLI", "XLY", "XLP"]

# Tickers de índice para el panel general
INDICES = {
    "SPY": "SPY · S&P 500 ETF",
    "QQQ": "QQQ · Nasdaq 100 ETF",
    "IWM": "IWM · Russell 2000",
    "DIA": "DIA · Dow Jones",
    "VOO": "VOO · S&P 500",
}

# Niveles tácticos (%)
BUY_LEVELS = [0.95, 0.90]     # -5%, -10%
SELL_LEVELS = [1.05, 1.10]    # +5%, +10%

# CSV export de Tastytrade (más reciente)
TASTYTRADE_CSV = "/root/obsidian-vault/002-FINANZAS/Trading/positions/"
