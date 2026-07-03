#!/usr/bin/env python3
"""
tastytrade.py - Portfolio Dashboard for Esteban
Broker: Tastytrade | Market Data: Yahoo Finance
Security: Credentials from .env only, no external sends.

Usage:
    python3 tastytrade.py                     # Full report (positions + balance + market)
    python3 tastytrade.py --positions         # Positions only
    python3 tastytrade.py --balance           # Balance only
    python3 tastytrade.py --market            # Market overview (Yahoo Finance)
    python3 tastytrade.py --all               # Full report (default)
    python3 tastytrade.py --setup-env         # Interactive .env setup
    python3 tastytrade.py --journal           # Show trading journal summary
    python3 tastytrade.py --export-md         # Export journal to Markdown
    python3 tastytrade.py --place-stop TICKER PRICE QTY
                                             # Place stop loss order
                                             # ej: --place-stop EWY 197 1
"""

import json
import os
import sys
import datetime
import time
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

# Módulo interno de journaling
import journal

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DOTENV_PATH = os.path.join(SCRIPT_DIR, ".env")
TASTY_BASE = "https://api.tastytrade.com"
YAHOO_BASE = "https://query1.finance.yahoo.com/v8/finance/chart"

# Favorite tickers for market overview
FAVORITE_ETFS = ["SPLG", "SPY", "QQQ", "SMH", "IBIT", "SLV", "GDX", "EWY"]

# ANSI color codes
C_RESET = "\033[0m"
C_RED = "\033[91m"
C_GREEN = "\033[92m"
C_YELLOW = "\033[93m"
C_BLUE = "\033[94m"
C_CYAN = "\033[96m"
C_BOLD = "\033[1m"
C_GRAY = "\033[90m"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def eprint(*args, **kwargs):
    """Print to stderr."""
    print(*args, file=sys.stderr, **kwargs)


def color_float(value, prefix="$", suffix=""):
    """Return a colored string for a monetary value."""
    if value > 0:
        color = C_GREEN
    elif value < 0:
        color = C_RED
    else:
        color = C_GRAY
    return f"{color}{prefix}{value:,.2f}{suffix}{C_RESET}"


def fail(msg, exit_code=1):
    """Print error and exit."""
    eprint(f"{C_RED}ERROR: {msg}{C_RESET}")
    sys.exit(exit_code)


def http_json(method, url, headers=None, data=None, timeout=30):
    """
    Make an HTTP request and return parsed JSON.
    Uses only standard library (urllib).
    """
    if headers is None:
        headers = {}
    headers.setdefault("Content-Type", "application/json")

    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")

    req = Request(url, data=body, headers=headers, method=method)
    try:
        with urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw)
    except HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode("utf-8")
        except Exception:
            pass
        raise RuntimeError(
            f"HTTP {e.code} on {method} {url}: {detail or e.reason}"
        )
    except URLError as e:
        raise RuntimeError(f"URL error on {method} {url}: {e.reason}")
    except Exception as e:
        raise RuntimeError(f"Request failed on {method} {url}: {e}")


def http_json_with_headers(method, url, headers=None, data=None, timeout=30):
    """
    Make an HTTP request and return (json_data, response_object).
    Used for flows where HTTP headers matter (device challenge).
    """
    if headers is None:
        headers = {}
    headers.setdefault("Content-Type", "application/json")
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")
    req = Request(url, data=body, headers=headers, method=method)
    try:
        with urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw), resp
    except HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode("utf-8")
        except Exception:
            pass
        # Decode error body for device challenge detection
        error_data = {}
        try:
            error_data = json.loads(detail)
        except Exception:
            pass
        raise RuntimeError(
            f"HTTP {e.code} on {method} {url}: {detail or e.reason}",
            e,  # pasamos la response para inspeccionar headers
            error_data,
        )
    except URLError as e:
        raise RuntimeError(f"URL error on {method} {url}: {e.reason}")
    except Exception as e:
        raise RuntimeError(f"Request failed on {method} {url}: {e}")


