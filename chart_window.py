"""
Moduł wykresu świecowego (Candlestick)
Osadzony w oknie tkinter przez matplotlib
"""

import tkinter as tk
from tkinter import ttk
import threading

try:
    import matplotlib
    matplotlib.use("TkAgg")
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    import matplotlib.dates as mdates
    import pandas as pd
    MPL_OK = True
except ImportError:
    MPL_OK = False

BG     = "#0d1117"
PANEL  = "#161b22"
BORDER = "#30363d"
TEXT   = "#e6edf3"
TEXT_M = "#8b949e"
GREEN  = "#3fb950"
RED    = "#f85149"
YELLOW = "#d29922"
BLUE   = "#58a6ff"


class CandlestickWindow(tk.Toplevel):
    def __init__(self, parent, market_data_module):
        super().__init__(parent)
        self.title("NQ100 — Wykres świecowy")
        self.geometry("1000x620")
        self.configure(bg=BG)
        self.market = market_data_module
        self.current_interval = tk.StringVar(value="1h")
        self.current_period   = tk.StringVar(value="5d")
        self._build_ui()
        self._load_chart()

    def _build_ui(self):
        # Toolbar
        bar = tk.Frame(self, bg=PANEL, height=44)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        tk.Label(bar, text="NQ100 Futures  |  Wykres świecowy",
                 font=("Segoe UI", 11, "bold"), bg=PANEL, fg=TEXT).pack(side="left", padx=12, pady=10)

        # Interval selector
        tk.Label(bar, text="Interwał:", font=("Segoe UI", 9), bg=PANEL, fg=TEXT_M).pack(side="left", padx=(20,4))
        intervals = ["5m","15m","30m","1h","4h","1d"]
        for iv in intervals:
            btn = tk.Button(bar, text=iv, font=("Segoe UI", 9),
                            bg="#21262d", fg=TEXT, relief="flat", padx=8, pady=3,
                            cursor="hand2",
                            command=lambda i=iv: self._set_interval(i))
            btn.pack(side="left", padx=2, pady=8)

        tk.Label(bar, text="Zakres:", font=("Segoe UI", 9), bg=PANEL, fg=TEXT_M).pack(side="left", padx=(16,4))
        periods = [("1d","1 dzień"),("5d","5 dni"),("1mo","1 miesiąc"),("3mo","3 miesiące")]
        for pv, pl in periods:
            btn = tk.Button(bar, text=pl, font=("Segoe UI", 9),
                            bg="#21262d", fg=TEXT, relief="flat", padx=8, pady=3,
                            cursor="hand2",
                            command=lambda p=pv: self._set_period(p))
            btn.pack(side="left", padx=2, pady=8)

        self.status_lbl = tk.Label(bar, text="Ładowanie...", font=("Segoe UI", 9),
                                    bg=PANEL, fg=TEXT_M)
        self.status_lbl.pack(side="right", padx=12)

        # Chart area
        self.chart_frame = tk.Frame(self, bg=BG)
        self.chart_frame.pack(fill="both", expand=True, padx=6, pady=6)

        if not MPL_OK:
            tk.Label(self.chart_frame,
                     text="Zainstaluj matplotlib:\n\npip install matplotlib",
                     font=("Segoe UI", 12), bg=BG, fg=RED).pack(expand=True)

    def _set_interval(self, iv):
        self.current_interval.set(iv)
        self._load_chart()

    def _set_period(self, p):
        self.current_period.set(p)
        self._load_chart()

    def _load_chart(self):
        if not MPL_OK:
            return
        self.status_lbl.config(text="Pobieranie danych...")
        threading.Thread(target=self._fetch_and_draw, daemon=True).start()

    def _fetch_and_draw(self):
        try:
            interval = self.current_interval.get()
            period   = self.current_period.get()
            df = self.market.fetch_history("NQ=F", period=period, interval=interval)
            if df is None or len(df) < 5:
                self.after(0, lambda: self.status_lbl.config(text="Brak danych"))
                return
            self.after(0, lambda: self._draw_chart(df, interval, period))
        except Exception as e:
            self.after(0, lambda: self.status_lbl.config(text=f"Błąd: {e}"))

    def _draw_chart(self, df, interval, period):
        # Wyczyść poprzedni wykres
        for w in self.chart_frame.winfo_children():
            w.destroy()

        fig = Figure(figsize=(12, 7), facecolor=BG)
        fig.subplots_adjust(left=0.06, right=0.97, top=0.93, bottom=0.12, hspace=0.1)

        # Dwa panele: cena + wolumen
        ax1 = fig.add_subplot(6, 1, (1, 5))
        ax2 = fig.add_subplot(6, 1, 6, sharex=ax1)

        for ax in (ax1, ax2):
            ax.set_facecolor(BG)
            ax.tick_params(colors=TEXT_M, labelsize=8)
            ax.spines[:].set_color(BORDER)
            for spine in ax.spines.values():
                spine.set_linewidth(0.5)

        # ── Świece ────────────────────────────────────────────────────────
        width  = 0.6
        width2 = 0.1

        for i, (idx, row) in enumerate(df.iterrows()):
            o, h, l, c = row["Open"], row["High"], row["Low"], row["Close"]
            color = GREEN if c >= o else RED
            # Korpus
            ax1.bar(i, abs(c - o), bottom=min(o, c), width=width,
                    color=color, alpha=0.9, zorder=2)
            # Knoty
            ax1.plot([i, i], [l, h], color=color, linewidth=0.8, zorder=1)

        # EMA 20 i EMA 50
        close = df["Close"]
        if len(close) >= 20:
            ema20 = close.ewm(span=20).mean()
            ax1.plot(range(len(ema20)), ema20.values, color=BLUE,
                     linewidth=1.2, label="EMA 20", alpha=0.8)
        if len(close) >= 50:
            ema50 = close.ewm(span=50).mean()
            ax1.plot(range(len(ema50)), ema50.values, color=YELLOW,
                     linewidth=1.2, label="EMA 50", alpha=0.8, linestyle="--")

        # Bollinger Bands
        if len(close) >= 20:
            mid   = close.rolling(20).mean()
            sigma = close.rolling(20).std()
            upper = mid + 2 * sigma
            lower = mid - 2 * sigma
            x = range(len(close))
            ax1.plot(x, upper.values, color="#58a6ff", linewidth=0.6, alpha=0.4)
            ax1.plot(x, lower.values, color="#58a6ff", linewidth=0.6, alpha=0.4)
            ax1.fill_between(x, lower.values, upper.values,
                             alpha=0.05, color=BLUE)

        ax1.set_ylabel("Cena", color=TEXT_M, fontsize=9)
        ax1.tick_params(axis="x", labelbottom=False)
        ax1.legend(loc="upper left", fontsize=8,
                   facecolor=PANEL, edgecolor=BORDER, labelcolor=TEXT_M)
        ax1.grid(axis="y", color=BORDER, linewidth=0.4, alpha=0.5)

        # Cena last na osi Y
        last = float(close.iloc[-1])
        ax1.axhline(last, color=TEXT_M, linewidth=0.6, linestyle=":", alpha=0.7)
        ax1.text(len(df) - 0.5, last, f"  {last:,.1f}", color=TEXT_M, fontsize=7, va="center")

        # ── Wolumen ───────────────────────────────────────────────────────
        if "Volume" in df.columns:
            vol_colors = [GREEN if df["Close"].iloc[i] >= df["Open"].iloc[i] else RED
                          for i in range(len(df))]
            ax2.bar(range(len(df)), df["Volume"].values, color=vol_colors, alpha=0.7, width=0.7)
            ax2.set_ylabel("Vol", color=TEXT_M, fontsize=8)
            ax2.yaxis.set_tick_params(labelsize=7)
            ax2.grid(axis="y", color=BORDER, linewidth=0.3, alpha=0.4)

        # X-axis labels (co N świec)
        n = len(df)
        step = max(1, n // 8)
        ticks = list(range(0, n, step))
        labels = []
        for t in ticks:
            try:
                ts = df.index[t]
                if interval in ("1d",):
                    labels.append(str(ts)[:10])
                else:
                    labels.append(str(ts)[5:16])
            except Exception:
                labels.append("")
        ax2.set_xticks(ticks)
        ax2.set_xticklabels(labels, rotation=30, ha="right", fontsize=7, color=TEXT_M)

        # Tytuł
        pct = ((float(close.iloc[-1]) / float(close.iloc[0])) - 1) * 100
        color_t = GREEN if pct >= 0 else RED
        ax1.set_title(
            f"NQ100  |  {interval}  |  {period}  |  "
            f"{last:,.1f}  ({'+' if pct>=0 else ''}{pct:.2f}%)",
            color=TEXT, fontsize=10, loc="left", pad=8
        )

        canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

        self.status_lbl.config(
            text=f"Załadowano {len(df)} świec  |  "
                 f"Ostatnia aktualizacja: {__import__('datetime').datetime.now().strftime('%H:%M:%S')}"
        )
