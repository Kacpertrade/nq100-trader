"""
Moduł historii sygnałów — zapis do CSV
Każdy sygnał BUY/SELL/CZEKAJ jest logowany z datą, ceną i wskaźnikami
"""

import csv
import os
from datetime import datetime


class SignalHistory:

    CSV_FILE = "signal_history.csv"

    HEADERS = [
        "data_czas", "sygnał", "pewność_%", "siła_byków",
        "cena_NQ100", "zmiana_%", "VIX",
        "RSI", "MACD", "EMA", "Bollinger", "ATR", "Stochastic",
        "sentyment", "notatka"
    ]

    def __init__(self, filepath=None):
        self.filepath = filepath or self.CSV_FILE
        self._ensure_file()

    def _ensure_file(self):
        """Utwórz plik CSV z nagłówkami jeśli nie istnieje."""
        if not os.path.exists(self.filepath):
            with open(self.filepath, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=self.HEADERS)
                writer.writeheader()

    def log(self, signal_data, market_data, note=""):
        """
        Zapisz sygnał do CSV.
        signal_data: słownik z SignalEngine.compute()
        market_data: słownik z MarketData.fetch_all()
        """
        inds = signal_data.get("indicators", {})

        def ind(key, field="value"):
            v = inds.get(key, {})
            return v.get(field, "—") if isinstance(v, dict) else "—"

        row = {
            "data_czas":    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "sygnał":       signal_data.get("action", "—"),
            "pewność_%":    signal_data.get("confidence", 0),
            "siła_byków":   signal_data.get("bull_score", 0),
            "cena_NQ100":   market_data.get("nq_price", 0),
            "zmiana_%":     market_data.get("nq_pct", 0),
            "VIX":          market_data.get("vix", 0),
            "RSI":          ind("rsi"),
            "MACD":         ind("macd"),
            "EMA":          ind("ema"),
            "Bollinger":    ind("bb"),
            "ATR":          ind("atr"),
            "Stochastic":   ind("stoch"),
            "sentyment":    signal_data.get("sentiment", "—"),
            "notatka":      note,
        }

        try:
            with open(self.filepath, "a", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=self.HEADERS)
                writer.writerow(row)
        except Exception as e:
            print(f"[SignalHistory] Błąd zapisu: {e}")

    def load_recent(self, n=50):
        """Wczytaj ostatnie n wpisów."""
        rows = []
        try:
            with open(self.filepath, "r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    rows.append(row)
            return rows[-n:]
        except Exception:
            return []

    def get_stats(self):
        """Oblicz podstawowe statystyki historii."""
        rows = self.load_recent(500)
        if not rows:
            return {}
        total  = len(rows)
        buys   = sum(1 for r in rows if r.get("sygnał") == "BUY LONG")
        sells  = sum(1 for r in rows if r.get("sygnał") == "SELL SHORT")
        waits  = sum(1 for r in rows if r.get("sygnał") == "CZEKAJ")
        return {
            "total": total,
            "buy":   buys,
            "sell":  sells,
            "wait":  waits,
        }

    def open_in_excel(self):
        """Otwórz plik CSV w domyślnym programie (Excel na Windows)."""
        import subprocess, os
        try:
            os.startfile(os.path.abspath(self.filepath))
        except Exception:
            try:
                subprocess.Popen(["start", self.filepath], shell=True)
            except Exception as e:
                print(f"Nie można otworzyć: {e}")