# ---------------------------------------------------------------------------
# .env management
# ---------------------------------------------------------------------------

def load_env():
    """Load credentials from .env file. Returns (username, password) or fails."""
    if not os.path.isfile(DOTENV_PATH):
        fail(
            f"Credentials file not found at {DOTENV_PATH}\n"
            f"  Run: python3 tastytrade.py --setup-env\n"
            f"  Or manually copy .env.example to .env and edit it."
        )

    username = None
    password = None
    with open(DOTENV_PATH, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, _, val = line.partition("=")
                key = key.strip().upper()
                val = val.strip()
                if key == "TASTYTRADE_USERNAME":
                    username = val
                elif key == "TASTYTRADE_PASSWORD":
                    password = val

    if not username or not password:
        fail(
            "Missing TASTYTRADE_USERNAME or TASTYTRADE_PASSWORD in .env\n"
            f"  Check: {DOTENV_PATH}"
        )
    return username, password


def setup_env():
    """Interactive .env creation."""
    if os.path.isfile(DOTENV_PATH):
        print(f"{C_YELLOW}.env already exists at {DOTENV_PATH}{C_RESET}")
        yn = input("Overwrite? (y/N): ").strip().lower()
        if yn != "y":
            print("Aborted.")
            return

    print(f"{C_BLUE}Setting up Tastytrade credentials...{C_RESET}")
    username = input("Tastytrade username: ").strip()
    password = input("Tastytrade password: ").strip()

    if not username or not password:
        fail("Username and password cannot be empty.")

    content = (
        "# Tastytrade Credentials\n"
        "# Este archivo contiene tus credenciales. NO lo compartas ni lo subas a git.\n"
        f"TASTYTRADE_USERNAME={username}\n"
        f"TASTYTRADE_PASSWORD={password}\n"
    )

    # Restrict permissions: owner read/write only
    with open(DOTENV_PATH, "w") as f:
        f.write(content)
    os.chmod(DOTENV_PATH, 0o600)

    print(f"{C_GREEN}.env created at {DOTENV_PATH} (chmod 600).{C_RESET}")


# ---------------------------------------------------------------------------
# Tastytrade API
# ---------------------------------------------------------------------------

class TastytradeSession:
    """Manages authentication and API calls to Tastytrade."""

    def __init__(self, username, password):
        self.username = username
        self.password = password
        self.token = None
        self.accounts = []
        self._login()

    def _login(self):
        """Authenticate and store session token. Handles device challenge if needed."""
        url = f"{TASTY_BASE}/sessions"
        payload = {"login": self.username, "password": self.password}
        
        # First attempt
        resp = self._try_login(url, payload)
        
        # Check for device challenge
        if resp and "error" in resp:
            err = resp["error"]
            if err.get("code") == "device_challenge_required":
                self._handle_device_challenge(url, payload, err)
                return
            elif err.get("code") == "login_locked":
                print(f"{C_RED}⏳ Cuenta bloqueada. Espera {err.get('message', 'unos minutos')}.{C_RESET}")
                sys.exit(1)
            else:
                fail(f"Tastytrade login failed: {err.get('message', str(resp))}")

        if not resp or "data" not in resp or "session-token" not in resp.get("data", {}):
            fail("Tastytrade login response missing session-token.")

        self.token = resp["data"]["session-token"]
        expires = resp["data"].get("expires-at", "unknown")
        print(f"{C_GREEN}✓ Tastytrade login successful (expires: {expires}){C_RESET}")

    def _try_login(self, url, payload, extra_headers=None):
        """Attempt login, return parsed response or dict with error info."""
        headers = {"Content-Type": "application/json"}
        if extra_headers:
            headers.update(extra_headers)
        
        body = json.dumps(payload).encode("utf-8")
        req = Request(url, data=body, headers=headers, method="POST")
        
        try:
            with urlopen(req, timeout=30) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw)
        except HTTPError as e:
            detail = ""
            try:
                detail = e.read().decode("utf-8")
            except Exception:
                pass
            
            error_data = {}
            try:
                error_data = json.loads(detail)
            except Exception:
                pass
            
            # Check for device challenge token in response headers
            ct = e.headers.get("X-Tastyworks-Challenge-Token") if hasattr(e, 'headers') else None
            
            if ct:
                return {
                    "error": {
                        "code": "device_challenge_required",
                        "message": "Device authentication challenge required",
                        "challenge_token": ct,
                    }
                }
            
            if isinstance(error_data, dict) and "error" in error_data:
                return error_data  # e.g. login_locked
            
            fail(f"Tastytrade login failed: HTTP {e.code}: {detail or e.reason}")
            return None
        except URLError as e:
            fail(f"Tastytrade login failed (network): {e.reason}")
            return None
        except Exception as e:
            fail(f"Tastytrade login failed: {e}")
            return None

    def _handle_device_challenge(self, url, payload, err):
        """Handle Tastytrade device authentication challenge."""
        print(f"\n{C_YELLOW}🔐 Tastytrade requiere verificación de dispositivo.{C_RESET}")
        print(f"Se enviará un código a tu email ({self.username}).")
        
        challenge_token = err.get("challenge_token") or ""
        
        # Trigger device challenge email
        challenge_url = f"{TASTY_BASE}/device-challenge"
        challenge_headers = {
            "Content-Type": "application/json",
            "X-Tastyworks-Challenge-Token": challenge_token,
        }
        
        body = json.dumps({}).encode("utf-8")
        req = Request(challenge_url, data=body, headers=challenge_headers, method="POST")
        
        try:
            with urlopen(req, timeout=15) as resp:
                raw = resp.read().decode("utf-8")
                print(f"{C_GREEN}✅ Código enviado a tu email.{C_RESET}")
        except HTTPError as ce:
            detail = ce.read().decode("utf-8", errors="replace")
            print(f"{C_YELLOW}⚠️ {detail[:200]}{C_RESET}")
            print(f"{C_YELLOW}Revisa tu email, puede que ya haya llegado un código.{C_RESET}")
        except Exception as ce:
            print(f"{C_YELLOW}⚠️ Error: {ce}. Revisa tu email.{C_RESET}")
        
        # Ask user for the code
        code = ""
        while not code:
            code = input(f"{C_CYAN}Código de verificación (llegó a {self.username}): {C_RESET}").strip()
        
        # Final login with code
        final_headers = {"Content-Type": "application/json"}
        if challenge_token:
            final_headers["X-Tastyworks-Challenge-Token"] = challenge_token
        
        final_payload = {**payload, "device-token": code}
        
        try:
            req2 = Request(url, data=json.dumps(final_payload).encode("utf-8"), 
                          headers=final_headers, method="POST")
            with urlopen(req2, timeout=15) as resp2:
                raw2 = resp2.read().decode("utf-8")
                resp_data = json.loads(raw2)
        except HTTPError as e2:
            detail2 = e2.read().decode("utf-8", errors="replace")
            fail(f"Login failed after device challenge: HTTP {e2.code}: {detail2}")
        except Exception as e2:
            fail(f"Login failed after device challenge: {e2}")
            return
        
        if not resp_data or "data" not in resp_data or "session-token" not in resp_data.get("data", {}):
            fail("Login failed after device challenge. Check the code and try again.")
        
        self.token = resp_data["data"]["session-token"]
        print(f"{C_GREEN}✓ Login successful (device authorized).{C_RESET}")

    def _headers(self):
        return {
            "Content-Type": "application/json",
            "Authorization": self.token,
        }

    def get_accounts(self):
        """Fetch account list. Returns list of accounts."""
        url = f"{TASTY_BASE}/accounts"
        try:
            resp = http_json("GET", url, headers=self._headers())
        except RuntimeError as e:
            fail(f"Failed to fetch accounts: {e}")

        accounts_data = resp.get("data", {}).get("items", [])
        if not accounts_data:
            fail("No accounts found in Tastytrade profile.")
        self.accounts = accounts_data
        return accounts_data

    def get_positions(self, account_id):
        """Fetch open positions for a given account."""
        url = f"{TASTY_BASE}/accounts/{account_id}/positions"
        try:
            resp = http_json("GET", url, headers=self._headers())
        except RuntimeError as e:
            fail(f"Failed to fetch positions: {e}")
        return resp.get("data", {}).get("items", [])

    def get_balances(self, account_id):
        """Fetch balance info for a given account."""
        url = f"{TASTY_BASE}/accounts/{account_id}/balances"
        try:
            resp = http_json("GET", url, headers=self._headers())
        except RuntimeError as e:
            fail(f"Failed to fetch balances: {e}")
        return resp.get("data", {})

    def get_orders(self, account_id):
        """Fetch open orders (to check for stop losses)."""
        url = f"{TASTY_BASE}/accounts/{account_id}/orders"
        try:
            resp = http_json("GET", url, headers=self._headers())
        except RuntimeError as e:
            fail(f"Failed to fetch orders: {e}")
        return resp.get("data", {}).get("items", [])

    def place_order(self, account_id, symbol, action, quantity, order_type, 
                    price=None, stop_price=None, time_in_force="GTC"):
        """
        Place an order on Tastytrade.
        
        Args:
            account_id: Account number
            symbol: Ticker (e.g. "EWY")
            action: "SellToClose" or "BuyToOpen"
            quantity: Number of shares
            order_type: "Stop", "Limit", "Market", "StopLimit"
            price: Required for Limit/StopLimit
            stop_price: Required for Stop/StopLimit
            time_in_force: "GTC" (default), "Day", "IOC", "FOK"
        
        Returns:
            API response dict
        """
        url = f"{TASTY_BASE}/accounts/{account_id}/orders"
        payload = {
            "time-in-force": time_in_force,
            "order-type": order_type,
            "legs": [{
                "instrument-type": "Equity",
                "symbol": symbol.upper(),
                "quantity": quantity,
                "action": action
            }]
        }
        if price is not None:
            payload["price"] = price
        if stop_price is not None:
            payload["stop-price"] = stop_price
        
        print(f"{C_YELLOW}📤 Enviando orden: {action} {quantity} {symbol.upper()} "
              f"@{stop_price or price or 'MARKET'}{C_RESET}")
        
        try:
            resp = http_json("POST", url, headers=self._headers(), data=payload)
        except RuntimeError as e:
            fail(f"Failed to place order: {e}")
        
        order_data = resp.get("data", {})
        order_id = order_data.get("id", "unknown")
        status = order_data.get("status", "unknown")
        print(f"{C_GREEN}✅ Orden #{order_id} colocada — Estado: {status}{C_RESET}")
        
        # Registrar en el journal
        try:
            journal.add_trade(
                ticker=symbol,
                action="SELL" if "Sell" in action else "BUY",
                quantity=quantity,
                price=stop_price or price or 0,
                reason=f"Stop loss automático ({order_type})",
                tags=["stop-loss", "automatic"]
            )
        except Exception as e:
            print(f"{C_YELLOW}⚠️ No se pudo registrar en journal: {e}{C_RESET}")
        
        return resp


