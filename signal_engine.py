"""
Silnik sygnałów technicznych
RSI, MACD, EMA, Bollinger Bands, ATR, Stochastic
"""

import pandas as pd
import numpy as np


class SignalEngine:

    def compute(self, market_data):
        """
        Oblicz wszystkie wskaźniki i wygeneruj główny sygnał.
        Zwraca słownik z sygnałem, pewnością i wskaźnikami.
        """
        df = market_data.get("nq_history")
        result = {
            "action": "CZEKAJ",
            "confidence": 0,
            "bull_score": 50,
            "sentiment": "Neutralny",
            "indicators": {}
        }

        if df is None or len(df) < 20:
            # Fallback — użyj danych cenowych do prostej oceny
            pct = market_data.get("nq_pct", 0)
            vix = market_data.get("vix", 18)
            bull = 50 + int(pct * 5) - (5 if vix > 20 else 0)
            bull = max(0, min(100, bull))
            result["bull_score"] = bull
            result["action"] = "BUY LONG" if bull > 65 else "SELL SHORT" if bull < 35 else "CZEKAJ"
            result["confidence"] = min(90, 50 + abs(bull - 50))
            result["sentiment"] = "Bycze" if bull > 60 else "Niedźwiedzie" if bull < 40 else "Neutralny"
            # Dummy indicators
            result["indicators"] = self._dummy_indicators(pct, vix)
            return result

        close = df["Close"]
        high  = df["High"]
        low   = df["Low"]

        indicators = {}
        bull_points = 0
        total_weight = 0

        # ── RSI (14) ──────────────────────────────────────────────────────
        rsi = self._rsi(close, 14)
        if rsi is not None:
            if rsi > 70:
                rsi_sig = "Wykupienie"
                rsi_pts = -1
            elif rsi < 30:
                rsi_sig = "Wyprzedanie (okazja)"
                rsi_pts = 1
            elif rsi > 55:
                rsi_sig = "Trend wzrostowy"
                rsi_pts = 1
            elif rsi < 45:
                rsi_sig = "Słabość"
                rsi_pts = -1
            else:
                rsi_sig = "Neutralny"
                rsi_pts = 0
            indicators["rsi"] = {"value": round(rsi, 1), "signal": rsi_sig}
            bull_points += rsi_pts * 20
            total_weight += 20

        # ── MACD ──────────────────────────────────────────────────────────
        macd_line, signal_line = self._macd(close)
        if macd_line is not None:
            macd_hist = macd_line - signal_line
            if macd_hist > 0 and macd_line > 0:
                macd_sig = "Bycze (powyżej 0)"
                macd_pts = 2
            elif macd_hist > 0:
                macd_sig = "Bycze (krzyż)"
                macd_pts = 1
            elif macd_hist < 0 and macd_line < 0:
                macd_sig = "Niedźwiedzie (poniżej 0)"
                macd_pts = -2
            else:
                macd_sig = "Niedźwiedzie (krzyż)"
                macd_pts = -1
            indicators["macd"] = {"value": round(float(macd_hist), 2), "signal": macd_sig}
            bull_points += macd_pts * 15
            total_weight += 30

        # ── EMA 50 / 200 ─────────────────────────────────────────────────
        ema_50  = close.ewm(span=50).mean().iloc[-1]  if len(close) >= 50  else None
        ema_200 = close.ewm(span=min(200, len(close))).mean().iloc[-1]
        last_price = float(close.iloc[-1])
        if ema_50 is not None:
            above_50  = last_price > float(ema_50)
            above_200 = last_price > float(ema_200)
            if above_50 and above_200:
                ema_sig = "Powyżej EMA50/200"
                ema_pts = 2
            elif above_50:
                ema_sig = "Powyżej EMA50"
                ema_pts = 1
            elif not above_50 and not above_200:
                ema_sig = "Poniżej EMA50/200"
                ema_pts = -2
            else:
                ema_sig = "Poniżej EMA50"
                ema_pts = -1
            indicators["ema"] = {
                "value": f"50:{round(float(ema_50),0):.0f}",
                "signal": ema_sig
            }
            bull_points += ema_pts * 15
            total_weight += 30

        # ── Bollinger Bands ───────────────────────────────────────────────
        bb_upper, bb_mid, bb_lower = self._bollinger(close)
        if bb_upper is not None:
            bb_range = float(bb_upper) - float(bb_lower)
            bb_pos = ((last_price - float(bb_lower)) / bb_range * 100) if bb_range > 0 else 50
            if bb_pos > 80:
                bb_sig = "Górna banda — uwaga"
                bb_pts = -1
            elif bb_pos < 20:
                bb_sig = "Dolna banda — okazja"
                bb_pts = 1
            elif bb_pos > 55:
                bb_sig = "Środek+ wzrost"
                bb_pts = 1
            else:
                bb_sig = "Środek pasma"
                bb_pts = 0
            indicators["bb"] = {"value": f"{bb_pos:.0f}%", "signal": bb_sig}
            bull_points += bb_pts * 10
            total_weight += 20

        # ── ATR (14) ──────────────────────────────────────────────────────
        atr = self._atr(high, low, close, 14)
        if atr is not None:
            atr_pct = (float(atr) / last_price * 100)
            if atr_pct > 0.8:
                atr_sig = "Wysoka zmienność"
            elif atr_pct < 0.3:
                atr_sig = "Niska zmienność"
            else:
                atr_sig = "Normalna zmienność"
            indicators["atr"] = {"value": f"{atr:.1f}", "signal": atr_sig}

        # ── Stochastic ────────────────────────────────────────────────────
        stoch_k, stoch_d = self._stochastic(high, low, close)
        if stoch_k is not None:
            if stoch_k > 80:
                stoch_sig = "Wykupienie"
                stoch_pts = -1
            elif stoch_k < 20:
                stoch_sig = "Wyprzedanie"
                stoch_pts = 1
            elif stoch_k > stoch_d and stoch_k > 50:
                stoch_sig = "Bycze"
                stoch_pts = 1
            else:
                stoch_sig = "Neutralny"
                stoch_pts = 0
            indicators["stoch"] = {"value": f"{stoch_k:.1f}", "signal": stoch_sig}
            bull_points += stoch_pts * 10
            total_weight += 20

        # ── Wynik końcowy ─────────────────────────────────────────────────
        if total_weight > 0:
            norm_score = 50 + (bull_points / total_weight * 50)
        else:
            norm_score = 50
        bull_score = max(0, min(100, int(norm_score)))

        # VIX korekcja
        vix = market_data.get("vix", 18)
        if vix > 25:
            bull_score = max(0, bull_score - 10)
        elif vix < 15:
            bull_score = min(100, bull_score + 5)

        # Sygnał
        if bull_score >= 65:
            action = "BUY LONG"
            confidence = min(93, 55 + (bull_score - 65) * 2)
            sentiment = "Bycze"
        elif bull_score <= 35:
            action = "SELL SHORT"
            confidence = min(93, 55 + (35 - bull_score) * 2)
            sentiment = "Niedźwiedzie"
        else:
            action = "CZEKAJ"
            confidence = max(20, 50 - abs(50 - bull_score))
            sentiment = "Neutralny"

        result.update({
            "action": action,
            "confidence": int(confidence),
            "bull_score": bull_score,
            "sentiment": sentiment,
            "indicators": indicators,
        })
        return result

    # ── Obliczenia wskaźników ─────────────────────────────────────────────────

    def _rsi(self, close, period=14):
        if len(close) < period + 1:
            return None
        delta = close.diff()
        gain  = delta.where(delta > 0, 0).rolling(period).mean()
        loss  = (-delta.where(delta < 0, 0)).rolling(period).mean()
        rs    = gain / loss.replace(0, np.nan)
        rsi   = 100 - (100 / (1 + rs))
        return float(rsi.iloc[-1]) if not rsi.empty else None

    def _macd(self, close, fast=12, slow=26, sig=9):
        if len(close) < slow + sig:
            return None, None
        ema_fast   = close.ewm(span=fast).mean()
        ema_slow   = close.ewm(span=slow).mean()
        macd_line  = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=sig).mean()
        return float(macd_line.iloc[-1]), float(signal_line.iloc[-1])

    def _bollinger(self, close, period=20, std=2):
        if len(close) < period:
            return None, None, None
        mid   = close.rolling(period).mean()
        sigma = close.rolling(period).std()
        return float((mid + std * sigma).iloc[-1]), \
               float(mid.iloc[-1]), \
               float((mid - std * sigma).iloc[-1])

    def _atr(self, high, low, close, period=14):
        if len(close) < period + 1:
            return None
        tr = pd.concat([
            high - low,
            (high - close.shift()).abs(),
            (low  - close.shift()).abs(),
        ], axis=1).max(axis=1)
        return float(tr.rolling(period).mean().iloc[-1])

    def _stochastic(self, high, low, close, k=14, d=3):
        if len(close) < k:
            return None, None
        low_k  = low.rolling(k).min()
        high_k = high.rolling(k).max()
        stoch_k = ((close - low_k) / (high_k - low_k).replace(0, np.nan) * 100)
        stoch_d = stoch_k.rolling(d).mean()
        return float(stoch_k.iloc[-1]), float(stoch_d.iloc[-1])

    def _dummy_indicators(self, pct, vix):
        """Zastępczy wynik gdy brak historii."""
        rsi_val = 50 + pct * 4
        return {
            "rsi":   {"value": round(rsi_val, 1), "signal": "Trend wzrostowy" if pct > 0 else "Słabość"},
            "macd":  {"value": round(pct * 2, 2), "signal": "Bycze" if pct > 0 else "Niedźwiedzie"},
            "ema":   {"value": "—", "signal": "Powyżej EMA50" if pct > 0 else "Poniżej EMA50"},
            "bb":    {"value": "50%", "signal": "Środek pasma"},
            "atr":   {"value": "—", "signal": "Normalna zmienność"},
            "stoch": {"value": round(rsi_val, 1), "signal": "Bycze" if pct > 0 else "Neutralny"},
        }
