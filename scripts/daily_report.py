#!/usr/bin/env python3
"""
daily_report.py — Reporte diario completo de trading
Fusión de daily_levels.py + daily_setup.py
Corre como no_agent cron, entrega texto directo.

Output: stdout (para cron) + data/prices.json (para dashboard)"""
"""

import json
import urllib.request
import os
import time
from datetime import datetime

# ── Configuración ──────────────────────────────────────────────
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNAPSHOT_PATH = os.path.join(PROJECT_DIR, "data", "prices.json")

ALL_TICKERS = [
    # Index ETFs
    "SPY", "QQQ", "IWM", "DIA", "VOO",
    # Tech
    "SMH", "AVGO", "NVDA", "QCOM", "MU", "INTC", "MSFT", "GOOGL",
    "AAPL", "FTNT", "AMZN", "SNOW",
    # Crypto
    "RIOT", "IBIT",
    # Metals/Mining
    "GDX", "SLV", "UGL", "URA", "TAN", "FCX",
    # Energy
    "XLE", "XOM",
    # Emerging
    "EEM", "EWY", "EWZ", "FXI",
    # Financial
    "XLF", "SOFI", "NU",
    # Consumer
    "XLY", "KO", "MCD", "HSY", "F",
    # Others
    "JNJ", "XLU", "IGV", "HLIT", "MAGS", "GDL", "XYZ", "SPMO", "TIGO", "AAL", "JETS",
]

def fetch_yahoo(ticker):
    """Obtiene datos de Yahoo Finance para un ticker"""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?interval=1d&range=1mo"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read())
            result = data["chart"]["result"][0]
            meta = result["meta"]
            quotes = result.get("indicators", {}).get("quote", [{}])[0]
            closes = [c for c in quotes.get("close", []) if c is not None]
            adjcloses = result.get("indicators", {}).get("adjclose", [{}])[0].get("adjclose", [])
            if not adjcloses:
                adjcloses = closes

            return {
                "ticker": ticker,
                "price": meta.get("regularMarketPrice", 0),
                "prev_close": meta.get("chartPreviousClose", 0),
                "closes": closes,
                "adjcloses": adjcloses,
            }
    except Exception:
        return None


def calc_rsi(prices):
    """Calcula RSI (Relative Strength Index) a 14 períodos"""
    if not prices or len(prices) < 15:
        return None
    gains = losses = 0
    for i in range(1, len(prices)):
        d = prices[i] - prices[i-1]
        if d > 0:
            gains += d
        else:
            losses -= d
    avg_gain = gains / (len(prices) - 1)
    avg_loss = losses / (len(prices) - 1)
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return round(100 - (100 / (1 + rs)), 1)


def classify_setup(data):
    """Clasifica un ticker según setup: Pullback, Oversold, Breakout, Lateral"""
    price = data["price"]
    closes = data.get("closes", [])
    if not closes:
        return "⚪ Lateral", 0

    high_20d = max(closes)
    low_20d = min(closes)
    from_high = (price / high_20d - 1) * 100
    from_low = (price / low_20d - 1) * 100
    rsi = calc_rsi(closes)

    is_pullback = -8 <= from_high <= -2
    is_oversold = rsi is not None and rsi < 35
    is_breaking = 1 <= from_low <= 6

    if is_pullback:
        return "🟢 Pullback", 3
    elif is_oversold:
        return "🟡 Oversold", 2
    elif is_breaking:
        return "🔵 Breakout", 2
    elif from_high < -10:
        return "🔴 Caída", 1
    else:
        return "⚪ Lateral", 0


def format_tactical_levels(data):
    """Genera niveles tácticos ±5% y ±10%"""
    p = data["price"]
    return {
        "buy_5": round(p * 0.95, 2),
        "buy_10": round(p * 0.90, 2),
        "sell_5": round(p * 1.05, 2),
        "sell_10": round(p * 1.10, 2),
    }


def main():
    print(f"📊 **Reporte Diario — {datetime.now().strftime('%A %d %b %Y')}**")
    print("=" * 55)
    print()

    # ── Fase 1: Obtener precios ──
    results = []
    for i, t in enumerate(ALL_TICKERS):
        data = fetch_yahoo(t)
        if data and data["price"]:
            chg = ((data["price"] - data["prev_close"]) / data["prev_close"]) * 100 if data["prev_close"] else 0
            setup_signal, setup_score = classify_setup(data)
            levels = format_tactical_levels(data)

            results.append({
                "ticker": t,
                "price": round(data["price"], 2),
                "prev_close": round(data["prev_close"], 2),
                "change_pct": round(chg, 2),
                "high_20d": round(max(data.get("closes", [data["price"]])), 2),
                "low_20d": round(min(data.get("closes", [data["price"]])), 2),
                "rsi": calc_rsi(data.get("closes", [])),
                "from_high": round((data["price"] / max(data.get("closes", [data["price"]])) - 1) * 100, 2),
                "signal": setup_signal,
                "score": setup_score,
                **levels,
            })
        time.sleep(0.15)  # Rate limiting

    if not results:
        print("❌ No se pudieron obtener precios. ¿Conexión a internet?")
        return

    # Ordenar por cambio %
    sorted_results = sorted(results, key=lambda x: x["change_pct"], reverse=True)

    # ── Fase 2: Imprimir Top 5 ──
    print("📈 **TOP 5 GANANCIAS**")
    for r in sorted_results[:5]:
        emoji = "🟢" if r["change_pct"] > 0 else "🔴"
        print(f"  {emoji} {r['ticker']:6s} | ${r['price']:<8.2f} | {r['change_pct']:+.2f}%")

    print()
    print("📉 **TOP 5 PÉRDIDAS**")
    for r in sorted_results[-5:]:
        emoji = "🟢" if r["change_pct"] > 0 else "🔴"
        print(f"  {emoji} {r['ticker']:6s} | ${r['price']:<8.2f} | {r['change_pct']:+.2f}%")

    # ── Fase 3: Mejores Setups ──
    print()
    print("=" * 55)
    print("🎯 **SETUPS DEL DÍA**")
    print("=" * 55)

    top_setups = [r for r in results if r["score"] >= 2]
    top_setups.sort(key=lambda x: x["score"], reverse=True)

    if top_setups:
        for s in top_setups[:3]:
            print(f"\n{s['signal']} **{s['ticker']}** — ${s['price']:.2f} ({s['change_pct']:+.2f}%)")
            if s['rsi']:
                print(f"   RSI: {s['rsi']} | Desde máx: {s['from_high']:+.1f}%")
            print(f"   Stop: ${s['buy_5']:.2f} | Target: ${s['sell_5']:.2f}")

        # Mejor setup → sugerencia detallada
        best = top_setups[0]
        entry = best["price"]
        stop = entry * 0.955 if "Pullback" in best["signal"] else entry * 0.94
        tp = entry * 1.06 if "Pullback" in best["signal"] else entry * 1.07
        print(f"\n🏆 **Setup destacado: {best['ticker']}**")
        print(f"   Entry: ${entry:.2f} | Stop: ${stop:.2f} | TP: ${tp:.2f}")
        print(f"   R:R 1:{((tp-entry)/(entry-stop)):.1f}")
    else:
        print("\n⚪ Sin setups destacados hoy. Mercado lateral.")

    # ── Fase 4: Niveles tácticos completos (tabla compacta) ──
    print()
    print("=" * 55)
    print("🎯 **NIVELES TÁCTICOS**")
    print("=" * 55)
    for r in sorted(results, key=lambda x: x["ticker"]):
        emoji = "🟢" if r["change_pct"] > 0 else "🔴"
        print(f"{emoji} {r['ticker']:5s} | ${r['price']:<7.2f} | "
              f"${r['buy_5']:<8.2f} / ${r['sell_5']:<8.2f}")

    # ── Fase 5: Resumen de mercado ──
    print()
    print("=" * 55)
    print("🌎 **MERCADO**")
    print("=" * 55)
    for idx in ["SPY", "QQQ", "IWM", "VOO"]:
        r = next((x for x in results if x["ticker"] == idx), None)
        if r:
            print(f"  {idx:4s} ${r['price']:.2f} ({r['change_pct']:+.2f}%)")

    # ── Fase 6: Guardar snapshot JSON ──
    try:
        os.makedirs(os.path.dirname(SNAPSHOT_PATH), exist_ok=True)
        snapshot = {
            "date": datetime.now().isoformat(),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M COT"),
            "total_tickers": len(results),
            "best_setup": top_setups[0]["ticker"] if top_setups else None,
            "tickers": results,
        }
        with open(SNAPSHOT_PATH, "w") as f:
            json.dump(snapshot, f, indent=2)
    except Exception:
        pass  # No crítico

    print()
    print("---")
    print(f"🤖 daily_report.py | {datetime.now().strftime('%H:%M COT')}")


if __name__ == "__main__":
    main()