# ---------------------------------------------------------------------------
# Yahoo Finance market data
# ---------------------------------------------------------------------------

def fetch_yahoo_chart(ticker, range_str="1mo", interval="1d"):
    """
    Fetch chart data from Yahoo Finance for a single ticker.
    Returns dict with current price, change%, weekly range, or None on error.
    """
    url = f"{YAHOO_BASE}/{ticker}?range={range_str}&interval={interval}"
    try:
        resp = http_json("GET", url)
    except Exception as e:
        return {"ticker": ticker, "error": str(e), "price": None}

    try:
        result = resp["chart"]["result"][0]
        meta = result["meta"]
        quotes = result["indicators"]["quote"][0]
        closes = quotes.get("close", [])
        opens = quotes.get("open", [])
        timestamps = result.get("timestamp", [])

        # Current (most recent) close
        current_price = meta.get("regularMarketPrice")
        prev_close = meta.get("chartPreviousClose")
        if current_price is None:
            # Fallback: last close from data
            clean_closes = [c for c in closes if c is not None]
            if clean_closes:
                current_price = clean_closes[-1]

        if current_price is None:
            return {"ticker": ticker, "error": "No price data", "price": None}

        change_pct = None
        if prev_close and prev_close > 0:
            change_pct = ((current_price - prev_close) / prev_close) * 100.0

        # Weekly range (last 5 trading days)
        week_high = None
        week_low = None
        week_closes = [c for c in closes[-10:] if c is not None]
        if week_closes:
            week_high = max(week_closes)
            week_low = min(week_closes)

        return {
            "ticker": ticker,
            "price": current_price,
            "prev_close": prev_close,
            "change_pct": change_pct,
            "week_high": week_high,
            "week_low": week_low,
            "error": None,
        }
    except (KeyError, IndexError, TypeError) as e:
        return {"ticker": ticker, "error": f"Parse error: {e}", "price": None}


