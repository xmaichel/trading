"""portfolio.py — Estado del portafolio: posiciones + P&L en vivo."""

from typing import Dict, List, Optional
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.market import PriceFetcher
from modules.config import WATCHLIST, INDICES
from backend.ingest_tastytrade import get_latest_positions


class PortfolioEngine:
    """Calcula estado actual del portafolio desde posiciones fijas + Yahoo Finance."""

    def __init__(self):
        self.fetcher = PriceFetcher()
        self.prices: dict = {}
        self.positions: List[dict] = []
        self.watchlist: List[dict] = []

    def refresh(self):
        """Refresca todos los precios y recalcula el portafolio."""
        # Obtener posiciones desde CSV ingeridos
        csv_positions = get_latest_positions()
        
        # Si no hay CSV, usar posiciones hardcodeadas como fallback
        if csv_positions:
            # Usar tickers del CSV
            all_tickers = list({p["ticker"] for p in csv_positions}) + WATCHLIST + list(INDICES.keys())
        else:
            # Fallback a config.py
            from modules.config import POSITIONS
            all_tickers = list({p["ticker"] for p in POSITIONS}) + WATCHLIST + list(INDICES.keys())
        
        self.prices = self.fetcher.fetch_batch(all_tickers)
        self.positions = self._calc_positions(csv_positions)
        self.watchlist = self._calc_watchlist()

    def _calc_positions(self, csv_positions: List[dict]) -> List[dict]:
        """Calcula cada posición con precio vivo y P&L."""
        result = []
        
        # Si hay posiciones del CSV, usar esas
        if csv_positions:
            for p in csv_positions:
                t = p["ticker"]
                price_data = self.prices.get(t)
                if not price_data or price_data.get("price") is None:
                    result.append({**p, "price": None, "value": None, "pl": None, "pl_pct": None})
                    continue
                price = price_data["price"]
                qty = p["qty"]
                entry = p["entry"]
                cost = qty * entry
                value = qty * price
                pl = round(value - cost, 2)
                pl_pct = round((pl / cost) * 100, 2) if cost else 0.0
                result.append({
                    **p,
                    "price": price,
                    "value": round(value, 2),
                    "pl": pl,
                    "pl_pct": pl_pct,
                })
        else:
            # Fallback a config.py hardcodeado
            from modules.config import POSITIONS
            for p in POSITIONS:
                t = p["ticker"]
                price_data = self.prices.get(t)
                if not price_data or price_data.get("price") is None:
                    result.append({**p, "price": None, "value": None, "pl": None, "pl_pct": None})
                    continue
                price = price_data["price"]
                cost = p["qty"] * p["entry"]
                value = p["qty"] * price
                pl = round(value - cost, 2)
                pl_pct = round((pl / cost) * 100, 2) if cost else 0.0
                result.append({
                    **p,
                    "price": price,
                    "value": round(value, 2),
                    "pl": pl,
                    "pl_pct": pl_pct,
                })
        return result

    def _calc_watchlist(self) -> List[dict]:
        """Calcula watchlist con precios y cambios."""
        result = []
        for t in WATCHLIST:
            d = self.prices.get(t)
            if d:
                result.append({
                    "ticker": t,
                    "price": d["price"],
                    "change_pct": d["change_pct"],
                    "prev_close": d["prev_close"],
                })
        return result

    def totals(self) -> dict:
        """Resumen: invertido, valor, P&L, drawdown."""
        cost = sum(p["qty"] * p["entry"] for p in self.positions)
        value = sum(p["value"] for p in self.positions if p.get("value"))
        pl = round(value - cost, 2)
        pl_pct = round((pl / cost) * 100, 2) if cost else 0.0
        return {
            "invested": round(cost, 2),
            "value": round(value, 2),
            "pl": pl,
            "pl_pct": pl_pct,
        }

    def alerts(self) -> List[dict]:
        """Alertas: posiciones donde el precio rompió el stop recientemente.
        Criterio: stop < entry (protección real) y el precio está a ±10% del stop.
        Si el precio está 10%+ por debajo del stop, el trade ya se debió cerrar hace
        mucho — no sirve como alerta nueva, solo como ruido.
        """
        alerts = []
        for p in self.positions:
            stop = p.get("stop")
            price = p.get("price")
            entry = p.get("entry")
            if stop and price and entry and stop < entry and price <= stop:
                # Solo alertar si el precio está dentro del 10% debajo del stop
                # (rompió recientemente). Mucho más abajo = stop obsoleto.
                if price >= stop * 0.90:
                    alerts.append({
                        "ticker": p["ticker"],
                        "price": p["price"],
                        "stop": p["stop"],
                        "diff": round(p["price"] - p["stop"], 2),
                    })
        return alerts