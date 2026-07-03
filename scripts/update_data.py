#!/usr/bin/env python3
"""
update_data.py — Refresca datos del dashboard (no_agent cron).
Wrapper ligero que usa daily_report.py para obtener precios y
guardar data/prices.json (lectura rápida para el dashboard sin red).
Reemplaza el fetch directo para evitar duplicación de lógica.
"""
import sys
import os
from pathlib import Path

# Importar lógica de daily_report (evita duplicar fetch)
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

# Reusar los tickers del dashboard
from modules.market import PriceFetcher
from modules.config import POSITIONS, WATCHLIST, INDICES

DATA_DIR = SCRIPT_DIR.parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

all_tickers = list({p["ticker"] for p in POSITIONS}) + WATCHLIST + list(INDICES.keys())

# Usar PriceFetcher del dashboard (misma lógica que daily_report)
fetcher = PriceFetcher()
prices = fetcher.fetch_batch(all_tickers)

out = DATA_DIR / "prices.json"
import json
out.write_text(json.dumps(prices, indent=2))

print(f"✅ {len(prices)} precios actualizados → {out}")
for t, d in list(prices.items())[:5]:
    print(f"   {t}: ${d['price']:.2f} ({d['change_pct']:+.2f}%)")
if len(prices) > 5:
    print(f"   ... y {len(prices)-5} más")