def fetch_all_market_data(tickers):
    """Fetch market data for all given tickers."""
    results = []
    for t in tickers:
        data = fetch_yahoo_chart(t)
        results.append(data)
        # Brief pause to avoid rate limiting
        import time
        time.sleep(0.3)
    return results


# ---------------------------------------------------------------------------
# Formatting & Display
# ---------------------------------------------------------------------------

def print_table(headers, rows, col_align=None):
    """
    Print an ASCII table with proper alignment.
    headers: list of strings
    rows: list of lists (each row aligned with headers)
    col_align: list of '<' '>' '^' for each column (default '<')
    """
    if col_align is None:
        col_align = ["<"] * len(headers)

    # Calculate column widths
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            cell_str = str(cell)
            # Strip ANSI codes for width calculation
            clean = cell_str
            for code in [C_RESET, C_RED, C_GREEN, C_YELLOW, C_BLUE, C_CYAN, C_BOLD, C_GRAY]:
                clean = clean.replace(code, "")
            col_widths[i] = max(col_widths[i], len(clean))

    # Build separator line
    sep = "─" * 3
    for w in col_widths:
        sep += "─" * (w + 2) + "┬"
    sep = sep[:-1]  # remove last ┬
    sep_parts = sep.split("┬")
    # Top border
    top = "┌" + "┬".join("─" * (w + 2) for w in col_widths) + "┐"
    # Header separator
    mid = "├" + "┼".join("─" * (w + 2) for w in col_widths) + "┤"
    # Bottom border
    bot = "└" + "┴".join("─" * (w + 2) for w in col_widths) + "┘"

    def fmt_cell(text, width, align):
        clean = text
        for code in [C_RESET, C_RED, C_GREEN, C_YELLOW, C_BLUE, C_CYAN, C_BOLD, C_GRAY]:
            clean = clean.replace(code, "")
        pad = width - len(clean)
        if align == ">":
            return " " * pad + text + " "
        elif align == "^":
            left = pad // 2
            right = pad - left
            return " " * left + text + " " * right
        else:
            return text + " " * pad + " "

    print(top)
    # Header
    hdr = "│"
    for i, h in enumerate(headers):
        hdr += " " + fmt_cell(f"{C_BOLD}{h}{C_RESET}", col_widths[i], "^") + "│"
    print(hdr)
    print(mid)

    for row in rows:
        line = "│"
        for i, cell in enumerate(row):
            line += " " + fmt_cell(str(cell), col_widths[i], col_align[i]) + "│"
        print(line)
    print(bot)


