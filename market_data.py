"""
Moduł danych rynkowych — Yahoo Finance (yfinance)
Pobiera dane dla NQ100 i innych instrumentów CFD
"""

import yfinance as yf
from datetime import datetime
import random


class MarketData:

    # Symbole Yahoo Finance
    SYMBOLS = {
        "NQ100":   "NQ=F",   # Nasdaq 100 Futures
        "SP500":   "ES=F",   # S&P 500 Futures
        "DAX":     "FDAX=F", # DAX Futures (lub GC=F jako fallback)
        "GOLD":    "GC=F",   # Gold Futures
        "OIL":     "CL=F",   # Crude Oil WTI Futures
        "EURUSD":  "EURUSD=X",
        "VIX":     "^VIX",
    }

    CFD_NAMES = {
        "NQ100":  "Nasdaq 100",
        "SP500":  "S&P 500",
        "DAX":    "DAX 40",
        "GOLD":   "Gold XAU/USD",
        "OIL":    "Oil WTI",
        "EURUSD": "EUR/USD",
    }

    def fetch_ticker(self, symbol):
        """Pobierz dane dla jednego symbolu."""
        try:
            t = yf.Ticker(symbol)
            info = t.fast_info
            price = float(info.last_price or 0)
            prev  = float(info.previous_close or price)
            change = price - prev
            pct    = (change / prev * 100) if prev else 0
            vol    = float(getattr(info, "three_month_average_volume", 0) or 0)
            day_vol = float(getattr(info, "last_volume", 0) or 0)
            rel_vol = (day_vol / vol) if vol > 0 else 1.0
            return {
                "price":   round(price, 4),
                "change":  round(change, 2),
                "pct":     round(pct, 2),
                "volume":  int(day_vol),
                "rel_vol": round(rel_vol, 2),
            }
        except Exception as e:
            return {"price": 0, "change": 0, "pct": 0, "volume": 0, "rel_vol": 1.0, "error": str(e)}

    def fetch_history(self, symbol, period="5d", interval="1h"):
        """Pobierz historię OHLCV dla wskaźników technicznych."""
        try:
            t = yf.Ticker(symbol)
            df = t.history(period=period, interval=interval)
            return df
        except Exception:
            return None

    def fetch_all(self):
        """Pobierz wszystkie dane i przygotuj strukturę dla dashboardu."""
        result = {}

        # NQ100 — główny instrument
        nq = self.fetch_ticker(self.SYMBOLS["NQ100"])
        result["nq_price"]  = nq["price"]
        result["nq_change"] = nq["change"]
        result["nq_pct"]    = nq["pct"]
        result["nq_vol"]    = nq["rel_vol"]
        result["nq_history"] = self.fetch_history(self.SYMBOLS["NQ100"])

        # VIX
        vix = self.fetch_ticker(self.SYMBOLS["VIX"])
        result["vix"] = vix["price"] if vix["price"] > 0 else 18.5

        # Pozostałe CFD
        cfds = []
        for key in ["SP500", "DAX", "GOLD", "OIL", "EURUSD"]:
            sym  = self.SYMBOLS[key]
            name = self.CFD_NAMES[key]
            d    = self.fetch_ticker(sym)
            if d["price"] > 0:
                signal, conf = self._quick_signal(d["pct"], d["rel_vol"])
                price_str = f"{d['price']:,.4f}" if key == "EURUSD" else f"{d['price']:,.2f}"
                change_str = f"{'+' if d['change']>=0 else ''}{d['change']:.2f}"
                pct_str    = f"{'+' if d['pct']>=0 else ''}{d['pct']:.2f}%"
                cfds.append((name, price_str, change_str, pct_str, signal, f"{conf}%"))

        result["cfds"] = cfds

        # Sektory NQ100 (ETF proxy)
        sectors = self._fetch_sectors()
        result["sectors"] = sectors

        return result

    def _quick_signal(self, pct, rel_vol):
        """Prosty sygnał na podstawie zmiany i wolumenu."""
        score = 0
        if pct > 0.3:   score += 2
        elif pct > 0:   score += 1
        elif pct < -0.3: score -= 2
        else:            score -= 1
        if rel_vol > 1.2: score = score * 2  # potwierdzenie wolumenem

        if score >= 2:
            return "BUY", min(55 + abs(score) * 5, 85)
        elif score <= -2:
            return "SELL", min(55 + abs(score) * 5, 85)
        else:
            return "CZEKAJ", 40

    def _fetch_sectors(self):
        """Pobierz sentyment sektorów przez ETF-y."""
        sector_etfs = {
            "Technologia (XLK)":      "XLK",
            "AI / Semiconductory":    "SOXX",
            "Biotech (IBB)":          "IBB",
            "Fintech (FINX)":         "FINX",
            "Consumer Tech (FDN)":    "FDN",
            "Energy Tech (ICLN)":     "ICLN",
        }
        sectors = []
        for name, sym in sector_etfs.items():
            d = self.fetch_ticker(sym)
            if d["price"] > 0:
                # Konwertuj % zmianę na 0-100 "bull score"
                bull = max(0, min(100, int(50 + d["pct"] * 8)))
            else:
                bull = 50
            sectors.append({"name": name, "bull": bull})
        return sectors
