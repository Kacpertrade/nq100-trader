"""
Okno podglądu historii sygnałów
"""

import tkinter as tk
from tkinter import ttk
import os

BG    = "#0d1117"
PANEL = "#161b22"
BORDER= "#30363d"
TEXT  = "#e6edf3"
TEXT_M= "#8b949e"
GREEN = "#3fb950"
RED   = "#f85149"
YELLOW= "#d29922"


class HistoryWindow(tk.Toplevel):
    def __init__(self, parent, history_module):
        super().__init__(parent)
        self.title("Historia sygnałów")
        self.geometry("1100x500")
        self.configure(bg=BG)
        self.hist = history_module
        self._build_ui()
        self._load()

    def _build_ui(self):
        bar = tk.Frame(self, bg=PANEL, height=44)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        tk.Label(bar, text="Historia sygnałów AI",
                 font=("Segoe UI", 11, "bold"), bg=PANEL, fg=TEXT).pack(side="left", padx=12, pady=10)

        tk.Button(bar, text="↻ Odśwież", font=("Segoe UI", 9),
                  bg="#21262d", fg=TEXT, relief="flat", padx=10,
                  command=self._load).pack(side="right", padx=8, pady=8)

        tk.Button(bar, text="📂 Otwórz w Excel", font=("Segoe UI", 9),
                  bg="#21262d", fg=TEXT, relief="flat", padx=10,
                  command=self.hist.open_in_excel).pack(side="right", padx=4, pady=8)

        # Stats row
        self.stats_frame = tk.Frame(self, bg=BG, padx=12, pady=6)
        self.stats_frame.pack(fill="x")

        # Table
        frame = tk.Frame(self, bg=BG)
        frame.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        cols = ("Data/czas", "Sygnał", "Pewność %", "Siła byków",
                "Cena NQ100", "Zmiana %", "VIX", "RSI", "MACD", "Sentyment")
        self.tree = ttk.Treeview(frame, columns=cols, show="headings", height=18)

        style = ttk.Style()
        style.configure("Treeview", background=PANEL, foreground=TEXT,
                         fieldbackground=PANEL, rowheight=24, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", background="#21262d", foreground=TEXT_M,
                         font=("Segoe UI", 8, "bold"))
        style.map("Treeview", background=[("selected", "#1f6feb")])

        widths = [130, 90, 80, 80, 100, 80, 60, 60, 70, 90]
        for col, w in zip(cols, widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w, anchor="center")
        self.tree.column("Data/czas", anchor="w")

        self.tree.tag_configure("buy",  foreground=GREEN)
        self.tree.tag_configure("sell", foreground=RED)
        self.tree.tag_configure("wait", foreground=YELLOW)

        sb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def _load(self):
        rows = self.hist.load_recent(100)

        # Stats
        for w in self.stats_frame.winfo_children():
            w.destroy()
        stats = self.hist.get_stats()
        for label, val, color in [
            ("Wszystkich sygnałów:", stats.get("total", 0), TEXT),
            ("BUY LONG:", stats.get("buy", 0), GREEN),
            ("SELL SHORT:", stats.get("sell", 0), RED),
            ("CZEKAJ:", stats.get("wait", 0), YELLOW),
        ]:
            f = tk.Frame(self.stats_frame, bg=BG)
            f.pack(side="left", padx=16)
            tk.Label(f, text=label, font=("Segoe UI", 9), bg=BG, fg=TEXT_M).pack()
            tk.Label(f, text=str(val), font=("Segoe UI", 14, "bold"), bg=BG, fg=color).pack()

        # Table
        for item in self.tree.get_children():
            self.tree.delete(item)

        for r in reversed(rows):
            sig = r.get("sygnał", "")
            tag = "buy" if sig == "BUY LONG" else "sell" if sig == "SELL SHORT" else "wait"
            self.tree.insert("", "end", values=(
                r.get("data_czas", ""),
                sig,
                r.get("pewność_%", ""),
                r.get("siła_byków", ""),
                r.get("cena_NQ100", ""),
                r.get("zmiana_%", ""),
                r.get("VIX", ""),
                r.get("RSI", ""),
                r.get("MACD", ""),
                r.get("sentyment", ""),
            ), tags=(tag,))