def display_positions(positions, orders, account_info, account_id):
    """
    Display positions in a formatted table.
    Checks if each symbol has a stop-limit order.
    """
    if not positions:
        print(f"\n{C_YELLOW}No open positions.{C_RESET}")
        return

    # Build a set of symbols that have stop limit orders
    stop_symbols = set()
    for o in orders:
        otype = (o.get("order-type") or "").lower()
        status = (o.get("status") or "").lower()
        # Live and working orders only
        if status not in ("live", "working", "received"):
            continue
        if "stop" in otype:
            symbol = o.get("symbol") or ""
            stop_symbols.add(symbol.upper())

    # Determine net liq for % of portfolio
    net_liq = 0
    if account_info and "net-liq" in account_info:
        net_liq = float(account_info.get("net-liq", 0))
    elif account_info and "equity" in account_info:
        net_liq = float(account_info.get("equity", 0))
    elif account_info and "net-liquidating-value" in account_info:
        net_liq = float(account_info.get("net-liquidating-value", 0))
    else:
        # Fallback: sum position values
        net_liq = sum(
            float(p.get("market-value-in-dealer-currency", 0) or 0)
            for p in positions
        )

    headers = ["Ticker", "Shares", "Cost", "Price", "P&L", "%Port", "Stop?"]
    rows = []
    total_pnl = 0.0

    for p in positions:
        symbol = (p.get("symbol") or "?").upper()
        quantity = float(p.get("quantity", 0) or 0)
        cost_effect = float(p.get("cost-effect", 0) or 0)
        mv = float(p.get("market-value-in-dealer-currency", 0) or 0)

        # Average price: cost-effect / quantity (absolute)
        avg_price = abs(cost_effect / quantity) if quantity != 0 else 0
        # Current price from market-value / quantity
        current_price = abs(mv / quantity) if quantity != 0 else 0

        pnl = mv - cost_effect
        total_pnl += pnl

        pct_port = (abs(mv) / net_liq * 100) if net_liq > 0 else 0

        pnl_str = color_float(pnl, prefix="$")
        pct_str = f"{pct_port:.1f}%"

        has_stop = symbol in stop_symbols
        stop_str = f"{C_GREEN}✔{C_RESET}" if has_stop else f"{C_RED}✘{C_RESET}"

        rows.append([
            f"{C_CYAN}{symbol}{C_RESET}",
            str(int(abs(quantity))),
            f"${avg_price:.2f}",
            f"${current_price:.2f}",
            pnl_str,
            pct_str,
            stop_str,
        ])

    print(f"\n{C_BOLD}── Positions — Account: {account_id} ──{C_RESET}")
    print_table(headers, rows, col_align=["<", ">", ">", ">", ">", ">", "^"])
    print(f"  Total P&L: {color_float(total_pnl, prefix='$')}  |  "
          f"Net Liq: ${net_liq:,.2f}  |  "
          f"Positions: {len(positions)}")


