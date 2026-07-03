"""trading-dashboard — Web dashboard para Esteban.
Arquitectura modular. Corre con: python app.py
"""

import datetime
import os
import sys

# Allow imports from project root
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dash import Dash, dcc, html, dash_table
from dash.dependencies import Input, Output
import plotly.graph_objects as go
import plotly.express as px

from modules.portfolio import PortfolioEngine
from modules.signals import TacticalSignals
from modules.market import get_market_sentiment

# ── Init engine ─────────────────────────────────────────────────────────────
engine = PortfolioEngine()

# ── Dash app ────────────────────────────────────────────────────────────────
app = Dash(__name__, title="Esteban · Trading Dashboard")
app._favicon = None  # Use default

# ── Color palette ───────────────────────────────────────────────────────────
COLORS = {
    "bg": "#0d1117",
    "card": "#161b22",
    "border": "#30363d",
    "text": "#c9d1d9",
    "green": "#3fb950",
    "red": "#f85149",
    "yellow": "#d29922",
    "blue": "#58a6ff",
}

# ── Layout ──────────────────────────────────────────────────────────────────
app.layout = html.Div(
    style={"backgroundColor": COLORS["bg"], "color": COLORS["text"],
           "fontFamily": "-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif",
           "padding": "20px", "minHeight": "100vh"},
    children=[
        # Header
        html.Div([
            html.H1("📊 Trading Dashboard", style={"margin": 0, "fontSize": 28}),
            html.Div(id="last-update",
                     style={"color": "#8b949e", "fontSize": 13, "marginTop": 4}),
            html.Div(id="sentiment-badge",
                     style={"marginTop": 8}),
        ]),
        html.Hr(style={"borderColor": COLORS["border"], "margin": "16px 0"}),

        # Summary cards
        html.Div(id="summary-cards", style={
            "display": "grid", "gridTemplateColumns": "repeat(auto-fit, minmax(160px, 1fr))",
            "gap": "12px", "marginBottom": "20px",
        }),

        # Tabs
        dcc.Tabs(id="tabs", value="portfolio", children=[
            dcc.Tab(label="📈 Portfolio", value="portfolio",
                    style={"backgroundColor": COLORS["card"], "color": COLORS["text"],
                           "border": f"1px solid {COLORS['border']}"},
                    selected_style={"backgroundColor": COLORS["bg"],
                                    "color": COLORS["blue"], "borderTop": f"2px solid {COLORS['blue']}"}),
            dcc.Tab(label="🎯 Niveles Tácticos", value="levels",
                    style={"backgroundColor": COLORS["card"], "color": COLORS["text"],
                           "border": f"1px solid {COLORS['border']}"},
                    selected_style={"backgroundColor": COLORS["bg"],
                                    "color": COLORS["blue"], "borderTop": f"2px solid {COLORS['blue']}"}),
            dcc.Tab(label="📝 Trading Journal", value="journal",
                    style={"backgroundColor": COLORS["card"], "color": COLORS["text"],
                           "border": f"1px solid {COLORS['border']}"},
                    selected_style={"backgroundColor": COLORS["bg"],
                                    "color": COLORS["blue"], "borderTop": f"2px solid {COLORS['blue']}"}),
            dcc.Tab(label="🤖 AI Análisis", value="ai",
                    style={"backgroundColor": COLORS["card"], "color": COLORS["text"],
                           "border": f"1px solid {COLORS['border']}"},
                    selected_style={"backgroundColor": COLORS["bg"],
                                    "color": COLORS["blue"], "borderTop": f"2px solid {COLORS['blue']}"}),
        ], style={"marginBottom": 16}),

        html.Div(id="tab-content"),

        # Auto-refresh every 15 min
        dcc.Interval(id="interval", interval=15 * 60 * 1000, n_intervals=0),
    ],
)

# ── Callbacks ───────────────────────────────────────────────────────────────

