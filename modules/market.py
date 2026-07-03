"""market.py — Precios en vivo desde Yahoo Finance."""

import json
import urllib.request
from datetime import datetime
from typing import Optional, Dict, List


class PriceFetcher:
    """Obtiene precios desde Yahoo Finance sin dependencias externas."""

    BASE_URL = "https://query1.finance.yahoo.com/v8/finance/chart"
    HEADERS = {"User-Agent": "Mozilla/5.0"}

    def fetch(self, ticker: str) -> Optional[dict]:
        """Devuelve {symbol, price, prev_close, change, change_pct} o None."""
        url = f"{self.BASE_URL}/{ticker}?interval=1d&range=5d"
        req = urllib.request.Request(url, headers=self.HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                data = json.loads(r.read().decode())
                meta = data["chart"]["result"][0]["meta"]
                price = meta.get("regularMarketPrice")
                prev = meta.get("chartPreviousClose")
                if price and prev:
                    return {
                        "symbol": ticker,
                        "price": round(price, 2),
                        "prev_close": round(prev, 2),
                        "change": round(price - prev, 2),
                        "change_pct": round((price - prev) / prev * 100, 2),
                    }
                return None
        except Exception:
            return None

    def fetch_batch(self, tickers: List[str]) -> Dict[str, dict]:
        """Devuelve dict {ticker: data} para todos los tickers."""
        results = {}
        for t in tickers:
            d = self.fetch(t)
            if d:
                results[t] = d
        return results


def get_market_sentiment(prices: dict) -> str:
    """Resumen breve del sentimiento del mercado."""
    if not prices:
        return "Sin datos"
    changes = [v["change_pct"] for v in prices.values() if v.get("change_pct")]
    if not changes:
        return "Sin datos"
    avg = sum(changes) / len(changes)
    up = sum(1 for c in changes if c > 0)
    down = sum(1 for c in changes if c < 0)
    if avg > 0.5:
        direction = "🟢 Positivo"
    elif avg < -0.5:
        direction = "🔴 Negativo"
    else:
        direction = "🟡 Mixto"
    return f"{direction} ({up}↑/{down}↓, media {avg:+.2f}%)"
