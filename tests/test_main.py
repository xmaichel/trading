"""Tests para backend/main.py — FastAPI endpoints con TestClient."""

import sys
import os
from unittest.mock import patch, MagicMock
from typing import Any, Dict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

# Importar la app y los modelos
from main import app, DashboardData, Position, Totals, Alert, Signal, TacticalLevel
from main import WatchlistItem, IndexOverview

from fastapi.testclient import TestClient


# ── Mock data ─────────────────────────────────────────────────────────────────

MOCK_PRICES: Dict[str, dict] = {
    "QQQ":  {"symbol": "QQQ",  "price": 530.00, "prev_close": 525.00, "change": 5.00,  "change_pct": 0.95},
    "SPY":  {"symbol": "SPY",  "price": 740.00, "prev_close": 738.00, "change": 2.00,  "change_pct": 0.27},
    "EWY":  {"symbol": "EWY",  "price": 70.00,  "prev_close": 72.00,  "change": -2.00, "change_pct": -2.78},
    "IBIT": {"symbol": "IBIT", "price": 45.00,  "prev_close": 44.00,  "change": 1.00,  "change_pct": 2.27},
    "SMH":  {"symbol": "SMH",  "price": 225.00, "prev_close": 220.00, "change": 5.00,  "change_pct": 2.27},
    "SLV":  {"symbol": "SLV",  "price": 27.50,  "prev_close": 28.00,  "change": -0.50, "change_pct": -1.79},
    "GDX":  {"symbol": "GDX",  "price": 40.00,  "prev_close": 39.50,  "change": 0.50,  "change_pct": 1.27},
    "VOO":  {"symbol": "VOO",  "price": 545.00, "prev_close": 543.00, "change": 2.00,  "change_pct": 0.37},
    "XLE":  {"symbol": "XLE",  "price": 53.00,  "prev_close": 54.00,  "change": -1.00, "change_pct": -1.85},
    "FCX":  {"symbol": "FCX",  "price": 46.00,  "prev_close": 45.00,  "change": 1.00,  "change_pct": 2.22},
    "JETS": {"symbol": "JETS", "price": 60.00,  "prev_close": 61.00,  "change": -1.00, "change_pct": -1.64},
    # Watchlist
    "AVGO": {"symbol": "AVGO", "price": 180.00, "prev_close": 178.00, "change": 2.00,  "change_pct": 1.12},
    "NVDA": {"symbol": "NVDA", "price": 800.00, "prev_close": 790.00, "change": 10.00, "change_pct": 1.27},
    "MSFT": {"symbol": "MSFT", "price": 450.00, "prev_close": 448.00, "change": 2.00,  "change_pct": 0.45},
    "GOOGL": {"symbol": "GOOGL", "price": 175.00, "prev_close": 174.00, "change": 1.00, "change_pct": 0.57},
    "AAPL": {"symbol": "AAPL", "price": 220.00, "prev_close": 218.00, "change": 2.00,  "change_pct": 0.92},
    "AMZN": {"symbol": "AMZN", "price": 195.00, "prev_close": 193.00, "change": 2.00,  "change_pct": 1.04},
    "META": {"symbol": "META", "price": 550.00, "prev_close": 548.00, "change": 2.00,  "change_pct": 0.36},
    "XOM":  {"symbol": "XOM",  "price": 115.00, "prev_close": 114.00, "change": 1.00,  "change_pct": 0.88},
    "CVX":  {"symbol": "CVX",  "price": 160.00, "prev_close": 159.00, "change": 1.00,  "change_pct": 0.63},
    "JPM":  {"symbol": "JPM",  "price": 200.00, "prev_close": 198.00, "change": 2.00,  "change_pct": 1.01},
    "BAC":  {"symbol": "BAC",  "price": 38.00,  "prev_close": 37.50,  "change": 0.50,  "change_pct": 1.33},
    "XLF":  {"symbol": "XLF",  "price": 42.00,  "prev_close": 41.50,  "change": 0.50,  "change_pct": 1.20},
    "XLU":  {"symbol": "XLU",  "price": 75.00,  "prev_close": 74.50,  "change": 0.50,  "change_pct": 0.67},
    "XLI":  {"symbol": "XLI",  "price": 130.00, "prev_close": 129.00, "change": 1.00,  "change_pct": 0.78},
    "XLY":  {"symbol": "XLY",  "price": 185.00, "prev_close": 184.00, "change": 1.00,  "change_pct": 0.54},
    "XLP":  {"symbol": "XLP",  "price": 80.00,  "prev_close": 79.50,  "change": 0.50,  "change_pct": 0.63},
    # Indices
    "IWM":  {"symbol": "IWM",  "price": 210.00, "prev_close": 208.00, "change": 2.00,  "change_pct": 0.96},
    "DIA":  {"symbol": "DIA",  "price": 420.00, "prev_close": 418.00, "change": 2.00,  "change_pct": 0.48},
}


