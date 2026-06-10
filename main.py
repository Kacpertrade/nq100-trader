"""
NQ100 CFD Intelligence Dashboard v2
+ Wykres świecowy (candlestick)
+ Alerty dźwiękowe (BUY/SELL)
+ Historia sygnałów do CSV
+ Składanie zleceń XTB (z ręcznym potwierdzeniem)
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import time
import queue
from datetime import datetime

from modules.market_data   import MarketData
from modules.signal_engine import SignalEngine
from modules.news_feed     import NewsFeed
from modules.xtb_client    import XTBClient
from modules.sound_alerts  import SoundAlerts
from modules.signal_history import SignalHistory
from modules.chart_window  import CandlestickWindow
from modules.order_confirm import OrderConfirmWindow
from modules.history_window import HistoryWindow
from modules.auto_updater  import AutoUpdater

import json, os
_ver_file = os.path.join(os.path.dirname(__file__), "version.json")
try:
    with open(_ver_file, encoding="utf-8") as _f:
        APP_VERSION = json.load(_f).get("version", "2.0.0")
except Exception:
    APP_VERSION = "2.0.0"

BG       = "#0d1117"
PANEL    = "#161b22"
BORDER   = "#30363d"
TEXT     = "#e6edf3"
TEXT_MUT = "#8b949e"
GREEN    = "#3fb950"
RED      = "#f85149"
YELLOW   = "#d29922"
BLUE     = "#58a6ff"
FONT_M   = ("Segoe UI", 10)
FONT_S   = ("Segoe UI", 9)
FONT_L   = ("Segoe UI", 13, "bold")
FONT_MON = ("Consolas", 10)


class TradingApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"NQ100 CFD Intelligence v{APP_VERSION}  |  Auto-Update + XTB + Wykresy")
        self.geometry("1440x940")
        self.minsize(1100, 700)
        self.configure(bg=BG)

        self.market   = MarketData()
        self.signals  = SignalEngine()
        self.news     = NewsFeed()
        self.xtb      = XTBClient()
        self.sound    = SoundAlerts()
        self.history  = SignalHistory()
        self.updater  = AutoUpdater(APP_VERSION)

        self.update_queue  = queue.Queue()
        self.running       = True
        self.xtb_connected = False
        self._last_signal  = None
        self._last_market  = {}
        self._last_sig_data = {}

        self._build_ui()
        self._start_workers()
        self.after(500, self._process_queue)

    # ─── UI ──────────────────────────────────────────────────────────────────

    def _build_ui(self):
        self._build_topbar()
        self._build_menubar()

        self.status_var = tk.StringVar(value="Uruchamianie...")
        tk.Label(self, textvariable=self.status_var, font=FONT_S,
                 bg=BG, fg=TEXT_MUT, anchor="w").pack(fill="x", padx=12, pady=1)

        main = tk.Frame(self, bg=BG)
        main.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        left = tk.Frame(main, bg=BG, width=310)
        left.pack(side="left", fill="y", padx=(0, 5))
        left.pack_propagate(False)
        self._build_signal_panel(left)
        self._build_indicators_panel(left)
        self._build_xtb_account_panel(left)

        center = tk.Frame(main, bg=BG)
        center.pack(side="left", fill="both", expand=True, padx=5)
        self._build_metrics_bar(center)
        self._build_order_panel(center)
        self._build_cfd_table(center)
        self._build_log_panel(center)

        right = tk.Frame(main, bg=BG, width=330)
        right.pack(side="right", fill="y", padx=(5, 0))
        right.pack_propagate(False)
        self._build_news_panel(right)
        self._build_sector_panel(right)

    def _build_topbar(self):
        top = tk.Frame(self, bg=PANEL, height=50)
        top.pack(fill="x")
        top.pack_propagate(False)

        tk.Label(top, text="NQ100 CFD Intelligence  v2",
                 font=("Segoe UI", 13, "bold"), bg=PANEL, fg=TEXT).pack(side="left", padx=14, pady=12)

        self.live_lbl = tk.Label(top, text="● LIVE", font=FONT_S, bg=PANEL, fg=GREEN)
        self.live_lbl.pack(side="left", padx=2)

        self.time_lbl = tk.Label(top, text="", font=FONT_MON, bg=PANEL, fg=TEXT_MUT)
        self.time_lbl.pack(side="left", padx=10)

        # Buttons right side
        for text, cmd, fg in [
            ("📊 Wykres", self._open_chart, BLUE),
            ("📋 Historia", self._open_history, TEXT_MUT),
            ("🔄 Aktualizuj", self._open_update_window, BLUE),
            ("⟳ Odśwież", self._manual_refresh, TEXT),
        ]:
            tk.Button(top, text=text, font=FONT_S, bg="#21262d", fg=fg,
                      relief="flat", padx=10, pady=4, cursor="hand2",
                      command=cmd).pack(side="right", padx=3, pady=10)

        self.xtb_btn = tk.Button(top, text="XTB: Rozłączony", font=FONT_S,
                                  bg="#21262d", fg=RED, relief="flat",
                                  padx=10, pady=4, cursor="hand2",
                                  command=self._toggle_xtb)
        self.xtb_btn.pack(side="right", padx=3, pady=10)

    def _build_menubar(self):
        bar = tk.Frame(self, bg="#0d1117", height=30)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        self.sound_var = tk.BooleanVar(value=True)
        tk.Checkbutton(bar, text="🔊 Alerty dźwiękowe", variable=self.sound_var,
                       bg=BG, fg=TEXT_MUT, selectcolor=BG, activebackground=BG,
                       font=FONT_S, command=self._toggle_sound).pack(side="left", padx=12)

        self.autolog_var = tk.BooleanVar(value=True)
        tk.Checkbutton(bar, text="💾 Auto-zapis do CSV", variable=self.autolog_var,
                       bg=BG, fg=TEXT_MUT, selectcolor=BG, activebackground=BG,
                       font=FONT_S).pack(side="left", padx=6)

        csv_path = self.history.filepath
        tk.Label(bar, text=f"CSV: {csv_path}", font=("Segoe UI", 8),
                 bg=BG, fg=TEXT_MUT).pack(side="left", padx=8)

    def _card(self, parent, title, height=None):
        frame = tk.Frame(parent, bg=PANEL, highlightbackground=BORDER,
                         highlightthickness=1)
        frame.pack(fill="x", pady=3)
        if height:
            frame.pack_propagate(False)
            frame.configure(height=height)
        tk.Label(frame, text=title.upper(), font=("Segoe UI", 8, "bold"),
                 bg=PANEL, fg=TEXT_MUT).pack(anchor="w", padx=10, pady=(7, 2))
        tk.Frame(frame, bg=BORDER, height=1).pack(fill="x", padx=10)
        return frame

    def _build_signal_panel(self, parent):
        card = self._card(parent, "Sygnał AI — Nasdaq 100 CFD", height=170)
        inner = tk.Frame(card, bg=PANEL)
        inner.pack(fill="both", expand=True, padx=10, pady=8)

        self.signal_lbl  = tk.Label(inner, text="—", font=("Segoe UI", 26, "bold"),
                                     bg=PANEL, fg=TEXT)
        self.signal_lbl.pack()
        self.signal_conf = tk.Label(inner, text="Ładowanie...", font=FONT_S,
                                     bg=PANEL, fg=TEXT_MUT)
        self.signal_conf.pack()

        bf = tk.Frame(inner, bg=PANEL)
        bf.pack(fill="x", pady=(8, 2))
        tk.Label(bf, text="Siła sygnału:", font=FONT_S, bg=PANEL, fg=TEXT_MUT).pack(side="left")
        self.strength_pct = tk.Label(bf, text="0%", font=FONT_S, bg=PANEL, fg=GREEN)
        self.strength_pct.pack(side="right")

        self.strength_canvas = tk.Canvas(inner, height=6, bg="#21262d",
                                          highlightthickness=0)
        self.strength_canvas.pack(fill="x")

    def _build_indicators_panel(self, parent):
        card = self._card(parent, "Wskaźniki techniczne")
        grid = tk.Frame(card, bg=PANEL)
        grid.pack(fill="x", padx=10, pady=8)
        self.ind_vars = {}
        for i, (name, key) in enumerate([
            ("RSI (14)","rsi"), ("MACD","macd"),
            ("EMA 50/200","ema"), ("Bollinger","bb"),
            ("ATR (14)","atr"), ("Stochastic","stoch"),
        ]):
            row, col = i // 2, i % 2
            f = tk.Frame(grid, bg="#0d1117", padx=8, pady=5)
            f.grid(row=row, column=col, padx=3, pady=3, sticky="ew")
            grid.columnconfigure(col, weight=1)
            tk.Label(f, text=name, font=FONT_S, bg="#0d1117", fg=TEXT_MUT).pack(anchor="w")
            vl = tk.Label(f, text="—", font=("Segoe UI", 11, "bold"), bg="#0d1117", fg=TEXT)
            vl.pack(anchor="w")
            sl = tk.Label(f, text="—", font=("Segoe UI", 8), bg="#0d1117", fg=TEXT_MUT)
            sl.pack(anchor="w")
            self.ind_vars[key] = (vl, sl)

    def _build_xtb_account_panel(self, parent):
        card = self._card(parent, "XTB xStation — konto")
        inner = tk.Frame(card, bg=PANEL)
        inner.pack(fill="x", padx=10, pady=8)

        cf = tk.Frame(inner, bg=PANEL)
        cf.pack(fill="x")
        tk.Label(cf, text="Login:", font=FONT_S, bg=PANEL, fg=TEXT_MUT).grid(row=0, column=0, sticky="w", pady=3)
        self.xtb_login = tk.Entry(cf, font=FONT_S, bg="#0d1117", fg=TEXT,
                                   insertbackground=TEXT, relief="flat", bd=4, width=18)
        self.xtb_login.grid(row=0, column=1, padx=8, pady=3, sticky="ew")

        tk.Label(cf, text="Hasło:", font=FONT_S, bg=PANEL, fg=TEXT_MUT).grid(row=1, column=0, sticky="w", pady=3)
        self.xtb_pass = tk.Entry(cf, font=FONT_S, bg="#0d1117", fg=TEXT,
                                  insertbackground=TEXT, relief="flat", bd=4, show="*", width=18)
        self.xtb_pass.grid(row=1, column=1, padx=8, pady=3, sticky="ew")
        cf.columnconfigure(1, weight=1)

        mf = tk.Frame(inner, bg=PANEL)
        mf.pack(fill="x", pady=(4,0))
        tk.Label(mf, text="Tryb:", font=FONT_S, bg=PANEL, fg=TEXT_MUT).pack(side="left")
        self.xtb_mode = ttk.Combobox(mf, values=["Demo","Real"],
                                      width=7, state="readonly", font=FONT_S)
        self.xtb_mode.set("Demo")
        self.xtb_mode.pack(side="left", padx=8)

        self.xtb_status_lbl = tk.Label(inner, text="● Rozłączony", font=FONT_S,
                                        bg=PANEL, fg=RED)
        self.xtb_status_lbl.pack(anchor="w", pady=(6,2))

        # Saldo konta
        self.bal_lbl = tk.Label(inner, text="", font=FONT_S, bg=PANEL, fg=TEXT_MUT)
        self.bal_lbl.pack(anchor="w")

    def _build_order_panel(self, parent):
        card = self._card(parent, "Zlecenie XTB — ręczne potwierdzenie")
        inner = tk.Frame(card, bg=PANEL)
        inner.pack(fill="x", padx=10, pady=8)

        btn_frame = tk.Frame(inner, bg=PANEL)
        btn_frame.pack(fill="x")

        self.buy_btn = tk.Button(btn_frame, text="▲  OTWÓRZ BUY LONG",
                                  font=("Segoe UI", 10, "bold"),
                                  bg="#0f2d1a", fg=GREEN, relief="flat",
                                  padx=12, pady=8, cursor="hand2",
                                  command=lambda: self._open_order("BUY"),
                                  state="disabled")
        self.buy_btn.pack(side="left", expand=True, fill="x", padx=(0,4))

        self.sell_btn = tk.Button(btn_frame, text="▼  OTWÓRZ SELL SHORT",
                                   font=("Segoe UI", 10, "bold"),
                                   bg="#2d0f0f", fg=RED, relief="flat",
                                   padx=12, pady=8, cursor="hand2",
                                   command=lambda: self._open_order("SELL"),
                                   state="disabled")
        self.sell_btn.pack(side="right", expand=True, fill="x", padx=(4,0))

        self.order_info = tk.Label(inner,
                                    text="Połącz z XTB aby aktywować składanie zleceń",
                                    font=("Segoe UI", 8), bg=PANEL, fg=TEXT_MUT)
        self.order_info.pack(pady=(6,0))

    def _build_metrics_bar(self, parent):
        frame = tk.Frame(parent, bg=BG)
        frame.pack(fill="x", pady=(0,5))
        self.metric_widgets = {}
        for label, key in [
            ("NQ100","nq_price"), ("Zmiana","nq_change"),
            ("%","nq_pct"), ("Wolumen","nq_vol"),
            ("VIX","vix"), ("Sentyment","sentiment"),
        ]:
            f = tk.Frame(frame, bg=PANEL, padx=10, pady=7,
                         highlightbackground=BORDER, highlightthickness=1)
            f.pack(side="left", fill="both", expand=True, padx=2)
            tk.Label(f, text=label, font=("Segoe UI", 8), bg=PANEL, fg=TEXT_MUT).pack(anchor="w")
            v = tk.Label(f, text="—", font=("Segoe UI", 15, "bold"), bg=PANEL, fg=TEXT)
            v.pack(anchor="w")
            self.metric_widgets[key] = v

    def _build_cfd_table(self, parent):
        card = self._card(parent, "Kontrakty CFD — przegląd rynku")
        frame = tk.Frame(card, bg=PANEL)
        frame.pack(fill="both", expand=True, padx=10, pady=8)

        cols = ("Instrument","Cena","Zmiana","% Zmiana","Sygnał","Pewność")
        self.cfd_tree = ttk.Treeview(frame, columns=cols, show="headings", height=7)
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background=PANEL, foreground=TEXT,
                         fieldbackground=PANEL, rowheight=26, font=FONT_S)
        style.configure("Treeview.Heading", background="#21262d",
                         foreground=TEXT_MUT, font=("Segoe UI", 8, "bold"))
        style.map("Treeview", background=[("selected","#1f6feb")])
        for col, w in zip(cols, [140,100,90,90,90,80]):
            self.cfd_tree.heading(col, text=col)
            self.cfd_tree.column(col, width=w, anchor="center")
        self.cfd_tree.column("Instrument", anchor="w")
        self.cfd_tree.tag_configure("buy",  foreground=GREEN)
        self.cfd_tree.tag_configure("sell", foreground=RED)
        self.cfd_tree.tag_configure("wait", foreground=YELLOW)
        sb = ttk.Scrollbar(frame, orient="vertical", command=self.cfd_tree.yview)
        self.cfd_tree.configure(yscrollcommand=sb.set)
        self.cfd_tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def _build_log_panel(self, parent):
        card = self._card(parent, "Log zdarzeń i alertów")
        self.log_text = scrolledtext.ScrolledText(
            card, height=6, bg="#0d1117", fg=TEXT, font=FONT_MON,
            insertbackground=TEXT, relief="flat", bd=0, wrap="word", state="disabled")
        self.log_text.pack(fill="both", expand=True, padx=10, pady=(4,10))
        for tag, color in [("buy",GREEN),("sell",RED),("warn",YELLOW),("info",BLUE),("muted",TEXT_MUT)]:
            self.log_text.tag_config(tag, foreground=color)

    def _build_news_panel(self, parent):
        card = self._card(parent, "Newsy — wpływ na NQ100")
        self.news_text = scrolledtext.ScrolledText(
            card, height=15, bg="#0d1117", fg=TEXT, font=FONT_S,
            insertbackground=TEXT, relief="flat", bd=0, wrap="word", state="disabled")
        self.news_text.pack(fill="both", expand=True, padx=10, pady=(4,10))
        self.news_text.tag_config("high",  foreground=RED)
        self.news_text.tag_config("med",   foreground=YELLOW)
        self.news_text.tag_config("low",   foreground=GREEN)
        self.news_text.tag_config("title", foreground=TEXT, font=FONT_S)
        self.news_text.tag_config("meta",  foreground=TEXT_MUT, font=("Segoe UI",8))

    def _build_sector_panel(self, parent):
        card = self._card(parent, "Sentyment sektorów NQ100")
        self.sector_frame = tk.Frame(card, bg=PANEL)
        self.sector_frame.pack(fill="x", padx=10, pady=8)

    # ─── Workers ─────────────────────────────────────────────────────────────

    def _start_workers(self):
        threading.Thread(target=self._data_worker,  daemon=True).start()
        threading.Thread(target=self._news_worker,  daemon=True).start()
        threading.Thread(target=self._clock_worker, daemon=True).start()

    def _data_worker(self):
        while self.running:
            try:
                self._log("info", "Pobieranie danych (Yahoo Finance)...")
                data = self.market.fetch_all()
                sig  = self.signals.compute(data)
                self.update_queue.put(("market", data, sig))
                self._log("info", f"Zaktualizowano — NQ100: {data.get('nq_price','—')}  Sygnał: {sig.get('action','—')}")
                time.sleep(30)
            except Exception as e:
                self._log("warn", f"Błąd danych: {e}")
                time.sleep(15)

    def _news_worker(self):
        while self.running:
            try:
                items = self.news.fetch()
                self.update_queue.put(("news", items))
                time.sleep(120)
            except Exception as e:
                self._log("warn", f"Błąd newsów: {e}")
                time.sleep(60)

    def _clock_worker(self):
        while self.running:
            self.update_queue.put(("clock", datetime.now().strftime("%Y-%m-%d  %H:%M:%S")))
            time.sleep(1)

    def _process_queue(self):
        try:
            while True:
                item = self.update_queue.get_nowait()
                kind = item[0]
                if kind == "market":
                    self._render_market(item[1], item[2])
                elif kind == "news":
                    self._render_news(item[1])
                elif kind == "clock":
                    self.time_lbl.config(text=item[1])
                elif kind == "log":
                    self._write_log(item[1], item[2])
        except queue.Empty:
            pass
        if self.running:
            self.after(200, self._process_queue)

    # ─── Render ──────────────────────────────────────────────────────────────

    def _render_market(self, data, sig):
        self._last_market   = data
        self._last_sig_data = sig

        nq  = data.get("nq_price", 0)
        ch  = data.get("nq_change", 0)
        pct = data.get("nq_pct", 0)
        vix = data.get("vix", 0)
        vol = data.get("nq_vol", 1.0)

        c = GREEN if ch >= 0 else RED
        self.metric_widgets["nq_price"].config(text=f"{nq:,.1f}", fg=TEXT)
        self.metric_widgets["nq_change"].config(text=f"{'+' if ch>=0 else ''}{ch:.1f}", fg=c)
        self.metric_widgets["nq_pct"].config(text=f"{'+' if pct>=0 else ''}{pct:.2f}%", fg=c)
        self.metric_widgets["nq_vol"].config(text=f"{vol:.2f}x", fg=GREEN if vol>1 else TEXT_MUT)
        self.metric_widgets["vix"].config(text=f"{vix:.1f}", fg=RED if vix>20 else GREEN)

        sent = sig.get("sentiment","—")
        sc   = GREEN if "Bycze" in sent else RED if "Niedź" in sent else YELLOW
        self.metric_widgets["sentiment"].config(text=sent, fg=sc)

        action = sig.get("action","CZEKAJ")
        conf   = sig.get("confidence", 0)
        bull   = sig.get("bull_score", 50)
        sig_c  = GREEN if action=="BUY LONG" else RED if action=="SELL SHORT" else YELLOW

        self.signal_lbl.config(text=action, fg=sig_c)
        self.signal_conf.config(text=f"Pewność: {conf}%  |  Siła byków: {bull}/100")
        self.strength_pct.config(text=f"{conf}%", fg=sig_c)

        self.strength_canvas.update_idletasks()
        w = self.strength_canvas.winfo_width()
        if w > 1:
            self.strength_canvas.delete("all")
            fw = int(w * conf / 100)
            if fw > 0:
                self.strength_canvas.create_rectangle(0, 0, fw, 6, fill=sig_c, outline="")

        # Indicators
        inds = sig.get("indicators", {})
        for key, (vl, sl) in self.ind_vars.items():
            v = inds.get(key, {})
            val_str = str(v.get("value","—")) if isinstance(v, dict) else "—"
            s_str   = v.get("signal","—")    if isinstance(v, dict) else "—"
            vl.config(text=val_str)
            s_color = GREEN if any(x in s_str for x in ["Bycze","Wzrost","Powyżej","Buy"]) else \
                      RED   if any(x in s_str for x in ["Niedź","Spadek","Poniżej","Sell"]) else TEXT_MUT
            sl.config(text=s_str, fg=s_color)

        # CFD table
        for item in self.cfd_tree.get_children():
            self.cfd_tree.delete(item)
        for row in data.get("cfds", []):
            tag = "buy" if row[4]=="BUY" else "sell" if row[4]=="SELL" else "wait"
            self.cfd_tree.insert("", "end", values=row, tags=(tag,))

        # Sectors
        for w in self.sector_frame.winfo_children():
            w.destroy()
        for sec in data.get("sectors", []):
            nm, bull_s = sec["name"], sec["bull"]
            rf = tk.Frame(self.sector_frame, bg=PANEL)
            rf.pack(fill="x", pady=2)
            tk.Label(rf, text=nm, font=FONT_S, bg=PANEL, fg=TEXT_MUT,
                     width=20, anchor="w").pack(side="left")
            bb = tk.Frame(rf, bg="#21262d", height=7, width=110)
            bb.pack(side="left", padx=(4,6))
            bb.pack_propagate(False)
            fc = GREEN if bull_s>60 else RED if bull_s<40 else YELLOW
            fw2 = int(110 * bull_s / 100)
            tk.Frame(bb, bg=fc, height=7, width=fw2).place(x=0, y=0)
            tk.Label(rf, text=f"{bull_s}%", font=FONT_S, bg=PANEL,
                     fg=fc, width=4).pack(side="left")

        # ── Dźwięk + Historia ──
        if action != self._last_signal:
            if action == "BUY LONG":
                self.sound.play_buy()
                self._log("buy", f"▲ NOWY SYGNAŁ BUY LONG | Pewność: {conf}% | NQ100: {nq:,.1f}")
            elif action == "SELL SHORT":
                self.sound.play_sell()
                self._log("sell", f"▼ NOWY SYGNAŁ SELL SHORT | Pewność: {conf}% | NQ100: {nq:,.1f}")
            self._last_signal = action

        if self.autolog_var.get():
            self.history.log(sig, data)

        self.status_var.set(
            f"Ostatnia aktualizacja: {datetime.now().strftime('%H:%M:%S')}  |  "
            f"NQ100: {nq:,.1f}  |  Sygnał: {action}  |  Pewność: {conf}%"
        )

        # Aktualizuj saldo XTB
        if self.xtb_connected:
            threading.Thread(target=self._update_balance, daemon=True).start()

    def _render_news(self, items):
        self.news_text.config(state="normal")
        self.news_text.delete("1.0","end")
        for item in items:
            imp = item.get("impact","low")
            lbl = {"high":"[WYSOKI] ","med":"[ŚREDNI] ","low":"[NISKI]  "}.get(imp,"")
            self.news_text.insert("end", lbl, imp)
            self.news_text.insert("end", item.get("title","") + "\n", "title")
            self.news_text.insert("end",
                f"  {item.get('source','')} · {item.get('time','')} · {item.get('sentiment','')}\n\n",
                "meta")
        self.news_text.config(state="disabled")

    # ─── XTB ─────────────────────────────────────────────────────────────────

    def _toggle_xtb(self):
        if self.xtb_connected:
            self.xtb.disconnect()
            self.xtb_connected = False
            self.xtb_btn.config(text="XTB: Rozłączony", fg=RED)
            self.xtb_status_lbl.config(text="● Rozłączony", fg=RED)
            self.buy_btn.config(state="disabled")
            self.sell_btn.config(state="disabled")
            self.order_info.config(text="Połącz z XTB aby aktywować składanie zleceń")
            self._log("warn","Rozłączono z XTB xStation")
        else:
            login = self.xtb_login.get().strip()
            pwd   = self.xtb_pass.get().strip()
            mode  = self.xtb_mode.get().lower()
            if not login or not pwd:
                messagebox.showerror("XTB","Podaj login i hasło XTB!")
                return
            self._log("info",f"Łączę z XTB ({mode})...")
            threading.Thread(target=self._connect_xtb, args=(login,pwd,mode), daemon=True).start()

    def _connect_xtb(self, login, pwd, mode):
        ok, msg = self.xtb.connect(login, pwd, mode)
        if ok:
            self.xtb_connected = True
            self.update_queue.put(("log","buy",f"✓ Połączono z XTB xStation ({mode})"))
            self.xtb_btn.config(text=f"XTB: Połączony ({mode})", fg=GREEN)
            self.xtb_status_lbl.config(text=f"● Połączony — {mode}", fg=GREEN)
            self.buy_btn.config(state="normal")
            self.sell_btn.config(state="normal")
            self.order_info.config(
                text=f"Tryb: {mode.upper()} — każde zlecenie wymaga ręcznego potwierdzenia",
                fg=YELLOW if mode=="real" else GREEN)
            self.sound.play_connected()
            self._update_balance()
        else:
            self.update_queue.put(("log","warn",f"✗ Błąd XTB: {msg}"))

    def _update_balance(self):
        bal = self.xtb.get_balance()
        if bal:
            self.bal_lbl.config(
                text=f"Saldo: {bal['balance']} | Equity: {bal['equity']} | Wolna marża: {bal['free_margin']} USD",
                fg=TEXT_MUT)

    def _open_order(self, direction):
        if not self.xtb_connected:
            messagebox.showwarning("XTB","Połącz z XTB przed składaniem zleceń!")
            return

        bal = self.xtb.get_balance()
        nq_price = self._last_market.get("nq_price", 0)

        win = OrderConfirmWindow(self, self.xtb, direction, nq_price, bal)
        self.wait_window(win)

        if win.confirmed and win.order_params:
            p = win.order_params
            self._log("info",
                f"Składam zlecenie: {p['direction']} {p['volume']} lot {p['symbol']} "
                f"SL={p['sl']} TP={p['tp']}")
            threading.Thread(
                target=self._execute_order, args=(p,), daemon=True
            ).start()

    def _execute_order(self, params):
        ok, result = self.xtb.open_trade(
            symbol=params["symbol"],
            direction=params["direction"],
            volume=params["volume"],
            sl=params["sl"],
            tp=params["tp"],
            comment=params["comment"],
        )
        if ok:
            self.update_queue.put(("log","buy",
                f"✓ Zlecenie wykonane! Order ID: {result} | "
                f"{params['direction']} {params['volume']} lot {params['symbol']}"))
            self.sound.play_order_confirm()
            self.history.log(
                self._last_sig_data, self._last_market,
                note=f"ZLECENIE: {params['direction']} {params['volume']} lot {params['symbol']}"
            )
        else:
            self.update_queue.put(("log","warn", f"✗ Błąd zlecenia: {result}"))

    # ─── Okna pomocnicze ─────────────────────────────────────────────────────

    def _open_chart(self):
        CandlestickWindow(self, self.market)

    def _open_history(self):
        HistoryWindow(self, self.history)

    def _manual_refresh(self):
        threading.Thread(target=self._single_refresh, daemon=True).start()

    def _single_refresh(self):
        try:
            data = self.market.fetch_all()
            sig  = self.signals.compute(data)
            self.update_queue.put(("market", data, sig))
        except Exception as e:
            self._log("warn", f"Błąd odświeżania: {e}")

    def _toggle_sound(self):
        self.sound.enabled = self.sound_var.get()
        state = "włączone" if self.sound.enabled else "wyłączone"
        self._log("info", f"Alerty dźwiękowe: {state}")

    # ─── Log ─────────────────────────────────────────────────────────────────

    def _log(self, tag, msg):
        self.update_queue.put(("log", tag, msg))

    def _write_log(self, tag, msg):
        self.log_text.config(state="normal")
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert("end", f"[{ts}] ", "muted")
        self.log_text.insert("end", msg + "\n", tag)
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def on_close(self):
        self.running = False
        if self.xtb_connected:
            self.xtb.disconnect()
        self.destroy()


if __name__ == "__main__":
    app = TradingApp()
    app.protocol("WM_DELETE_WINDOW", app.on_close)
    app.mainloop()


    # ─── Auto-updater window ──────────────────────────────────────────────────

    def _open_update_window(self):
        UpdateWindow(self, self.updater)

    def _check_update_on_start(self):
        """Cicha kontrola przy starcie — tylko powiadomienie."""
        available, new_ver, info = self.updater.check_for_update()
        if available:
            self._log("info", f"🔄 Dostępna aktualizacja v{new_ver} — kliknij 'Aktualizuj' w górnym pasku")


class UpdateWindow(tk.Toplevel):
    def __init__(self, parent, updater):
        super().__init__(parent)
        self.title("Aktualizacja aplikacji")
        self.geometry("500x400")
        self.configure(bg=BG)
        self.updater = updater
        self._build()
        self.after(200, self._check)

    def _build(self):
        tk.Label(self, text="🔄  Auto-Updater", font=("Segoe UI", 13, "bold"),
                 bg=BG, fg=TEXT).pack(pady=(18, 4))
        tk.Label(self, text=f"Aktualna wersja: v{self.updater.current_version}",
                 font=FONT_S, bg=BG, fg=TEXT_MUT).pack()

        self.status_lbl = tk.Label(self, text="Sprawdzam GitHub...",
                                    font=FONT_S, bg=BG, fg=BLUE)
        self.status_lbl.pack(pady=(12, 4))

        self.info_text = tk.Text(self, height=8, bg=PANEL, fg=TEXT,
                                  font=FONT_MON, relief="flat", bd=0,
                                  state="disabled", wrap="word")
        self.info_text.pack(fill="both", expand=True, padx=20, pady=8)

        self.progress = ttk.Progressbar(self, mode="indeterminate", length=460)
        self.progress.pack(padx=20, pady=(0, 8))

        btn_frame = tk.Frame(self, bg=BG)
        btn_frame.pack(fill="x", padx=20, pady=(0, 16))

        self.update_btn = tk.Button(btn_frame, text="⬇  Pobierz i zainstaluj",
                                     font=("Segoe UI", 10, "bold"),
                                     bg="#0f2d1a", fg=GREEN, relief="flat",
                                     padx=14, pady=8, cursor="hand2",
                                     state="disabled",
                                     command=self._do_update)
        self.update_btn.pack(side="left", expand=True, fill="x", padx=(0, 6))

        tk.Button(btn_frame, text="✕ Zamknij", font=FONT_S,
                  bg="#21262d", fg=TEXT_MUT, relief="flat",
                  padx=14, pady=8, cursor="hand2",
                  command=self.destroy).pack(side="right", expand=True, fill="x")

    def _log_info(self, text):
        self.info_text.config(state="normal")
        self.info_text.insert("end", text + "\n")
        self.info_text.see("end")
        self.info_text.config(state="disabled")

    def _check(self):
        self.progress.start(12)
        threading.Thread(target=self._do_check, daemon=True).start()

    def _do_check(self):
        available, new_ver, info = self.updater.check_for_update()
        self.after(0, lambda: self._show_check_result(available, new_ver, info))

    def _show_check_result(self, available, new_ver, info):
        self.progress.stop()
        if available:
            self.status_lbl.config(
                text=f"✓ Dostępna aktualizacja: v{new_ver}", fg=GREEN)
            self._log_info(f"Nowa wersja: {new_ver}")
            self._log_info(f"Co nowego:\n{info}")
            self._log_info("\nKliknij 'Pobierz i zainstaluj' aby zaktualizować.")
            self._log_info("Kopia zapasowa zostanie wykonana automatycznie.")
            self.update_btn.config(state="normal")
        else:
            self.status_lbl.config(text="✓ Aplikacja jest aktualna", fg=GREEN)
            self._log_info(info)
            self._log_info(f"\nWersja: {self.updater.current_version}")

    def _do_update(self):
        self.update_btn.config(state="disabled")
        self.progress.start(10)

        def on_progress(msg):
            self.after(0, lambda: self._log_info(msg))
            self.after(0, lambda: self.status_lbl.config(text=msg, fg=BLUE))

        def on_done(success, msg):
            self.after(0, lambda: self._finish(success, msg))

        self.updater.update_async(on_progress=on_progress, on_done=on_done)

    def _finish(self, success, msg):
        self.progress.stop()
        self._log_info("\n" + msg)
        if success:
            self.status_lbl.config(text="✓ Aktualizacja zakończona!", fg=GREEN)
            from tkinter import messagebox
            messagebox.showinfo("Aktualizacja",
                "Aktualizacja pobrana!\n\nZamknij i uruchom ponownie aplikację\naby zastosować zmiany.",
                parent=self)
        else:
            self.status_lbl.config(text="✗ Błąd aktualizacji", fg=RED)
