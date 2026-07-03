"""Tests para modules/config.py — estructura y validez de datos."""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from modules.config import (
    POSITIONS,
    WATCHLIST,
    INDICES,
    BUY_LEVELS,
    SELL_LEVELS,
    TASTYTRADE_CSV,
)


class TestConfigStructure:
    """Valida que las constantes del módulo config tengan la estructura esperada."""

    def test_positions_is_list_of_dicts(self):
        """POSITIONS debe ser una lista de diccionarios con las keys requeridas."""
        assert isinstance(POSITIONS, list)
        assert len(POSITIONS) > 0
        required_keys = {"ticker", "qty", "entry", "type", "stop"}
        for p in POSITIONS:
            assert isinstance(p, dict), f"Cada posición debe ser dict, got {type(p)}"
            missing = required_keys - set(p.keys())
            assert not missing, f"Posición {p.get('ticker')} le falta: {missing}"

    def test_positions_qty_positive_int(self):
        """qty debe ser entero positivo."""
        for p in POSITIONS:
            assert isinstance(p["qty"], int), f"{p['ticker']}: qty debe ser int"
            assert p["qty"] > 0, f"{p['ticker']}: qty debe ser > 0"

    def test_positions_entry_positive_float(self):
        """entry debe ser float positivo."""
        for p in POSITIONS:
            assert isinstance(p["entry"], (int, float)), f"{p['ticker']}: entry debe ser numérico"
            assert p["entry"] > 0, f"{p['ticker']}: entry debe ser > 0"

    def test_positions_type_valid(self):
        """type debe ser uno de los valores esperados."""
        valid_types = {"CORE", "TÁCTICA", "CORE+TÁCTICA"}
        for p in POSITIONS:
            assert p["type"] in valid_types, (
                f"{p['ticker']}: type='{p['type']}' no es válido. "
                f"Esperado: {valid_types}"
            )

    def test_positions_stop_below_entry(self):
        """stop debe ser None o menor que entry, EXCEPTO trailing stops (EWY)."""
        trailing_stop_tickers = {"EWY"}  # EWY usa trailing stop (stop > entry)
        for p in POSITIONS:
            if p["stop"] is not None and p["ticker"] not in trailing_stop_tickers:
                assert p["stop"] < p["entry"], (
                    f"{p['ticker']}: stop={p['stop']} NO es menor que entry={p['entry']}. "
                    "El stop debe estar POR DEBAJO del precio de entrada."
                )

    # ── Bug fix verifications ────────────────────────────────────────────────

    def test_xle_stop_fixed(self):
        """Bug #1: XLE stop debe estar por debajo de entry ($87 → $78)."""
        xle = next((p for p in POSITIONS if p["ticker"] == "XLE"), None)
        assert xle is not None, "XLE debe estar en POSITIONS"
        assert xle["stop"] is not None, "XLE debe tener stop"
        assert xle["stop"] == 78.0, f"XLE stop debe ser 78.0, got {xle['stop']}"
        assert xle["stop"] < xle["entry"], (
            f"XLE stop ({xle['stop']}) debe ser < entry ({xle['entry']})"
        )

    def test_jets_position_added(self):
        """Bug #2: JETS debe estar en POSITIONS."""
        jets = next((p for p in POSITIONS if p["ticker"] == "JETS"), None)
        assert jets is not None, "JETS debe estar en POSITIONS (Bug #2)"
        assert jets["qty"] == 50
        assert jets["entry"] == 62.00
        assert jets["type"] == "TÁCTICA"
        assert jets["stop"] == 56.00

    def test_total_positions_count(self):
        """Verificar cantidad total de posiciones esperadas."""
        expected_tickers = {"QQQ", "SPY", "EWY", "IBIT", "SMH", "SLV", "GDX",
                           "VOO", "XLE", "FCX", "JETS"}
        actual_tickers = {p["ticker"] for p in POSITIONS}
        assert actual_tickers == expected_tickers, (
            f"Tickers faltantes/extra: {expected_tickers ^ actual_tickers}"
        )

    # ── WATCHLIST ────────────────────────────────────────────────────────────

    def test_watchlist_is_list_of_strings(self):
        """WATCHLIST debe ser una lista de strings (tickers)."""
        assert isinstance(WATCHLIST, list)
        assert len(WATCHLIST) > 0
        for t in WATCHLIST:
            assert isinstance(t, str), f"Cada watchlist item debe ser string, got {type(t)}"
            assert len(t) > 0, "Ticker no puede ser vacío"

    def test_watchlist_no_duplicates(self):
        """WATCHLIST no debe tener tickers duplicados."""
        assert len(WATCHLIST) == len(set(WATCHLIST)), (
            "WATCHLIST contiene tickers duplicados"
        )

    # ── INDICES ──────────────────────────────────────────────────────────────

    def test_indices_is_dict(self):
        """INDICES debe ser un dict con ticker -> descripción."""
        assert isinstance(INDICES, dict)
        assert len(INDICES) > 0

    def test_indices_has_all_expected(self):
        """INDICES debe incluir SPY, QQQ, IWM, DIA, VOO."""
        expected = {"SPY", "QQQ", "IWM", "DIA", "VOO"}
        assert expected.issubset(set(INDICES.keys())), (
            f"Faltan índices: {expected - set(INDICES.keys())}"
        )

    def test_indices_values_are_strings(self):
        """Cada valor de INDICES debe ser string descriptivo."""
        for ticker, desc in INDICES.items():
            assert isinstance(desc, str), (
                f"{ticker}: descripción debe ser string, got {type(desc)}"
            )
            assert ticker in desc, (
                f"{ticker}: descripción '{desc}' debe contener el ticker"
            )

    # ── Niveles tácticos ─────────────────────────────────────────────────────

    def test_buy_levels_structure(self):
        """BUY_LEVELS debe ser lista de floats < 1.0."""
        assert isinstance(BUY_LEVELS, list)
        for v in BUY_LEVELS:
            assert isinstance(v, (int, float)), f"Nivel de compra debe ser numérico"
            assert v < 1.0, f"Nivel de compra {v} debe ser < 1.0 (descuento)"

    def test_sell_levels_structure(self):
        """SELL_LEVELS debe ser lista de floats > 1.0."""
        assert isinstance(SELL_LEVELS, list)
        for v in SELL_LEVELS:
            assert isinstance(v, (int, float)), f"Nivel de venta debe ser numérico"
            assert v > 1.0, f"Nivel de venta {v} debe ser > 1.0 (premio)"

    # ── Misc ─────────────────────────────────────────────────────────────────

    def test_tastytrade_csv_is_string(self):
        """TASTYTRADE_CSV debe ser un string de ruta."""
        assert isinstance(TASTYTRADE_CSV, str)
        assert TASTYTRADE_CSV.startswith("/")