# ── TestClient fixture ────────────────────────────────────────────────────────

client = TestClient(app)


class TestHealthEndpoint:
    """Tests para GET /api/health."""

    def test_health_returns_ok(self):
        """health debe devolver {'status': 'ok'}."""
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestDashboardEndpoint:
    """Tests para GET /api/dashboard con mock del PortfolioEngine."""

    @patch("main.engine")
    def test_dashboard_structure(self, mock_engine):
        """dashboard debe devolver todas las secciones del DashboardData."""
        # Configurar el mock del engine
        mock_engine.refresh.return_value = None
        mock_engine.prices = MOCK_PRICES

        from modules.config import POSITIONS, WATCHLIST

        # Construir posiciones mock
        mock_positions = []
        for p in POSITIONS:
            ticker = p["ticker"]
            price_data = MOCK_PRICES.get(ticker)
            if price_data:
                price = price_data["price"]
                cost = p["qty"] * p["entry"]
                value = p["qty"] * price
                pl = round(value - cost, 2)
                pl_pct = round((pl / cost) * 100, 2) if cost else 0.0
                mock_positions.append({
                    **p,
                    "price": price,
                    "value": round(value, 2),
                    "pl": pl,
                    "pl_pct": pl_pct,
                })
            else:
                mock_positions.append({**p, "price": None, "value": None, "pl": None, "pl_pct": None})

        # Watchlist mock
        mock_watchlist = []
        for t in WATCHLIST:
            d = MOCK_PRICES.get(t)
            if d:
                mock_watchlist.append({
                    "ticker": t,
                    "price": d["price"],
                    "change_pct": d["change_pct"],
                    "prev_close": d["prev_close"],
                })

        # Alerts mock (XLE debería estar)
        mock_alerts = []
        for p in mock_positions:
            if p.get("stop") and p.get("price") and p["price"] <= p["stop"]:
                mock_alerts.append({
                    "ticker": p["ticker"],
                    "price": p["price"],
                    "stop": p["stop"],
                    "diff": round(p["price"] - p["stop"], 2),
                })

        mock_engine.positions = mock_positions
        mock_engine.watchlist = mock_watchlist

        # Mock totals
        cost = sum(p["qty"] * p["entry"] for p in POSITIONS)
        value = sum(p["value"] for p in mock_positions if p.get("value"))
        pl = round(value - cost, 2)
        pl_pct = round((pl / cost) * 100, 2) if cost else 0.0
        mock_engine.totals.return_value = {
            "invested": round(cost, 2),
            "value": round(value, 2),
            "pl": pl,
            "pl_pct": pl_pct,
        }
        mock_engine.alerts.return_value = mock_alerts

        response = client.get("/api/dashboard")
        assert response.status_code == 200, f"Error: {response.text}"

        data = response.json()
        # Verificar estructura general
        assert "totals" in data
        assert "positions" in data
        assert "alerts" in data
        assert "signals" in data
        assert "levels" in data
        assert "watchlist" in data
        assert "indices" in data
        assert "sentiment" in data

        # Verificar totals
        assert isinstance(data["totals"]["invested"], float)
        assert isinstance(data["totals"]["value"], float)
        assert isinstance(data["totals"]["pl"], float)
        assert isinstance(data["totals"]["pl_pct"], float)

        # Verificar positions
        assert len(data["positions"]) == len(POSITIONS)
        for pos in data["positions"]:
            assert "ticker" in pos
            assert "qty" in pos
            assert "entry" in pos
            assert "price" in pos

        # Verificar alerts
        xle_alert = next((a for a in data["alerts"] if a["ticker"] == "XLE"), None)
        assert xle_alert is not None, "XLE debe generar alerta (Bug #1 fix)"

        # Verificar signals y levels
        assert isinstance(data["signals"], list)
        assert isinstance(data["levels"], list)
        assert len(data["levels"]) > 0

        # Verificar watchlist
        assert len(data["watchlist"]) == len(WATCHLIST)

        # Verificar indices (deberían ser 5 con IWM + DIA incluidos - Bug #3)
        assert len(data["indices"]) == 5, (
            f"Bug #3: Se esperaban 5 indices, got {len(data['indices'])}: "
            f"{[i['ticker'] for i in data['indices']]}"
        )
        index_tickers = {i["ticker"] for i in data["indices"]}
        assert "IWM" in index_tickers, "IWM debería estar en indices (Bug #3)"
        assert "DIA" in index_tickers, "DIA debería estar en indices (Bug #3)"

        # Verificar sentiment
        assert isinstance(data["sentiment"], str)
        assert data["sentiment"] != "Sin datos"


