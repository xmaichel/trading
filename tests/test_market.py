"""Tests para modules/market.py — PriceFetcher y get_market_sentiment."""

import json
import sys
import os
from unittest.mock import patch, MagicMock
from typing import Any, Dict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from modules.market import PriceFetcher, get_market_sentiment


# ── Fixtures helpers ──────────────────────────────────────────────────────────

def make_yahoo_response(price: float, prev_close: float) -> bytes:
    """Simula la respuesta JSON de Yahoo Finance chart API."""
    data = {
        "chart": {
            "result": [{
                "meta": {
                    "regularMarketPrice": price,
                    "chartPreviousClose": prev_close,
                }
            }]
        }
    }
    return json.dumps(data).encode()


def make_response_stream(data: bytes) -> MagicMock:
    """Crea un mock de context manager para urlopen."""
    cm = MagicMock()
    cm.read.return_value = data
    cm.__enter__.return_value = cm
    cm.__exit__.return_value = None
    return cm


# ── PriceFetcher ─────────────────────────────────────────────────────────────

class TestPriceFetcherFetch:
    """Tests para PriceFetcher.fetch() con mock de urllib."""

    def test_fetch_success(self):
        """fetch debe devolver dict con symbol, price, prev_close, change, change_pct."""
        fetcher = PriceFetcher()
        mock_response = make_response_stream(make_yahoo_response(150.0, 148.0))

        with patch.object(fetcher, "HEADERS", {"User-Agent": "test"}):
            # Parcheamos urlopen a nivel de módulo
            with patch("modules.market.urllib.request.urlopen", return_value=mock_response):
                result = fetcher.fetch("AAPL")

        assert result is not None
        assert result["symbol"] == "AAPL"
        assert result["price"] == 150.0
        assert result["prev_close"] == 148.0
        assert result["change"] == 2.0  # 150 - 148
        assert result["change_pct"] == round(2.0 / 148.0 * 100, 2)

    def test_fetch_price_none(self):
        """fetch debe devolver None si regularMarketPrice es None."""
        fetcher = PriceFetcher()
        data = {"chart": {"result": [{"meta": {"regularMarketPrice": None, "chartPreviousClose": 100.0}}]}}
        mock_response = make_response_stream(json.dumps(data).encode())

        with patch("modules.market.urllib.request.urlopen", return_value=mock_response):
            result = fetcher.fetch("AAPL")

        assert result is None

    def test_fetch_prev_close_none(self):
        """fetch debe devolver None si chartPreviousClose es None."""
        fetcher = PriceFetcher()
        data = {"chart": {"result": [{"meta": {"regularMarketPrice": 100.0, "chartPreviousClose": None}}]}}
        mock_response = make_response_stream(json.dumps(data).encode())

        with patch("modules.market.urllib.request.urlopen", return_value=mock_response):
            result = fetcher.fetch("AAPL")

        assert result is None

    def test_fetch_exception_returns_none(self):
        """fetch debe devolver None si hay cualquier excepción."""
        fetcher = PriceFetcher()
        with patch("modules.market.urllib.request.urlopen", side_effect=Exception("Timeout")):
            result = fetcher.fetch("AAPL")

        assert result is None

    def test_fetch_url_format(self):
        """Verificar que la URL se construye correctamente."""
        fetcher = PriceFetcher()
        mock_response = make_response_stream(make_yahoo_response(100.0, 99.0))
        mock_urlopen = MagicMock(return_value=mock_response)

        with patch("modules.market.urllib.request.urlopen", mock_urlopen):
            with patch("modules.market.urllib.request.Request") as mock_request:
                mock_request.return_value = MagicMock()
                fetcher.fetch("TEST")

        # Verificar que Request fue llamado con la URL correcta
        expected_url = f"{PriceFetcher.BASE_URL}/TEST?interval=1d&range=5d"
        mock_request.assert_called_once()
        args, _ = mock_request.call_args
        assert args[0] == expected_url


class TestPriceFetcherFetchBatch:
    """Tests para PriceFetcher.fetch_batch()."""

    def test_fetch_batch_all_success(self):
        """fetch_batch debe devolver dict con todos los tickers exitosos."""
        fetcher = PriceFetcher()

        def mock_fetch(ticker):
            if ticker == "AAPL":
                return {"symbol": "AAPL", "price": 150.0, "prev_close": 148.0, "change": 2.0, "change_pct": 1.35}
            elif ticker == "MSFT":
                return {"symbol": "MSFT", "price": 300.0, "prev_close": 295.0, "change": 5.0, "change_pct": 1.69}
            return None

        with patch.object(fetcher, "fetch", side_effect=mock_fetch):
            result = fetcher.fetch_batch(["AAPL", "MSFT"])

        assert "AAPL" in result
        assert "MSFT" in result
        assert result["AAPL"]["price"] == 150.0
        assert result["MSFT"]["price"] == 300.0

    def test_fetch_batch_partial_failures(self):
        """fetch_batch debe incluir solo los que tuvieron éxito."""
        fetcher = PriceFetcher()

        def mock_fetch(ticker):
            if ticker == "AAPL":
                return {"symbol": "AAPL", "price": 150.0, "prev_close": 148.0, "change": 2.0, "change_pct": 1.35}
            return None  # MSFT fails

        with patch.object(fetcher, "fetch", side_effect=mock_fetch):
            result = fetcher.fetch_batch(["AAPL", "MSFT"])

        assert "AAPL" in result
        assert "MSFT" not in result

    def test_fetch_batch_empty(self):
        """fetch_batch con lista vacía debe devolver dict vacío."""
        fetcher = PriceFetcher()
        result = fetcher.fetch_batch([])
        assert result == {}


# ── get_market_sentiment ─────────────────────────────────────────────────────

class TestGetMarketSentiment:
    """Tests para get_market_sentiment()."""

    def test_empty_prices(self):
        """Con dict vacío debe devolver 'Sin datos'."""
        assert get_market_sentiment({}) == "Sin datos"

    def test_none_prices(self):
        """Con None debe devolver 'Sin datos'."""
        assert get_market_sentiment(None) == "Sin datos"  # noqa

    def test_no_change_pct(self):
        """Con items sin change_pct debe devolver 'Sin datos'."""
        prices = {"AAPL": {"price": 100}}
        assert get_market_sentiment(prices) == "Sin datos"

    def test_positive_sentiment(self):
        """Si avg > 0.5 debe devolver '🟢 Positivo'."""
        prices = {
            "AAPL": {"change_pct": 1.5},
            "MSFT": {"change_pct": 0.8},
            "GOOG": {"change_pct": 1.2},
        }
        result = get_market_sentiment(prices)
        assert "🟢 Positivo" in result
        assert "↑" in result

    def test_negative_sentiment(self):
        """Si avg < -0.5 debe devolver '🔴 Negativo'."""
        prices = {
            "AAPL": {"change_pct": -1.5},
            "MSFT": {"change_pct": -0.8},
            "GOOG": {"change_pct": -2.0},
        }
        result = get_market_sentiment(prices)
        assert "🔴 Negativo" in result
        assert "↓" in result

    def test_mixed_sentiment(self):
        """Si avg entre -0.5 y 0.5 debe devolver '🟡 Mixto'."""
        prices = {
            "AAPL": {"change_pct": 0.3},
            "MSFT": {"change_pct": -0.4},
            "GOOG": {"change_pct": 0.1},
        }
        result = get_market_sentiment(prices)
        assert "🟡 Mixto" in result
