#!/usr/bin/env python3
"""
journal.py — Trading Journal para Esteban
Broker: Tastytrade | Formato: JSON + CSV + Markdown

Lleva registro de cada operación (compra/venta), calcula P&L automático,
y exporta reportes para redes sociales.

Directorio: ~/.hermes/scripts/tastytrade/journal/
"""
import json
import os
import sys
import csv
import datetime
import shutil

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
JOURNAL_DIR = os.path.join(SCRIPT_DIR, "journal")
TRADES_FILE = os.path.join(JOURNAL_DIR, "trades.json")
SUMMARY_FILE = os.path.join(JOURNAL_DIR, "resumen-operaciones.csv")
EXPORT_DIR = os.path.join(JOURNAL_DIR, "exports")

# ── Inicialización ──────────────────────────────────────────────────────────

def init_journal():
    """Crear directorio y archivos si no existen."""
    os.makedirs(JOURNAL_DIR, exist_ok=True)
    os.makedirs(EXPORT_DIR, exist_ok=True)
    if not os.path.isfile(TRADES_FILE):
        with open(TRADES_FILE, "w") as f:
            json.dump([], f)
    # .gitkeep para mantener estructura
    for d in [JOURNAL_DIR, EXPORT_DIR]:
        gitkeep = os.path.join(d, ".gitkeep")
        if not os.path.isfile(gitkeep):
            with open(gitkeep, "w") as f:
                f.write("")

# ── CRUD Operaciones ────────────────────────────────────────────────────────

def load_trades():
    """Cargar todas las operaciones."""
    init_journal()
    with open(TRADES_FILE, "r") as f:
        return json.load(f)

def save_trades(trades):
    """Guardar operaciones."""
    with open(TRADES_FILE, "w") as f:
        json.dump(trades, f, indent=2, ensure_ascii=False)

def add_trade(ticker, action, quantity, price, fees=0.0, reason="", tags=None):
    """
    Agregar una operación al journal.
    
    Args:
        ticker: Símbolo (EWY, SPY, etc.)
        action: "BUY" o "SELL"
        quantity: Número de acciones
        price: Precio por acción
        fees: Comisiones totales
        reason: Motivo de la operación
        tags: Lista de etiquetas (ej: ["tactico", "swing"])
    
    Returns:
        El trade creado (dict)
    """
    init_journal()
    trades = load_trades()
    
    trade = {
        "id": len(trades) + 1,
        "date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "ticker": ticker.upper(),
        "action": action.upper(),
        "quantity": quantity,
        "price": price,
        "total": round(quantity * price, 2),
        "fees": fees,
        "reason": reason,
        "tags": tags or [],
        "status": "OPEN" if action.upper() == "BUY" else "CLOSED",
    }
    
    trades.append(trade)
    save_trades(trades)
    
    # Si es venta, calcular P&L contra la compra más antigua abierta
    if action.upper() == "SELL":
        calc_pnl(ticker)
    
    # Regenerar resumen CSV
    export_csv()
    
    return trade

def calc_pnl(ticker):
    """Calcular P&L para un ticker cerrando compras vs ventas FIFO."""
    trades = load_trades()
    ticker_trades = [t for t in trades if t["ticker"] == ticker.upper()]
    
    buys = [t for t in ticker_trades if t["action"] == "BUY" and t.get("pnl") is None]
    sells = [t for t in ticker_trades if t["action"] == "SELL"]
    
    # FIFO: emparejar ventas con compras más antiguas
    for sell in sells:
        remaining_qty = sell["quantity"]
        sell_total = sell["total"]
        buy_cost = 0.0
        
        for buy in buys:
            if remaining_qty <= 0:
                break
            match_qty = min(buy["quantity"] - buy.get("matched_qty", 0), remaining_qty)
            if match_qty <= 0:
                continue
            buy_cost += match_qty * buy["price"]
            buy["matched_qty"] = buy.get("matched_qty", 0) + match_qty
            remaining_qty -= match_qty
        
        if remaining_qty == 0:
            pnl = round(sell_total - buy_cost - sell.get("fees", 0), 2)
            pnl_pct = round((pnl / buy_cost) * 100, 2) if buy_cost > 0 else 0
            sell["pnl"] = pnl
            sell["pnl_pct"] = pnl_pct
            sell["status"] = "CLOSED"
            
            # Marcar buys como fully matched
            for buy in buys:
                if buy.get("matched_qty", 0) >= buy["quantity"]:
                    buy["status"] = "CLOSED"
    
    save_trades(trades)

def get_open_positions():
    """Obtener posiciones abiertas desde el journal."""
    trades = load_trades()
    open_positions = {}
    
    for t in trades:
        ticker = t["ticker"]
        if ticker not in open_positions:
            open_positions[ticker] = {"qty": 0, "cost": 0.0, "trades": []}
        
        if t["action"] == "BUY" and t.get("status") != "CLOSED":
            open_positions[ticker]["qty"] += t["quantity"]
            open_positions[ticker]["cost"] += t["total"]
            open_positions[ticker]["trades"].append(t["id"])
    
    return open_positions

# ── Reportes ────────────────────────────────────────────────────────────────

def export_csv():
    """Exportar todas las operaciones a CSV."""
    init_journal()
    trades = load_trades()
    if not trades:
        return
    
    with open(SUMMARY_FILE, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["ID", "Fecha", "Ticker", "Acción", "Cantidad", 
                         "Precio", "Total", "Comisiones", "P&L", "P&L%", 
                         "Razón", "Tags", "Estado"])
        for t in trades:
            writer.writerow([
                t["id"], t["date"], t["ticker"], t["action"],
                t["quantity"], t["price"], t["total"], t.get("fees", 0),
                t.get("pnl", ""), t.get("pnl_pct", ""),
                t.get("reason", ""), ", ".join(t.get("tags", [])),
                t.get("status", "OPEN")
            ])

