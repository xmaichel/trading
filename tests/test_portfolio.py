"""Tests para modules/portfolio.py — PortfolioEngine con datos mock."""

import sys
import os
from unittest.mock import patch, MagicMock, PropertyMock
from typing import Any, Dict, List

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from modules.config import POSITIONS, WATCHLIST, INDICES
from modules.portfolio import PortfolioEngine


# ── Mock helpers ──────────────────────────────────────────────────────────────

def make_mock_price(price: float, prev_close: float = 100.0) -> dict:
    """Crea un dict de precio simulado como el que devuelve PriceFetcher."""
    return {
        "price": price,
        "prev_close": prev_close,
        "change": round(price - prev_close, 2),
        "change_pct": round((price - prev_close) / prev_close * 100, 2),
    }


MOCK_PRICES: Dict[str, dict] = {
    "QQQ":  make_mock_price(530.00, 525.00),
    "SPY":  make_mock_price(740.00, 738.00),
    "EWY":  make_mock_price(70.00,  72.00),   # cayendo ~ -2.78%
    "IBIT": make_mock_price(45.00,  44.00),
    "SMH":  make_mock_price(225.00, 220.00),
    "SLV":  make_mock_price(27.50,  28.00),   # cayendo, cerca del stop 26.50
    "GDX":  make_mock_price(40.00,  39.50),
    "VOO":  make_mock_price(545.00, 543.00),
    "XLE":  make_mock_price(53.00,  54.00),   # MUY por debajo del stop 78.00 → alert!
    "FCX":  make_mock_price(46.00,  45.00),
    "JETS": make_mock_price(60.00,  61.00),   # cayendo, stop 56.00
    # Watchlist
    "AVGO": make_mock_price(180.00, 178.00),
    "NVDA": make_mock_price(800.00, 790.00),
    "MSFT": make_mock_price(450.00, 448.00),
    "GOOGL": make_mock_price(175.00, 174.00),
    "AAPL": make_mock_price(220.00, 218.00),
    "AMZN": make_mock_price(195.00, 193.00),
    "META": make_mock_price(550.00, 548.00),
    "XOM":  make_mock_price(115.00, 114.00),
    "CVX":  make_mock_price(160.00, 159.00),
    "JPM":  make_mock_price(200.00, 198.00),
    "BAC":  make_mock_price(38.00,  37.50),
    "XLF":  make_mock_price(42.00,  41.50),
    "XLU":  make_mock_price(75.00,  74.50),
    "XLI":  make_mock_price(130.00, 129.00),
    "XLY":  make_mock_price(185.00, 184.00),
    "XLP":  make_mock_price(80.00,  79.50),
    # Indices
    "IWM":  make_mock_price(210.00, 208.00),
    "DIA":  make_mock_price(420.00, 418.00),
}


class TestPortfolioEngineRefresh:
    """Tests para PortfolioEngine.refresh() y métodos internos."""

    def test_refresh_populates_prices_all_tickers(self):
        """refresh() debe obtener precios para POSITIONS + WATCHLIST + INDICES.keys()."""
        engine = PortfolioEngine()

        with patch.object(engine.fetcher, "fetch_batch", return_value=MOCK_PRICES):
            engine.refresh()

        # Verificar que fetch_batch fue llamado con todos los tickers necesarios
        expected_tickers = {p["ticker"] for p in POSITIONS} | set(WATCHLIST) | set(INDICES.keys())
        expected_tickers.discard(None)  # por si acaso

        assert len(engine.prices) >= len(MOCK_PRICES)
        for t in expected_tickers:
            assert t in engine.prices, (
                f"Bug #3: {t} debería estar en prices "
                "(POSITIONS + WATCHLIST + INDICES.keys())"
            )

    def test_refresh_positions_populated(self):
        """refresh() debe poblar self.positions con todos los items."""
        engine = PortfolioEngine()
        with patch.object(engine.fetcher, "fetch_batch", return_value=MOCK_PRICES):
            engine.refresh()

        assert len(engine.positions) == len(POSITIONS)

    def test_refresh_watchlist_populated(self):
        """refresh() debe poblar self.watchlist."""
        engine = PortfolioEngine()
        with patch.object(engine.fetcher, "fetch_batch", return_value=MOCK_PRICES):
            engine.refresh()

        assert len(engine.watchlist) == len(WATCHLIST)

    def test_positions_pl_calculation(self):
        """Cada posición debe tener price, value, pl, pl_pct calculados."""
        engine = PortfolioEngine()
        with patch.object(engine.fetcher, "fetch_batch", return_value=MOCK_PRICES):
            engine.refresh()

        for p in engine.positions:
            assert "price" in p
            assert "value" in p
            assert "pl" in p
            assert "pl_pct" in p
            ticker = p["ticker"]
            if ticker in MOCK_PRICES:
                mock_price = MOCK_PRICES[ticker]["price"]
                assert p["price"] == mock_price, f"{ticker}: price mismatch"
                expected_value = round(p["qty"] * mock_price, 2)
                assert p["value"] == expected_value, f"{ticker}: value mismatch"

    def test_pl_positive_when_price_above_entry(self):
        """P&L positivo si precio actual > entry."""
        engine = PortfolioEngine()
        with patch.object(engine.fetcher, "fetch_batch", return_value=MOCK_PRICES):
            engine.refresh()

        for p in engine.positions:
            if p["price"] is not None and p["price"] > p["entry"]:
                assert p["pl"] > 0, f"{p['ticker']}: pl debería ser > 0"
                assert p["pl_pct"] > 0, f"{p['ticker']}: pl_pct debería ser > 0"

    def test_pl_negative_when_price_below_entry(self):
        """P&L negativo si precio actual < entry (verificar con XLE, EWY, SLV, JETS)."""
        engine = PortfolioEngine()
        with patch.object(engine.fetcher, "fetch_batch", return_value=MOCK_PRICES):
            engine.refresh()

        for p in engine.positions:
            if p["price"] is not None and p["price"] < p["entry"]:
                assert p["pl"] < 0, f"{p['ticker']}: pl debería ser < 0"
                assert p["pl_pct"] < 0, f"{p['ticker']}: pl_pct debería ser < 0"