@app.callback(
    [Output("last-update", "children"),
     Output("sentiment-badge", "children"),
     Output("summary-cards", "children")],
    [Input("interval", "n_intervals")]
)
def refresh_header(_n):
    engine.refresh()
    now = datetime.datetime.now().strftime("%b %d %Y · %H:%M COT")
    sentiment = get_market_sentiment(engine.prices)
    t = engine.totals()

    badge_style = {
        "display": "inline-block", "padding": "4px 12px", "borderRadius": "12px",
        "fontSize": 13, "fontWeight": 600,
    }
    if "Positivo" in sentiment:
        badge_style["backgroundColor"] = "#0d2818"
        badge_style["color"] = COLORS["green"]
    elif "Negativo" in sentiment:
        badge_style["backgroundColor"] = "#2d1215"
        badge_style["color"] = COLORS["red"]
    else:
        badge_style["backgroundColor"] = "#2d1f0e"
        badge_style["color"] = COLORS["yellow"]

    cards = html.Div([
        _card("💰 Invertido", f"${t['invested']:,.0f}", ""),
        _card("💵 Valor", f"${t['value']:,.0f}", ""),
        _card("📈 P&L", f"{'+' if t['pl']>=0 else ''}${t['pl']:+,.0f}" if t['pl'] else "$0",
              f"{t['pl_pct']:+.2f}%",
              green=t['pl'] >= 0),
        _card("📊 Posiciones", str(len([p for p in engine.positions if p.get('price')])),
              ""),
    ])

    return f"🔄 {now}", html.Span(sentiment, style=badge_style), cards


@app.callback(
    Output("tab-content", "children"),
    [Input("tabs", "value"), Input("interval", "n_intervals")]
)
def render_tab(tab, _n):
    engine.refresh()
    if tab == "portfolio":
        return _tab_portfolio()
    elif tab == "levels":
        return _tab_levels()
    elif tab == "journal":
        return _tab_journal()
    elif tab == "ai":
        return _tab_ai()
    return html.Div()


def _tab_portfolio():
    """Portfolio: tabla de posiciones + gráfico de P&L."""
    positions = [p for p in engine.positions if p.get("price")]
    alerts = engine.alerts()

    if not positions:
        return html.Div("Sin datos de portafolio. ¿Hay conexión a Yahoo Finance?")

    # Table
    cols = [
        {"name": "Ticker", "id": "ticker"},
        {"name": "Qty", "id": "qty"},
        {"name": "Entry", "id": "entry", "type": "numeric", "format": {"specifier": "$,.2f"}},
        {"name": "Precio", "id": "price", "type": "numeric", "format": {"specifier": "$,.2f"}},
        {"name": "Stop", "id": "stop", "type": "numeric", "format": {"specifier": "$,.2f"}},
        {"name": "P&L $", "id": "pl", "type": "numeric", "format": {"specifier": "$,.2f"}},
        {"name": "P&L %", "id": "pl_pct", "type": "numeric", "format": {"specifier": ".1f"}},
        {"name": "Tipo", "id": "type"},
    ]
    rows = []
    for p in positions:
        stop_str = f"${p['stop']:.2f}" if p.get("stop") else "—"
        rows.append({
            "ticker": p["ticker"],
            "qty": p["qty"],
            "entry": p["entry"],
            "price": p["price"],
            "stop": stop_str,
            "pl": p["pl"],
            "pl_pct": p["pl_pct"],
            "type": p["type"],
        })

    table = dash_table.DataTable(
        data=rows,
        columns=cols,
        style_header={"backgroundColor": COLORS["card"], "color": COLORS["text"],
                       "fontWeight": 600, "borderBottom": f"1px solid {COLORS['border']}"},
        style_data={"backgroundColor": COLORS["bg"], "color": COLORS["text"],
                     "borderBottom": f"1px solid {COLORS['border']}"},
        style_data_conditional=[
            {"if": {"filter_query": "{pl} < 0", "column_id": "pl"},
             "color": COLORS["red"]},
            {"if": {"filter_query": "{pl} > 0", "column_id": "pl"},
             "color": COLORS["green"]},
        ],
        style_cell={"padding": "6px 12px", "fontSize": 13},
        sort_action="native",
        page_size=15,
    )

    # Alerts
    alerts_div = html.Div()
    if alerts:
        alerts_div = html.Div([
            html.H4("⚠️ Alertas de Stop", style={"color": COLORS["red"], "marginTop": 16}),
            html.Ul([html.Li(f"🔴 {a['ticker']} — ${a['price']:.2f} (stop ${a['stop']:.2f})")
                     for a in alerts]),
        ])

    return html.Div([table, alerts_div])


