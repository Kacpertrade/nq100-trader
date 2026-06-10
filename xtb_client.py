"""
Klient XTB xStation 5 API — wersja z obsługą zleceń
WebSocket: http://developers.xstore.pro/documentation/

WAŻNE: Każde zlecenie wymaga RĘCZNEGO POTWIERDZENIA przez użytkownika.
Aplikacja NIGDY nie składa zleceń automatycznie.
"""

import json
import threading
import time

try:
    import websocket
    WS_AVAILABLE = True
except ImportError:
    WS_AVAILABLE = False


class XTBClient:

    SERVERS = {
        "demo": "wss://ws.xtb.com/demo",
        "real": "wss://ws.xtb.com/real",
    }

    SYMBOLS = {
        "NQ100":  "US100",
        "SP500":  "US500",
        "DAX":    "DE30",
        "GOLD":   "GOLD",
        "OIL":    "OIL",
        "EURUSD": "EURUSD",
    }

    def __init__(self):
        self.ws = None
        self.connected = False
        self.mode = "demo"
        self.stream_id = None
        self.account_info = {}
        self._lock = threading.Lock()

    def connect(self, login, password, mode="demo"):
        if not WS_AVAILABLE:
            return False, "Brak websocket-client. Uruchom: pip install websocket-client"
        url = self.SERVERS.get(mode.lower(), self.SERVERS["demo"])
        self.mode = mode.lower()
        try:
            self.ws = websocket.create_connection(url, timeout=10)
            resp = self._send_raw({
                "command": "login",
                "arguments": {
                    "userId": str(login),
                    "password": str(password),
                    "appName": "NQ100_CFD_Intelligence_v2"
                }
            })
            if resp and resp.get("status") is True:
                self.connected = True
                self.stream_id = resp.get("streamSessionId", "")
                self._fetch_account_info()
                return True, "OK"
            err = resp.get("errorDescr", resp.get("errorCode", "Błąd logowania"))
            return False, err
        except Exception as e:
            return False, str(e)

    def disconnect(self):
        try:
            if self.ws:
                self._send_raw({"command": "logout"})
                self.ws.close()
        except Exception:
            pass
        finally:
            self.connected = False
            self.ws = None

    def _send_raw(self, cmd):
        try:
            with self._lock:
                self.ws.send(json.dumps(cmd))
                return json.loads(self.ws.recv())
        except Exception as e:
            return {"status": False, "error": str(e)}

    def _send(self, command, arguments=None):
        if not self.connected:
            return None
        cmd = {"command": command}
        if arguments:
            cmd["arguments"] = arguments
        return self._send_raw(cmd)

    def _fetch_account_info(self):
        resp = self._send("getCurrentUserData")
        if resp and resp.get("status"):
            self.account_info = resp.get("returnData", {})

    def get_balance(self):
        resp = self._send("getMarginLevel")
        if resp and resp.get("status"):
            d = resp.get("returnData", {})
            return {
                "balance":     round(d.get("balance", 0), 2),
                "equity":      round(d.get("equity", 0), 2),
                "margin":      round(d.get("margin", 0), 2),
                "free_margin": round(d.get("margin_free", 0), 2),
                "margin_pct":  round(d.get("margin_level", 0), 1),
            }
        return None

    def get_open_trades(self):
        resp = self._send("getTrades", {"openedOnly": True})
        if resp and resp.get("status"):
            return resp.get("returnData", [])
        return []

    def get_symbol_price(self, symbol="US100"):
        resp = self._send("getSymbol", {"symbol": symbol})
        if resp and resp.get("status"):
            d = resp.get("returnData", {})
            return {
                "bid":    d.get("bid", 0),
                "ask":    d.get("ask", 0),
                "spread": round(d.get("ask", 0) - d.get("bid", 0), 2),
            }
        return None

    def get_candles(self, symbol="US100", period=60, count=100):
        end   = int(time.time() * 1000)
        start = end - (count * period * 60 * 1000)
        resp  = self._send("getChartRangeRequest", {
            "info": {"symbol": symbol, "period": period, "start": start, "end": end}
        })
        if resp and resp.get("status"):
            return resp.get("returnData", {}).get("rateInfos", [])
        return []

    def calculate_margin(self, symbol, volume):
        resp = self._send("getMarginTrade", {"symbol": symbol, "volume": volume})
        if resp and resp.get("status"):
            return resp.get("returnData", {}).get("margin", 0)
        return None

    def open_trade(self, symbol, direction, volume, sl=0.0, tp=0.0, comment="NQ100_AI"):
        """
        Otwórz pozycję — TYLKO po ręcznym potwierdzeniu użytkownika.
        direction: "BUY" lub "SELL"
        Zwraca: (True, order_id) lub (False, komunikat)
        """
        if not self.connected:
            return False, "Brak połączenia z XTB"
        cmd_code = 0 if direction.upper() == "BUY" else 1
        prices = self.get_symbol_price(symbol)
        if not prices:
            return False, "Nie można pobrać aktualnej ceny"
        price = prices["ask"] if cmd_code == 0 else prices["bid"]
        resp = self._send_raw({
            "command": "tradeTransaction",
            "arguments": {
                "tradeTransInfo": {
                    "cmd": cmd_code, "customComment": comment,
                    "expiration": 0, "offset": 0, "order": 0,
                    "price": price, "sl": sl, "symbol": symbol,
                    "tp": tp, "type": 0, "volume": volume
                }
            }
        })
        if resp and resp.get("status") is True:
            order_id = resp.get("returnData", {}).get("order", "—")
            return True, order_id
        return False, resp.get("errorDescr", resp.get("errorCode", "Nieznany błąd"))

    def close_trade(self, trade_id, symbol, volume, direction):
        """Zamknij otwartą pozycję."""
        if not self.connected:
            return False, "Brak połączenia z XTB"
        cmd_code = 0 if direction.upper() == "BUY" else 1
        prices = self.get_symbol_price(symbol)
        price  = prices["ask"] if cmd_code == 0 else prices["bid"] if prices else 0
        resp = self._send_raw({
            "command": "tradeTransaction",
            "arguments": {
                "tradeTransInfo": {
                    "cmd": cmd_code, "order": trade_id,
                    "price": price, "symbol": symbol,
                    "type": 2, "volume": volume,
                    "sl": 0, "tp": 0, "expiration": 0,
                    "offset": 0, "customComment": "NQ100_CLOSE"
                }
            }
        })
        if resp and resp.get("status") is True:
            return True, resp.get("returnData", {}).get("order", "—")
        return False, resp.get("errorDescr", "Błąd zamknięcia")