def display_balance(balances, account_id):
    """Display account balance info."""
    if not balances:
        print(f"\n{C_YELLOW}No balance data.{C_RESET}")
        return

    print(f"\n{C_BOLD}── Balance — Account: {account_id} ──{C_RESET}")

    fields = [
        ("Net Liq Value", balances.get("net-liq")),
        ("Equity", balances.get("equity")),
        ("Cash", balances.get("cash")),
        ("Buying Power", balances.get("buying-power")),
        ("Day Trading BP", balances.get("day-trading-buying-power")),
        ("Overnight BP", balances.get("overnight-buying-power")),
        ("Market Value", balances.get("market-value")),
        ("Maintenance Req", balances.get("maintenance-requirement")),
        ("SMA", balances.get("sma")),
        ("Net Cash", balances.get("net-cash")),
        ("Unsettled Funds", balances.get("unsettled-funds")),
        ("Cash Available", balances.get("cash-available")),
        ("Pending Cash", balances.get("pending-cash")),
    ]

    for label, value in fields:
        if value is not None:
            val = float(value)
            color = C_GREEN if val >= 0 else C_RED
            print(f"  {label:25s}  {color}${val:>12,.2f}{C_RESET}")
        else:
            print(f"  {label:25s}  {C_GRAY}N/A{C_RESET}")


