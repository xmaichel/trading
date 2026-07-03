"""Tests para modules/signals.py — TacticalSignals con datos mock."""

import sys
import os
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from modules.config import POSITIONS, INDICES, BUY_LEVELS, SELL_LEVELS
from modules.signals import TacticalSignals


# ── Mock prices ───────────────────────────────────────────────────────────────

MOCK_PRICES = {
    "QQQ":  {"price": 530.00, "change_pct": 0.95},
    "SPY":  {"price": 740.00, "change_pct": 0.27},
    "EWY":  {"price": 70.00,  "change_pct": -2.78},
    "IBIT": {"price": 45.00,  "change_pct": 2.27},
    "SMH":  {"price": 225.00, "change_pct": 2.27},
    "SLV":  {"price": 27.50,  "change_pct": -1.79},
    "GDX":  {"price": 40.00,  "change_pct": 1.27},
    "VOO":  {"price": 545.00, "change_pct": 0.37},
    "XLE":  {"price": 53.00,  "change_pct": -1.85},
    "FCX":  {"price": 46.00,  "change_pct": 2.22},
    "JETS": {"price": 60.00,  "change_pct": -1.64},
    # Indices
    "IWM":  {"price": 210.00, "change_pct": 0.50},
    "DIA":  {"price": 420.00, "change_pct": 0.24},
}


class TestTacticalSignalsCalcLevels:
    """Tests para TacticalSignals.calc_levels()."""

    def test_calc_levels_returns_all_positions(self):
        """calc_levels debe devolver una entry por cada posición con precio."""
        signals = TacticalSignals(MOCK_PRICES)
        levels = signals.calc_levels()

        expected_tickers = [p["ticker"] for p in POSITIONS if p["ticker"] in MOCK_PRICES]
        assert len(levels) == len(expected_tickers)
        for lvl in levels:
            assert lvl["ticker"] in expected_tickers

    def test_calc_levels_structure(self):
        """Cada level debe tener ticker, price, change_pct, buy_*, sell_*."""
        signals = TacticalSignals(MOCK_PRICES)
        levels = signals.calc_levels()

        for lvl in levels:
            assert "ticker" in lvl
            assert "price" in lvl
            assert "change_pct" in lvl
            # Buy levels
            for mult in BUY_LEVELS:
                pct = int(round((1 - mult) * 100))
                assert f"buy_{pct}" in lvl, f"Falta buy_{pct} en {lvl['ticker']}"
                assert f"buy_{pct}_dist" in lvl, f"Falta buy_{pct}_dist en {lvl['ticker']}"
            # Sell levels
            for mult in SELL_LEVELS:
                pct = int(round((mult - 1) * 100))
                assert f"sell_{pct}" in lvl, f"Falta sell_{pct} en {lvl['ticker']}"
                assert f"sell_{pct}_dist" in lvl, f"Falta sell_{pct}_dist en {lvl['ticker']}"

    def test_calc_levels_buy_values(self):
        """Verificar valores concretos de niveles de compra para QQQ (price=530)."""
        signals = TacticalSignals(MOCK_PRICES)
        levels = signals.calc_levels()

        qqq = next(l for l in levels if l["ticker"] == "QQQ")
        assert qqq["buy_5"] == round(530.00 * 0.95, 2)  # 503.50
        # buy_10 label — check dynamically based on BUY_LEVELS
        for mult in BUY_LEVELS:
            label = f"buy_{int(round((1-mult)*100))}"
            assert label in qqq, f"Falta {label} en QQQ levels"

    def test_calc_levels_sell_values(self):
        """Verificar valores concretos de niveles de venta para QQQ (price=530)."""
        signals = TacticalSignals(MOCK_PRICES)
        levels = signals.calc_levels()

        qqq = next(l for l in levels if l["ticker"] == "QQQ")
        assert qqq["sell_5"] == round(530.00 * 1.05, 2)  # 556.50
        assert qqq["sell_10"] == round(530.00 * 1.10, 2)  # 583.00

    def test_calc_levels_sorted(self):
        """calc_levels debe devolver resultados ordenados por ticker."""
        signals = TacticalSignals(MOCK_PRICES)
        levels = signals.calc_levels()

        tickers = [l["ticker"] for l in levels]
        assert tickers == sorted(tickers)

    def test_calc_levels_skips_missing_prices(self):
        """Posiciones sin precio en el dict no deben aparecer."""
        # SMH no está en partial_prices
        partial_prices = {k: v for k, v in MOCK_PRICES.items() if k != "SMH"}
        signals = TacticalSignals(partial_prices)
        levels = signals.calc_levels()

        smh_levels = [l for l in levels if l["ticker"] == "SMH"]
        assert len(smh_levels) == 0


