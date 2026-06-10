"""
Moduł alertów dźwiękowych
Generuje dźwięki dla sygnałów BUY/SELL bez zewnętrznych plików audio
"""

import threading
import time

try:
    import winsound
    WINSOUND_OK = True
except ImportError:
    WINSOUND_OK = False


class SoundAlerts:

    def __init__(self):
        self.enabled = True
        self.last_signal = None   # unikaj powtarzania tego samego sygnału
        self.cooldown = 60        # sekundy między alertami tego samego typu
        self._last_times = {}

    def _can_play(self, key):
        now = time.time()
        if now - self._last_times.get(key, 0) > self.cooldown:
            self._last_times[key] = now
            return True
        return False

    def play_buy(self):
        """Trzy rosnące tony — sygnał BUY."""
        if not self.enabled or not self._can_play("buy"):
            return
        threading.Thread(target=self._play_buy_sound, daemon=True).start()

    def play_sell(self):
        """Trzy opadające tony — sygnał SELL."""
        if not self.enabled or not self._can_play("sell"):
            return
        threading.Thread(target=self._play_sell_sound, daemon=True).start()

    def play_alert(self):
        """Pojedynczy alert — ważny news."""
        if not self.enabled or not self._can_play("alert"):
            return
        threading.Thread(target=self._play_alert_sound, daemon=True).start()

    def play_connected(self):
        """Dwa tony — połączono z XTB."""
        threading.Thread(target=self._play_connected_sound, daemon=True).start()

    def play_order_confirm(self):
        """Krótki sygnał potwierdzenia zlecenia."""
        threading.Thread(target=self._play_order_sound, daemon=True).start()

    def _play_buy_sound(self):
        if WINSOUND_OK:
            for freq in [600, 800, 1000]:
                winsound.Beep(freq, 120)
                time.sleep(0.05)
        else:
            self._fallback_beep()

    def _play_sell_sound(self):
        if WINSOUND_OK:
            for freq in [1000, 800, 600]:
                winsound.Beep(freq, 120)
                time.sleep(0.05)
        else:
            self._fallback_beep()

    def _play_alert_sound(self):
        if WINSOUND_OK:
            winsound.Beep(880, 200)
            time.sleep(0.1)
            winsound.Beep(880, 200)
        else:
            self._fallback_beep()

    def _play_connected_sound(self):
        if WINSOUND_OK:
            winsound.Beep(700, 100)
            time.sleep(0.05)
            winsound.Beep(900, 150)
        else:
            self._fallback_beep()

    def _play_order_sound(self):
        if WINSOUND_OK:
            winsound.Beep(1200, 80)
            time.sleep(0.04)
            winsound.Beep(1400, 120)
        else:
            self._fallback_beep()

    def _fallback_beep(self):
        """Fallback dla non-Windows — print bell."""
        print("\a", end="", flush=True)