def display_market(data):
    """Display Yahoo Finance market overview."""
    print(f"\n{C_BOLD}── Market Overview ──{C_RESET}")

    headers = ["Ticker", "Price", "Change%", "Week High", "Week Low"]
    rows = []

    for d in data:
        ticker = d.get("ticker", "?")
        if d.get("error"):
            rows.append([
                f"{C_GRAY}{ticker}{C_RESET}",
                f"{C_RED}ERR{C_RESET}",
                f"{C_GRAY}{d['error'][:20]}{C_RESET}",
                "",
                "",
            ])
            continue

        price = d.get("price")
        change = d.get("change_pct")
        wk_high = d.get("week_high")
        wk_low = d.get("week_low")

        price_str = f"${price:.2f}" if price else f"{C_GRAY}N/A{C_RESET}"

        if change is not None:
            change_str = color_float(change, prefix="", suffix="%")
        else:
            change_str = f"{C_GRAY}N/A{C_RESET}"

        wk_high_str = f"${wk_high:.2f}" if wk_high else f"{C_GRAY}N/A{C_RESET}"
        wk_low_str = f"${wk_low:.2f}" if wk_low else f"{C_GRAY}N/A{C_RESET}"

        # Color price based on change
        if change is not None and change >= 0:
            price_str = f"{C_GREEN}{price_str}{C_RESET}"
        elif change is not None:
            price_str = f"{C_RED}{price_str}{C_RESET}"

        rows.append([
            f"{C_CYAN}{ticker}{C_RESET}",
            price_str,
            change_str,
            wk_high_str,
            wk_low_str,
        ])

    print_table(headers, rows, col_align=["<", ">", ">", ">", ">"])


def display_ib_note():
    """Placeholder for Interactive Brokers integration."""
    print(f"\n{C_YELLOW}── Interactive Brokers ──{C_RESET}")
    print(f"  {C_GRAY}IB API requires Client Portal Gateway setup.{C_RESET}")
    print(f"  {C_GRAY}To enable, set up IB Gateway at https://localhost:5000{C_RESET}")
    print(f"  {C_GRAY}and implement fetch_ib_positions() in this script.{C_RESET}")
    print(f"  {C_GRAY}For now, IB is disabled.{C_RESET}")


# ---------------------------------------------------------------------------
# Main report
# ---------------------------------------------------------------------------