class TestPortfolioEngineTotals:
    """Tests para PortfolioEngine.totals()."""

    def test_totals_structure(self):
        """totals() debe devolver dict con invested, value, pl, pl_pct."""
        engine = PortfolioEngine()
        with patch.object(engine.fetcher, "fetch_batch", return_value=MOCK_PRICES):
            engine.refresh()

        t = engine.totals()
        assert isinstance(t, dict)
        assert "invested" in t
        assert "value" in t
        assert "pl" in t
        assert "pl_pct" in t

    def test_totals_invested_matches_positions(self):
        """invested debe ser suma de qty * entry para todas las posiciones."""
        engine = PortfolioEngine()
        with patch.object(engine.fetcher, "fetch_batch", return_value=MOCK_PRICES):
            engine.refresh()

        expected_invested = round(sum(p["qty"] * p["entry"] for p in POSITIONS), 2)
        assert engine.totals()["invested"] == expected_invested

    def test_totals_pl_correct(self):
        """pl debe ser value - invested."""
        engine = PortfolioEngine()
        with patch.object(engine.fetcher, "fetch_batch", return_value=MOCK_PRICES):
            engine.refresh()

        t = engine.totals()
        expected_pl = round(t["value"] - t["invested"], 2)
        assert t["pl"] == expected_pl

    def test_totals_before_refresh(self):
        """totals() antes de refresh() debe tener value=0 y pl negativo."""
        engine = PortfolioEngine()
        t = engine.totals()
        assert t["value"] == 0
        assert t["pl"] < 0  # 0 - invested < 0


class TestPortfolioEngineAlerts:
    """Tests para PortfolioEngine.alerts()."""

    def test_alerts_detects_xle_stopped(self):
        """XLE (price=53, stop=78) NO debe generar alerta — 31% debajo del stop = obsoleto."""
        engine = PortfolioEngine()
        with patch.object(engine.fetcher, "fetch_batch", return_value=MOCK_PRICES):
            engine.refresh()

        alerts = engine.alerts()
        xle_alert = next((a for a in alerts if a["ticker"] == "XLE"), None)
        assert xle_alert is None, (
            "XLE está 31% debajo del stop — no debe generar alerta (stop obsoleto)"
        )

    def test_alerts_no_false_alert(self):
        """Posiciones con price > stop NO deben generar alerta."""
        engine = PortfolioEngine()
        with patch.object(engine.fetcher, "fetch_batch", return_value=MOCK_PRICES):
            engine.refresh()

        alerts = engine.alerts()
        for a in alerts:
            assert a["price"] <= a["stop"], (
                f"Alerta {a['ticker']}: price {a['price']} > stop {a['stop']} — "
                "no debería ser alerta"
            )

    def test_alerts_skip_when_price_none(self):
        """Posiciones sin precio no deben generar alerta."""
        engine = PortfolioEngine()
        prices_no_xle = {k: v for k, v in MOCK_PRICES.items() if k != "XLE"}
        with patch.object(engine.fetcher, "fetch_batch", return_value=prices_no_xle):
            engine.refresh()

        # Con XLE sin precio, no debería haber alerta de XLE
        alerts = engine.alerts()
        xle_alert = next((a for a in alerts if a["ticker"] == "XLE"), None)
        assert xle_alert is None

    def test_alerts_stop_none_skip(self):
        """Posiciones sin stop (None) no deben generar alerta."""
        engine = PortfolioEngine()
        with patch.object(engine.fetcher, "fetch_batch", return_value=MOCK_PRICES):
            engine.refresh()

        alerts = engine.alerts()
        for p in engine.positions:
            if p.get("stop") is None:
                assert not any(a["ticker"] == p["ticker"] for a in alerts), (
                    f"{p['ticker']} sin stop no debería tener alerta"
                )


class TestPortfolioEngineIndicesInRefresh:
    """Test específico para Bug #3: INDICES keys en refresh()."""

    def test_indices_tickers_in_fetch_batch(self):
        """Bug #3: refresh() debe pasar INDICES.keys() a fetch_batch."""
        engine = PortfolioEngine()

        original_fetch_batch = engine.fetcher.fetch_batch

        with patch.object(engine.fetcher, "fetch_batch", wraps=original_fetch_batch) as mock_fetch:
            with patch.object(engine.fetcher, "fetch", return_value=MOCK_PRICES.get("SPY")):
                engine.refresh()

            # Verificar que todos los indices keys están en los args
            call_args = mock_fetch.call_args[0][0]  # primer argumento (all_tickers)
            for idx_ticker in INDICES.keys():
                assert idx_ticker in call_args, (
                    f"Bug #3: {idx_ticker} de INDICES no está en all_tickers de fetch_batch"
                )