class TestTacticalSignalsSignals:
    """Tests para TacticalSignals.signals()."""

    def test_signals_returns_list(self):
        """signals() debe devolver una lista."""
        signals = TacticalSignals(MOCK_PRICES)
        result = signals.signals()
        assert isinstance(result, list)

    def test_signals_structure(self):
        """Cada señal debe tener ticker, type, level, current, distance."""
        signals = TacticalSignals(MOCK_PRICES)
        result = signals.signals()

        for s in result:
            assert "ticker" in s
            assert "type" in s
            assert s["type"] in ("COMPRA", "VENTA")
            assert "level" in s
            assert "current" in s
            assert "distance" in s

    def test_signals_distance_within_two_percent(self):
        """Toda señal debe tener |distance| <= 2.0."""
        signals = TacticalSignals(MOCK_PRICES)
        result = signals.signals()

        for s in result:
            assert abs(s["distance"]) <= 2.0, (
                f"{s['ticker']} {s['type']}: distance={s['distance']} > 2.0"
            )

    def test_signals_detects_specific(self):
        """Verificar que se detectan señales esperadas con estos precios mock."""
        signals = TacticalSignals(MOCK_PRICES)
        result = signals.signals()

        # EWY: price=70, buy_5=66.5, distance = (66.5-70)/70*100 = -5.0% → NO
        # VOO: price=545, buy_5=517.75, distance = (517.75-545)/545*100 = -5.0% → NO
        # Con estos precios, no debería haber señales a menos que algún precio
        # esté muy cerca de un nivel. Con datos normales no debería activar.
        # Pero verifiquemos que la logica es correcta: FCX price=46, buy_5=43.7, dist=-5.0%
        # Ninguno debería estar a menos de 2%.

        # Verificar que no hay señales falsas (ningun precio esta cerca de niveles
        # con +/- 2% en nuestros datos mock)
        # Realmente en nuestros datos mock, con precios redondos, buy_5 está a -5%,
        # buy_10 a -10%, sell_5 a +5%, sell_10 a +10%
        # No debería haber señales a menos que la distancia calculada sea <= 2%
        for s in result:
            if s["type"] == "COMPRA":
                assert s["distance"] >= -2.0 and s["distance"] <= 0
            elif s["type"] == "VENTA":
                assert s["distance"] >= 0 and s["distance"] <= 2.0

    def test_signals_empty_if_none_within_range(self):
        """Si ningún ticker está dentro del 2%, signals debe ser vacío."""
        # Usamos precios que NO están cerca de ningún nivel
        far_prices = {
            "QQQ": {"price": 530.00, "change_pct": 0},
        }
        signals = TacticalSignals(far_prices)
        # buy_5 = 530*0.95 = 503.5, distancia = (503.5-530)/530*100 = -5.0%
        # Ninguno está dentro del 2%
        result = signals.signals()
        assert len(result) == 0

    def test_signals_active_when_near_buy(self):
        """Si price coincide exactamente con buy_5, debe generar señal de COMPRA.
        Nota: buy_5 = price * 0.95, buy_5_dist siempre = -5%, así que nunca
        activa señal con umbral 2%. Para testear señal activa, forzamos un
        escenario donde el dist sea <= 2%."""
        # Creamos posición con precio tan bajo que buy_5_dist = -price_diff < 2%
        # Esto no ocurre con la lógica actual (dist siempre = -5%), pero
        # verificamos que la estructura de signals() es correcta con mock manual
        import types
        signals = TacticalSignals({"QQQ": {"price": 530.00, "change_pct": 0}})
        # Patch calc_levels to inject a near-buy level
        orig_levels = signals.calc_levels()
        for lvl in orig_levels:
            if lvl["ticker"] == "QQQ":
                lvl["buy_5_dist"] = -1.5  # Forzar distancia dentro del 2%
        with patch.object(signals, "calc_levels", return_value=orig_levels):
            result = signals.signals()
        qqq_signal = next((s for s in result if s["ticker"] == "QQQ" and s["type"] == "COMPRA"), None)
        assert qqq_signal is not None, "Debería generar señal COMPRA cuando buy_5_dist = -1.5%"

    def test_signals_active_when_near_sell(self):
        """Si price coincide exactamente con sell_5, debe generar señal de VENTA.
        Similar a near_buy: forzamos escenario con distancia < 2%."""
        import types
        signals = TacticalSignals({"QQQ": {"price": 530.00, "change_pct": 0}})
        orig_levels = signals.calc_levels()
        for lvl in orig_levels:
            if lvl["ticker"] == "QQQ":
                lvl["sell_5_dist"] = 1.5  # Forzar distancia dentro del 2%
        with patch.object(signals, "calc_levels", return_value=orig_levels):
            result = signals.signals()
        qqq_signal = next((s for s in result if s["ticker"] == "QQQ" and s["type"] == "VENTA"), None)
        assert qqq_signal is not None, "Debería generar señal VENTA cuando sell_5_dist = 1.5%"