def run_full_report():
    """Run everything: positions, balance, market data, IB note."""
    username, password = load_env()

    # ── Tastytrade ──
    print(f"\n{C_BOLD}{'='*60}{C_RESET}")
    print(f"{C_BOLD}  TASTYTRADE PORTFOLIO DASHBOARD{C_RESET}")
    print(f"{C_BOLD}{'='*60}{C_RESET}")

    tasty = TastytradeSession(username, password)
    accounts = tasty.get_accounts()

    # Use first account (most users have one)
    acct = accounts[0]
    acct_id = acct.get("account-number", acct.get("id", "unknown"))

    positions = tasty.get_positions(acct_id)
    balances = tasty.get_balances(acct_id)
    orders = tasty.get_orders(acct_id)

    display_positions(positions, orders, balances, acct_id)
    display_balance(balances, acct_id)

    # ── Market Data (Yahoo Finance) ──
    print(f"\n{C_BOLD}{'='*60}{C_RESET}")
    print(f"{C_BOLD}  MARKET DATA (Yahoo Finance){C_RESET}")
    print(f"{C_BOLD}{'='*60}{C_RESET}")

    market_data = fetch_all_market_data(FAVORITE_ETFS)
    display_market(market_data)

    # ── IB Note ──
    display_ib_note()

    # ── Summary ──
    print(f"\n{C_BOLD}{'='*60}{C_RESET}")
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"  Report generated: {now}")
    portfolio_pct = float(balances.get("net-liq", 0) or 0)
    print(f"  Tastytrade Portfolio: ${portfolio_pct:,.2f}")
    print(f"{C_BOLD}{'='*60}{C_RESET}")


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    raw_args = sys.argv[1:]
    args = [a.lower() for a in raw_args]

    # ── Init journal on every run ──
    journal.init_journal()

    # ── Help ──
    if "--help" in args or "-h" in args:
        print(__doc__)
        return

    # ── Setup env ──
    if "--setup-env" in args or "--setu" in args:
        setup_env()
        return

    # ── Journal commands (no Tastytrade login needed) ──
    if "--journal" in args:
        journal.print_summary()
        return

    if "--export-md" in args:
        result = journal.export_markdown()
        if isinstance(result, tuple):
            md, path = result
            print(f"\n✅ Resumen exportado a: {path}")
            print(md[:2000])
        else:
            print(result)
        return

    # ── Place stop order ──
    if "--place-stop" in args:
        try:
            idx = args.index("--place-stop")
            ticker = raw_args[idx + 1].upper()
            stop_price = float(raw_args[idx + 2])
            qty = int(raw_args[idx + 3])
        except (IndexError, ValueError):
            print(f"{C_RED}Uso: --place-stop TICKER PRECIO CANTIDAD{C_RESET}")
            print(f"  ej: --place-stop EWY 197 1")
            return

        username, password = load_env()
        tasty = TastytradeSession(username, password)
        accounts = tasty.get_accounts()
        acct = accounts[0]
        acct_id = acct.get("account-number", acct.get("id", "unknown"))

        print(f"\n{C_BOLD}{'='*60}{C_RESET}")
        print(f"{C_BOLD}  COLOCANDO STOP LOSS{C_RESET}")
        print(f"{C_BOLD}{'='*60}{C_RESET}")

        tasty.place_order(
            account_id=acct_id,
            symbol=ticker,
            action="SellToClose",
            quantity=qty,
            order_type="Stop",
            stop_price=stop_price,
            time_in_force="GTC"
        )
        return

    # ── Default: full report ──
    run_positions = "--positions" in args
    run_balance = "--balance" in args
    run_market = "--market" in args
    run_all = "--all" in args or not (run_positions or run_balance or run_market)

    if run_all or run_positions or run_balance:
        username, password = load_env()
        print(f"\n{C_BOLD}{'='*60}{C_RESET}")
        print(f"{C_BOLD}  TASTYTRADE PORTFOLIO DASHBOARD{C_RESET}")
        print(f"{C_BOLD}{'='*60}{C_RESET}")

        tasty = TastytradeSession(username, password)
        accounts = tasty.get_accounts()
        acct = accounts[0]
        acct_id = acct.get("account-number", acct.get("id", "unknown"))

        if run_all or run_positions:
            positions = tasty.get_positions(acct_id)
            orders = tasty.get_orders(acct_id)
            balances = tasty.get_balances(acct_id)
            display_positions(positions, orders, balances, acct_id)

        if run_all or run_balance:
            balances = tasty.get_balances(acct_id)
            display_balance(balances, acct_id)

    if run_all or run_market:
        print(f"\n{C_BOLD}{'='*60}{C_RESET}")
        print(f"{C_BOLD}  MARKET DATA (Yahoo Finance){C_RESET}")
        print(f"{C_BOLD}{'='*60}{C_RESET}")
        market_data = fetch_all_market_data(FAVORITE_ETFS)
        display_market(market_data)

    if run_all:
        display_ib_note()
        print(f"\n{C_BOLD}{'='*60}{C_RESET}")
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"  Report generated: {now}")
        print(f"{C_BOLD}{'='*60}{C_RESET}")

    # ── Show journal summary at end of full report ──
    if run_all:
        journal.print_summary()


if __name__ == "__main__":
    main()
