"""Trading Dashboard — FastAPI Backend
Endpoints REST que consumen los módulos Python existentes.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, List, Optional
from pydantic import BaseModel

from modules.portfolio import PortfolioEngine
from modules.signals import TacticalSignals
from modules.market import get_market_sentiment
# Import the ingest function
from ingest_tastytrade import ingest_all, get_latest_positions

app = FastAPI(title="Trading Dashboard API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://trading.ywzal8.easypanel.host",
        "http://localhost:3000",
        "http://localhost:8050",
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

engine = PortfolioEngine()

# ── Models ────────────────────────────────────────────────────────────────────

class Totals(BaseModel):
    invested: float
    value: float
    pl: float
    pl_pct: float

class Position(BaseModel):
    ticker: str
    qty: float
    entry: float
    type: str
    stop: Optional[float] = None
    price: Optional[float] = None
    value: Optional[float] = None
    pl: Optional[float] = None
    pl_pct: Optional[float] = None

class Alert(BaseModel):
    ticker: str
    price: float
    stop: float
    diff: float

class Signal(BaseModel):
    ticker: str
    type: str
    level: float
    current: float
    distance: float

class TacticalLevel(BaseModel):
    ticker: str
    price: float
    change_pct: float
    buy_5: float = 0
    buy_5_dist: float = 0
    buy_10: float = 0
    buy_10_dist: float = 0
    sell_5: float = 0
    sell_5_dist: float = 0
    sell_10: float = 0
    sell_10_dist: float = 0

class WatchlistItem(BaseModel):
    ticker: str
    price: Optional[float] = None
    change_pct: Optional[float] = None
    prev_close: Optional[float] = None

class IndexOverview(BaseModel):
    ticker: str
    name: str
    price: Optional[float] = None
    change_pct: Optional[float] = None

class DashboardData(BaseModel):
    totals: Totals
    positions: List[Position]
    alerts: List[Alert]
    signals: List[Signal]
    levels: List[TacticalLevel]
    watchlist: List[WatchlistItem]
    indices: List[IndexOverview]
    sentiment: str

class IngestResponse(BaseModel):
    success: bool
    message: str
    results: Dict

# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    return {"status": "ok"}

@app.post("/api/ingest-tastytrade", response_model=IngestResponse)
def ingest_tastytrade(background_tasks: BackgroundTasks):
    """Procesa los 3 archivos CSV de Tastytrade y los marca como procesados."""
    try:
        results = ingest_all()
        return IngestResponse(
            success=True,
            message="Ingesta completada correctamente",
            results=results
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error en ingesta: {str(e)}")

@app.get("/api/dashboard", response_model=DashboardData)
def get_dashboard():
    engine.refresh()
    signals_engine = TacticalSignals(engine.prices)

    return DashboardData(
        totals=Totals(**engine.totals()),
        positions=[Position(**p) for p in engine.positions],
        alerts=[Alert(**a) for a in engine.alerts()],
        signals=[Signal(**s) for s in signals_engine.signals()],
        levels=[TacticalLevel(**r) for r in signals_engine.calc_levels()],
        watchlist=[WatchlistItem(**w) for w in engine.watchlist],
        indices=[IndexOverview(**i) for i in signals_engine.indices_overview()],
        sentiment=get_market_sentiment(engine.prices),
    )

@app.get("/api/positions", response_model=List[Position])
def get_positions():
    engine.refresh()
    return [Position(**p) for p in engine.positions]

@app.get("/api/totals", response_model=Totals)
def get_totals():
    engine.refresh()
    return Totals(**engine.totals())

@app.get("/api/signals", response_model=List[Signal])
def get_signals():
    engine.refresh()
    signals_engine = TacticalSignals(engine.prices)
    return [Signal(**s) for s in signals_engine.signals()]

@app.get("/api/levels", response_model=List[TacticalLevel])
def get_levels():
    engine.refresh()
    signals_engine = TacticalSignals(engine.prices)
    return [TacticalLevel(**r) for r in signals_engine.calc_levels()]