def export_markdown():
    """Exportar resumen a Markdown (para redes sociales / blog)."""
    init_journal()
    trades = load_trades()
    if not trades:
        return "📭 No hay operaciones registradas aún."
    
    lines = [
        "# 📊 Trading Journal — Esteban\n",
        f"*Actualizado: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}*\n",
        "## Resumen de operaciones\n",
        "| # | Fecha | Ticker | Acción | Cant. | Precio | P&L |",
        "|---|-------|--------|--------|-------|--------|-----|",
    ]
    
    for t in reversed(trades[-20:]):  # últimas 20
        pnl_str = f"${t['pnl']:+,.2f} ({t['pnl_pct']:+.2f}%)" if t.get("pnl") is not None else "—"
        lines.append(
            f"| {t['id']} | {t['date'][:10]} | {t['ticker']} | "
            f"{t['action']} | {t['quantity']} | ${t['price']:.2f} | {pnl_str} |"
        )
    
    lines.extend([
        "",
        "## Estadísticas",
        "",
    ])
    
    # Stats
    closed = [t for t in trades if t.get("pnl") is not None]
    if closed:
        total_pnl = sum(t["pnl"] for t in closed)
        wins = [t for t in closed if t["pnl"] > 0]
        loss = [t for t in closed if t["pnl"] <= 0]
        win_rate = round(len(wins) / len(closed) * 100, 1) if closed else 0
        lines.extend([
            f"- **Total trades cerrados**: {len(closed)}",
            f"- **Win rate**: {win_rate}% ({len(wins)}W / {len(loss)}L)",
            f"- **P&L neto**: ${total_pnl:+,.2f}",
            f"- **Mayor ganancia**: ${max(t['pnl'] for t in wins):+,.2f}" if wins else "",
            f"- **Mayor pérdida**: ${min(t['pnl'] for t in loss):+,.2f}" if loss else "",
        ])
    
    # Guardar a archivo
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    export_path = os.path.join(EXPORT_DIR, f"resumen-{ts}.md")
    md_content = "\n".join(lines)
    with open(export_path, "w") as f:
        f.write(md_content)
    
    return md_content, export_path

def print_summary():
    """Mostrar resumen en terminal."""
    init_journal()
    trades = load_trades()
    if not trades:
        print("📭 No hay operaciones en el journal.")
        return
    
    closed = [t for t in trades if t.get("pnl") is not None]
    open_pos = [t for t in trades if t["action"] == "BUY" and t.get("status") != "CLOSED"]
    
    print(f"\n{'─'*50}")
    print(f"  📊 TRADING JOURNAL — {len(trades)} operaciones totales")
    print(f"{'─'*50}")
    
    if open_pos:
        print(f"\n  📌 Posiciones abiertas:")
        by_ticker = {}
        for t in open_pos:
            by_ticker.setdefault(t["ticker"], {"qty": 0, "cost": 0.0})
            by_ticker[t["ticker"]]["qty"] += t["quantity"]
            by_ticker[t["ticker"]]["cost"] += t["total"]
        for ticker, data in sorted(by_ticker.items()):
            avg = data["cost"] / data["qty"] if data["qty"] else 0
            print(f"     {ticker}: {data['qty']} acc. @ ${avg:.2f} (costo ${data['cost']:.2f})")
    
    if closed:
        total_pnl = sum(t["pnl"] for t in closed)
        wins = [t for t in closed if t["pnl"] > 0]
        wins_count = len(wins)
        win_rate = round(wins_count / len(closed) * 100, 1)
        print(f"\n  📈 Cerradas: {len(closed)} | Win rate: {win_rate}%")
        print(f"  💰 P&L Neto: ${total_pnl:+,.2f}")
        
        # Últimas 5 operaciones cerradas
        print(f"\n  Últimas operaciones:")
        for t in reversed(closed[-5:]):
            emoji = "🟢" if t["pnl"] > 0 else "🔴"
            print(f"  {emoji} {t['date'][:10]} {t['ticker']} {t['action']} "
                  f"{t['quantity']}×${t['price']:.2f} → "
                  f"${t['pnl']:+,.2f} ({t['pnl_pct']:+.2f}%)")
    
    print(f"{'─'*50}\n")

# ── CLI ─────────────────────────────────────────────────────────────────────

def main():
    args = sys.argv[1:]
    
    if "--add-trade" in args:
        ticker = input("Ticker: ").strip().upper()
        action = input("Acción (BUY/SELL): ").strip().upper()
        qty = int(input("Cantidad: "))
        price = float(input("Precio por acción: "))
        fees = float(input("Comisiones (0): ") or "0")
        reason = input("Motivo: ").strip()
        tags_str = input("Tags (separados por coma): ").strip()
        tags = [t.strip() for t in tags_str.split(",") if t.strip()] if tags_str else []
        
        t = add_trade(ticker, action, qty, price, fees, reason, tags)
        print(f"\n✅ Trade #{t['id']} registrado: {ticker} {action} {qty}×${price}")
        print_summary()
    
    elif "--summary" in args:
        print_summary()
    
    elif "--export-md" in args:
        result = export_markdown()
        if isinstance(result, tuple):
            md, path = result
            print(f"\n✅ Resumen exportado a: {path}")
            print(md[:1000])
        else:
            print(result)
    
    elif "--help" in args or "-h" in args:
        print(__doc__)
    
    else:
        print_summary()

if __name__ == "__main__":
    main()