def _tab_levels():
    """Niveles tácticos: tabla con distancias + señales."""
    signals = TacticalSignals(engine.prices)
    levels = signals.calc_levels()
    active = signals.signals()

    children = []

    # Señales activas
    if active:
        children.append(html.Div([
            html.H4("🚨 Señales Activas", style={"color": COLORS["yellow"]}),
            html.Ul([html.Li(f"{s['type']} {s['ticker']} — "
                             f"nivel ${s['level']:.2f} (actual ${s['current']:.2f}, "
                             f"distancia {s['distance']:+.1f}%)")
                     for s in active]),
        ], style={"backgroundColor": "#2d1f0e", "padding": 12, "borderRadius": 8,
                  "marginBottom": 16}))

    # Table de niveles
    cols = [
        {"name": "Ticker", "id": "ticker"},
        {"name": "Precio", "id": "price", "type": "numeric", "format": {"specifier": "$,.2f"}},
        {"name": "Cambio", "id": "change_pct", "type": "numeric", "format": {"specifier": ".2f"}},
        {"name": "Compra -5%", "id": "buy_5", "type": "numeric", "format": {"specifier": "$,.2f"}},
        {"name": "Dist", "id": "buy_5_dist"},
        {"name": "Venta +5%", "id": "sell_5", "type": "numeric", "format": {"specifier": "$,.2f"}},
        {"name": "Dist", "id": "sell_5_dist"},
    ]
    rows = []
    for r in levels:
        rows.append({
            "ticker": r["ticker"],
            "price": r["price"],
            "change_pct": r["change_pct"],
            "buy_5": r.get("buy_5", 0),
            "buy_5_dist": f"{r.get('buy_5_dist', 0):+.1f}%",
            "sell_5": r.get("sell_5", 0),
            "sell_5_dist": f"{r.get('sell_5_dist', 0):+.1f}%",
        })

    table = dash_table.DataTable(
        data=rows,
        columns=cols,
        style_header={"backgroundColor": COLORS["card"], "color": COLORS["text"],
                       "fontWeight": 600, "borderBottom": f"1px solid {COLORS['border']}"},
        style_data={"backgroundColor": COLORS["bg"], "color": COLORS["text"],
                     "borderBottom": f"1px solid {COLORS['border']}"},
        style_cell={"padding": "6px 12px", "fontSize": 13},
        sort_action="native",
        page_size=20,
    )
    children.append(table)
    return html.Div(children)


def _tab_journal():
    """Trading journal: último resumen."""
    j_dir = os.path.expanduser("~/.hermes/scripts/tastytrade/journal")
    trades_file = os.path.join(j_dir, "trades.json")

    if not os.path.isfile(trades_file):
        return html.Div("📭 No hay operaciones en el journal todavía.")

    import json
    with open(trades_file) as f:
        trades = json.load(f)

    if not trades:
        return html.Div("📭 Journal vacío.")

    closed = [t for t in trades if t.get("pnl") is not None]
    wins = [t for t in closed if t["pnl"] > 0]
    losses = [t for t in closed if t["pnl"] <= 0]
    wr = round(len(wins) / len(closed) * 100, 1) if closed else 0
    total_pnl = sum(t["pnl"] for t in closed)

    stats = html.Div([
        html.H4("📊 Estadísticas"),
        html.Div([
            _stat_card("Trades", str(len(trades))),
            _stat_card("Cerrados", str(len(closed))),
            _stat_card("Win Rate", f"{wr}%", green=wr >= 50),
            _stat_card("P&L Neto", f"${total_pnl:+,.2f}", green=total_pnl >= 0),
        ], style={"display": "flex", "gap": 12, "flexWrap": "wrap", "marginBottom": 16}),
    ])

    # Últimas operaciones
    recent = trades[-20:]
    recent.reverse()
    cols = [
        {"name": "Fecha", "id": "date"},
        {"name": "Ticker", "id": "ticker"},
        {"name": "Acción", "id": "action"},
        {"name": "Cant", "id": "quantity"},
        {"name": "Precio", "id": "price", "type": "numeric", "format": {"specifier": "$,.2f"}},
        {"name": "P&L", "id": "pnl", "type": "numeric", "format": {"specifier": "$,.2f"}},
        {"name": "Motivo", "id": "reason"},
    ]
    rows = []
    for t in recent:
        rows.append({
            "date": t["date"][:10],
            "ticker": t["ticker"],
            "action": "🟢 BUY" if t["action"] == "BUY" else "🔴 SELL",
            "quantity": t["quantity"],
            "price": t["price"],
            "pnl": t.get("pnl", "—"),
            "reason": t.get("reason", "")[:30],
        })

    table = dash_table.DataTable(
        data=rows,
        columns=cols,
        style_header={"backgroundColor": COLORS["card"], "color": COLORS["text"],
                       "fontWeight": 600, "borderBottom": f"1px solid {COLORS['border']}"},
        style_data={"backgroundColor": COLORS["bg"], "color": COLORS["text"],
                     "borderBottom": f"1px solid {COLORS['border']}"},
        style_data_conditional=[
            {"if": {"filter_query": "{pnl} > 0", "column_id": "pnl"},
             "color": COLORS["green"]},
            {"if": {"filter_query": "{pnl} < 0", "column_id": "pnl"},
             "color": COLORS["red"]},
        ],
        style_cell={"padding": "6px 12px", "fontSize": 13},
        sort_action="native",
    )

    return html.Div([stats, table])