class TestPositionsEndpoint:
    """Tests para GET /api/positions."""

    @patch("main.engine")
    def test_positions_endpoint(self, mock_engine):
        """positions debe devolver lista de posiciones."""
        mock_engine.refresh.return_value = None
        mock_engine.positions = [
            {"ticker": "QQQ", "qty": 5, "entry": 520.0, "type": "CORE+TÁCTICA",
             "stop": None, "price": 530.0, "value": 2650.0, "pl": 50.0, "pl_pct": 1.92},
        ]

        response = client.get("/api/positions")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1
        assert data[0]["ticker"] == "QQQ"
        assert data[0]["price"] == 530.0


class TestTotalsEndpoint:
    """Tests para GET /api/totals."""

    @patch("main.engine")
    def test_totals_endpoint(self, mock_engine):
        """totals debe devolver invested, value, pl, pl_pct."""
        mock_engine.refresh.return_value = None
        mock_engine.totals.return_value = {
            "invested": 10000.0,
            "value": 10500.0,
            "pl": 500.0,
            "pl_pct": 5.0,
        }

        response = client.get("/api/totals")
        assert response.status_code == 200
        data = response.json()
        assert data["invested"] == 10000.0
        assert data["value"] == 10500.0
        assert data["pl"] == 500.0
        assert data["pl_pct"] == 5.0


class TestSignalsEndpoint:
    """Tests para GET /api/signals."""

    @patch("main.engine")
    def test_signals_endpoint_structure(self, mock_engine):
        """signals debe devolver lista de señales."""
        mock_engine.refresh.return_value = None
        mock_engine.prices = MOCK_PRICES

        response = client.get("/api/signals")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

        # Si hay señales, verificar estructura
        for s in data:
            assert "ticker" in s
            assert "type" in s
            assert s["type"] in ("COMPRA", "VENTA")


class TestLevelsEndpoint:
    """Tests para GET /api/levels."""

    @patch("main.engine")
    def test_levels_endpoint(self, mock_engine):
        """levels debe devolver lista de niveles tácticos."""
        mock_engine.refresh.return_value = None
        mock_engine.prices = MOCK_PRICES

        response = client.get("/api/levels")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0
        for lvl in data:
            assert "ticker" in lvl
            assert "price" in lvl
            assert "buy_5" in lvl
            assert "sell_5" in lvl
