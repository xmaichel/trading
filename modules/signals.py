"""signals.py — Niveles tácticos de compra/venta."""

from typing import Dict, List
from modules.config import BUY_LEVELS, SELL_LEVELS, POSITIONS, INDICES


class TacticalSignals:
    """Calcula niveles tácticos para cada posición y emite señales."""

    def __init__(self, prices: dict):
        self.prices = prices

    def calc_levels(self) -> List[dict]:
        """Para cada ticker: precio actual, niveles de compra y venta."""
        rows = []
        for p in POSITIONS:
            t = p["ticker"]
            d = self.prices.get(t)
            if not d or d.get("price") is None:
                continue
            price = d["price"]
            levels = {
                "ticker": t,
                "price": price,
                "change_pct": d.get("change_pct", 0),
            }
            for mult in BUY_LEVELS:
                level = round(price * mult, 2)
                label = f"buy_{int(round((1-mult)*100))}"
                levels[label] = level
                levels[f"{label}_dist"] = round((level - price) / price * 100, 1)
            for mult in SELL_LEVELS:
                level = round(price * mult, 2)
                label = f"sell_{int(round((mult-1)*100))}"
                levels[label] = level
                levels[f"{label}_dist"] = round((level - price) / price * 100, 1)
            rows.append(levels)
        return sorted(rows, key=lambda x: x["ticker"])

    def signals(self) -> List[dict]:
        """Señales activas: tickers dentro del 2% de un nivel táctico."""
        active = []
        for r in self.calc_levels():
            for label in ["buy_5", "buy_10", "sell_5", "sell_10"]:
                dist = r.get(f"{label}_dist")
                if dist is not None and abs(dist) <= 2.0:
                    tipo = "COMPRA" if "buy" in label else "VENTA"
                    active.append({
                        "ticker": r["ticker"],
                        "type": tipo,
                        "level": r[label],
                        "current": r["price"],
                        "distance": dist,
                    })
        return active

    def indices_overview(self) -> List[dict]:
        """Resumen de índices principales."""
        rows = []
        for t, name in INDICES.items():
            d = self.prices.get(t)
            if d:
                rows.append({
                    "ticker": t,
                    "name": name,
                    "price": d["price"],
                    "change_pct": d["change_pct"],
                })
        return rows
