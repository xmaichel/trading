#!/usr/bin/env python3
"""
tracker.py — Portfolio Tracker para Esteban
Obtiene precios en vivo de Yahoo Finance y calcula P&L por posición.
Sin dependencias externas — usa urllib estándar.
"""
import json, os, sys
from urllib.request import Request, urlopen

# ── Portfolio config ──────────────────────────────────
POSITIONS = [
    {"ticker": "QQQ",  "qty": 5,   "entry": 520.00, "type": "CORE+TÁCTICA"},
    {"ticker": "SPY",  "qty": 2,   "entry": 735.00, "type": "CORE"},
    {"ticker": "EWY",  "qty": 1,   "entry": 186.44, "type": "TÁCTICA", "stop": 197.00},
    {"ticker": "IBIT", "qty": 84,  "entry": 40.51,  "type": "TÁCTICA", "stop": 34.00},
]
WATCHLIST = ["SMH", "SLV", "GDX", "VOO"]

C_GREEN = "\033[92m"
C_RED = "\033[91m"
C_YELLOW = "\033[93m"
C_CYAN = "\033[96m"
C_RESET = "\033[0m"
C_BOLD = "\033[1m"

# Cache para evitar llamadas repetidas
_price_cache = {}

def fetch_price(ticker):
    """Get current price from Yahoo Finance."""
    if ticker in _price_cache:
        return _price_cache[ticker]
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?range=1d&interval=1d"
    req = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
            meta = data["chart"]["result"][0]["meta"]
            result = {
                "price": meta.get("regularMarketPrice"),
                "prev_close": meta.get("chartPreviousClose"),
                "symbol": meta.get("symbol", ticker),
            }
            _price_cache[ticker] = result
            return result
    except Exception as e:
        result = {"price": None, "prev_close": None, "symbol": ticker}
        _price_cache[ticker] = result
        return result

def fmt(val, prefix="$"):
    if val is None:
        return "N/A"
    return f"{prefix}{val:.2f}"

def pnl_color(pl, text):
    if pl is None:
        return text
    if pl > 0:
        return f"{C_GREEN}{text}{C_RESET}"
    elif pl < 0:
        return f"{C_RED}{text}{C_RESET}"
    return text

def pnl_pct(current, entry):
    if not current or not entry or entry == 0:
        return None
    return (current - entry) / entry * 100

def main():
    now = os.popen('date +"%b %d %Y %H:%M"').read().strip()
    print(f"\n{C_BOLD}{'='*62}{C_RESET}")
    print(f"{C_BOLD}  📊 PORTFOLIO TRACKER — {C_CYAN}{now}{C_RESET}")
    print(f"{C_BOLD}{'='*62}{C_RESET}\n")

    total_cost = 0
    total_value = 0

    line = "{:<7} {:>4}  {:>8}  {:>8}  {:>8}  {:>9}  {:>7}  {}"
    print(line.format("Ticker", "Qty", "Entry", "Price", "Stop", "P&L $", "P&L%", "Type"))
    print("-" * 72)

    for p in POSITIONS:
        d = fetch_price(p["ticker"])
        price = d.get("price")
        cost = p["qty"] * p["entry"]
        val = p["qty"] * price if price else None
        pl = val - cost if val else None
        pl_p = pnl_pct(price, p["entry"])

        if cost: total_cost += cost
        if val: total_value += val

        e_str = fmt(p["entry"])
        pr_str = fmt(price) if price else f"{C_RED}N/A{C_RESET}"
        st_str = fmt(p.get("stop")) if p.get("stop") else "  --"
        pl_str = f"+${pl:.0f}" if pl and pl > 0 else (f"-${abs(pl):.0f}" if pl and pl < 0 else "$0")
        pl_str = pnl_color(pl, f"{pl_str:>9}")
        pp_str = f"+{pl_p:.1f}%" if pl_p and pl_p > 0 else (f"{pl_p:.1f}%" if pl_p and pl_p < 0 else "  0.0%")
        pp_str = pnl_color(pl_p, f"{pp_str:>7}")

        print(f"{p['ticker']:<7} {p['qty']:>4}  {e_str:>8}  {pr_str:>8}  {st_str:>8}  {pl_str}  {pp_str}  {p['type']}")

    # Totals
    print("-" * 72)
    t_pl = total_value - total_cost
    t_pp = t_pl / total_cost * 100 if total_cost else 0
    t_str = f"+${t_pl:.0f}" if t_pl > 0 else f"-${abs(t_pl):.0f}"
    t_ps = f"+{t_pp:.1f}%" if t_pp > 0 else f"{t_pp:.1f}%"
    t_str = pnl_color(t_pl, f"          {t_str:>9}  {t_ps:>7}")
    print(f"{'TOTAL':<7}{'':11}{'':10}{'':10}{t_str}")
    cash = 15781 - total_cost
    print(f"\n{C_BOLD}Invertido: ${total_cost:,.0f}  |  Valor: ${total_value:,.0f}  |  Efectivo: ~${cash:,.0f}{C_RESET}")

    # Watchlist
    print(f"\n{C_BOLD}{'─'*42}")
    print(f"  👀 SEGUIMIENTO")
    print(f"{'─'*42}{C_RESET}")
    for t in WATCHLIST:
        d = fetch_price(t)
        p = d.get("price")
        pc = d.get("prev_close")
        if p:
            chg = p - pc if pc else 0
            cs = f"{C_GREEN}+{chg:.2f}{C_RESET}" if chg > 0 else (f"{C_RED}{chg:.2f}{C_RESET}" if chg < 0 else "0.00")
            print(f"  {t:<6}  ${p:<8.2f}  {cs}")
        else:
            print(f"  {t:<6}  {C_RED}N/A{C_RESET}")

    # Alerts
    print(f"\n{C_BOLD}{'─'*42}")
    print(f"  ⚠️  ALERTAS")
    print(f"{'─'*42}{C_RESET}")
    alerts = False
    for p in POSITIONS:
        if not p.get("stop"): continue
        d = fetch_price(p["ticker"])
        price = d.get("price")
        if price and price <= p["stop"]:
            print(f"  {C_RED}🔴 {p['ticker']} tocó stop: ${price:.2f} ≤ ${p['stop']:.2f}{C_RESET}")
            alerts = True
    if not alerts:
        print(f"  ✅ Sin alertas activas")

    print(f"\n{C_BOLD}{'='*62}{C_RESET}")

if __name__ == "__main__":
    main()