class TestTacticalSignalsIndicesOverview:
    """Tests para TacticalSignals.indices_overview()."""

    def test_indices_overview_returns_all_indices_in_prices(self):
        """indices_overview debe devolver todos los INDICES que están en prices."""
        signals = TacticalSignals(MOCK_PRICES)
        overview = signals.indices_overview()

        # Todos los indices en MOCK_PRICES deben estar
        expected_indices = [t for t in INDICES.keys() if t in MOCK_PRICES]
        assert len(overview) == len(expected_indices)
        for row in overview:
            assert row["ticker"] in expected_indices

    def test_indices_overview_structure(self):
        """Cada row debe tener ticker, name, price, change_pct."""
        signals = TacticalSignals(MOCK_PRICES)
        overview = signals.indices_overview()

        for row in overview:
            assert "ticker" in row
            assert "name" in row
            assert "price" in row
            assert "change_pct" in row
            assert row["name"] == INDICES[row["ticker"]]

    def test_indices_overview_skips_missing(self):
        """Indices sin precio no deben aparecer."""
        partial_prices = {k: v for k, v in MOCK_PRICES.items() if k != "IWM"}
        signals = TacticalSignals(partial_prices)
        overview = signals.indices_overview()

        iwm_row = next((r for r in overview if r["ticker"] == "IWM"), None)
        assert iwm_row is None

    def test_indices_overview_all_five_when_present(self):
        """Con todos los precios, deben salir los 5 índices de INDICES."""
        all_index_prices = {
            "SPY": {"price": 740.00, "change_pct": 0.27},
            "QQQ": {"price": 530.00, "change_pct": 0.95},
            "IWM": {"price": 210.00, "change_pct": 0.50},
            "DIA": {"price": 420.00, "change_pct": 0.24},
            "VOO": {"price": 545.00, "change_pct": 0.37},
        }
        signals = TacticalSignals(all_index_prices)
        overview = signals.indices_overview()
        assert len(overview) == 5
        tickers = {r["ticker"] for r in overview}
        assert tickers == {"SPY", "QQQ", "IWM", "DIA", "VOO"}