def _tab_ai():
    """AI Analysis placeholder — se integra con GPT en v2."""
    return html.Div([
        html.H4("🤖 Análisis Post-Trade con IA"),
        html.P("Próximamente: análisis automático de cada operación cerrada "
               "usando GPT, comparando contra el plan de trading y "
               "sugiriendo mejoras.", style={"color": "#8b949e"}),
        html.Div([
            html.H5("Ideas de Chase AI para integrar:", style={"marginTop": 20}),
            html.Ul([
                html.Li("📝 Diario automatizado: cada cierre → análisis GPT"),
                html.Li("📰 Scraping de noticias para tus posiciones activas"),
                html.Li("📊 Dashboard en tiempo real con plotly (este)"),
                html.Li("📈 Señales de trading con scoring (RSI + MMs + volumen)"),
                html.Li("🤖 Alertas por Telegram ante setup detectado"),
            ]),
        ], style={"backgroundColor": COLORS["card"], "padding": 16, "borderRadius": 8,
                  "marginTop": 12}),
    ])


# ── Helpers ─────────────────────────────────────────────────────────────────

def _card(title, value, subtitle, green=None):
    bg = COLORS["card"]
    val_color = COLORS["green"] if green else (COLORS["red"] if green is False else COLORS["text"])
    return html.Div(
        style={"backgroundColor": bg, "padding": "12px 16px", "borderRadius": 8,
               "border": f"1px solid {COLORS['border']}"},
        children=[
            html.Div(title, style={"fontSize": 12, "color": "#8b949e"}),
            html.Div(value, style={"fontSize": 22, "fontWeight": 700, "color": val_color}),
            html.Div(subtitle, style={"fontSize": 12, "color": COLORS["text"]}) if subtitle else None,
        ],
    )


def _stat_card(label, value, green=None):
    val_color = COLORS["green"] if green else (COLORS["red"] if green is False else COLORS["text"])
    return html.Div(
        style={"backgroundColor": COLORS["card"], "padding": "10px 16px", "borderRadius": 8,
               "border": f"1px solid {COLORS['border']}", "minWidth": 120},
        children=[
            html.Div(label, style={"fontSize": 11, "color": "#8b949e"}),
            html.Div(value, style={"fontSize": 18, "fontWeight": 700, "color": val_color}),
        ],
    )


# ── Entry point ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import socket
    import sys

    # Default port 8050, override with --port
    port = 8050
    if "--port" in sys.argv:
        try:
            idx = sys.argv.index("--port")
            port = int(sys.argv[idx + 1])
        except (IndexError, ValueError):
            pass

    print(f"""
╔══════════════════════════════════════════╗
║   📊 Trading Dashboard — Esteban        ║
║   Running on: http://0.0.0.0:{port:<5}    ║
╚══════════════════════════════════════════╝
""")
    app.run(debug=False, host="0.0.0.0", port=port)
