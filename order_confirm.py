"""
Okno potwierdzenia zlecenia XTB
Wymagane ręczne kliknięcie POTWIERDŹ — aplikacja NIGDY nie składa zleceń automatycznie
"""

import tkinter as tk
from tkinter import ttk

BG    = "#0d1117"
PANEL = "#161b22"
BORDER= "#30363d"
TEXT  = "#e6edf3"
TEXT_M= "#8b949e"
GREEN = "#3fb950"
RED   = "#f85149"
YELLOW= "#d29922"


class OrderConfirmWindow(tk.Toplevel):
    """
    Modal dialog — użytkownik musi kliknąć POTWIERDŹ lub ANULUJ.
    Po zamknięciu: self.confirmed = True/False, self.order_params = {...}
    """

    def __init__(self, parent, xtb_client, suggested_signal, nq_price, balance_info=None):
        super().__init__(parent)
        self.title("⚠ Potwierdzenie zlecenia XTB")
        self.geometry("480x600")
        self.resizable(False, False)
        self.configure(bg=BG)
        self.grab_set()           # blokuj okno główne
        self.focus_set()

        self.xtb     = xtb_client
        self.nq_price = nq_price
        self.balance  = balance_info or {}
        self.confirmed = False
        self.order_params = {}

        self._suggested = suggested_signal   # "BUY" lub "SELL"
        self._build_ui()

    def _build_ui(self):
        # Nagłówek ostrzeżenia
        warn = tk.Frame(self, bg="#3d1f1f", padx=16, pady=12)
        warn.pack(fill="x")
        tk.Label(warn,
                 text="⚠  UWAGA — Zlecenie na prawdziwym koncie",
                 font=("Segoe UI", 11, "bold"), bg="#3d1f1f", fg=RED).pack()
        tk.Label(warn,
                 text="Sprawdź wszystkie parametry przed potwierdzeniem.",
                 font=("Segoe UI", 9), bg="#3d1f1f", fg=TEXT_M).pack()

        # Saldo konta
        if self.balance:
            bal_f = tk.Frame(self, bg=PANEL, padx=16, pady=10)
            bal_f.pack(fill="x")
            for label, key, color in [
                ("Saldo:", "balance", TEXT),
                ("Equity:", "equity", TEXT),
                ("Wolna marża:", "free_margin", GREEN),
            ]:
                row = tk.Frame(bal_f, bg=PANEL)
                row.pack(fill="x")
                tk.Label(row, text=label, font=("Segoe UI", 9), bg=PANEL,
                         fg=TEXT_M, width=14, anchor="w").pack(side="left")
                tk.Label(row, text=f"{self.balance.get(key, '—')} USD",
                         font=("Segoe UI", 9, "bold"), bg=PANEL, fg=color).pack(side="left")

        sep = tk.Frame(self, bg=BORDER, height=1)
        sep.pack(fill="x")

        # Formularz zlecenia
        form = tk.Frame(self, bg=BG, padx=20, pady=12)
        form.pack(fill="both", expand=True)

        fields = {}

        def row(label, widget_type="entry", default="", values=None, width=18):
            f = tk.Frame(form, bg=BG)
            f.pack(fill="x", pady=5)
            tk.Label(f, text=label, font=("Segoe UI", 10), bg=BG,
                     fg=TEXT_M, width=16, anchor="w").pack(side="left")
            if widget_type == "combo":
                w = ttk.Combobox(f, values=values, state="readonly",
                                 font=("Segoe UI", 10), width=width)
                w.set(default)
            else:
                w = tk.Entry(f, font=("Segoe UI", 10), bg=PANEL, fg=TEXT,
                             insertbackground=TEXT, relief="flat", bd=6, width=width)
                w.insert(0, str(default))
            w.pack(side="left")
            return w

        # Symbol
        fields["symbol"] = row("Symbol:", "combo",
                               default="US100",
                               values=["US100","US500","DE30","GOLD","OIL","EURUSD"])

        # Kierunek
        dir_default = self._suggested if self._suggested in ("BUY","SELL") else "BUY"
        fields["direction"] = row("Kierunek:", "combo",
                                  default=dir_default,
                                  values=["BUY","SELL"])

        # Wolumen
        fields["volume"] = row("Wolumen (loty):", default="0.01")

        # Cena rynkowa
        tk.Frame(form, bg=BG, height=4).pack()
        price_f = tk.Frame(form, bg=BG)
        price_f.pack(fill="x", pady=2)
        tk.Label(price_f, text="Cena rynkowa:", font=("Segoe UI", 10),
                 bg=BG, fg=TEXT_M, width=16, anchor="w").pack(side="left")
        self.price_lbl = tk.Label(price_f,
                                   text=f"{self.nq_price:,.2f}" if self.nq_price else "—",
                                   font=("Segoe UI", 10, "bold"), bg=BG, fg=YELLOW)
        self.price_lbl.pack(side="left")

        # SL / TP
        fields["sl"] = row("Stop Loss (0=brak):", default="0")
        fields["tp"] = row("Take Profit (0=brak):", default="0")

        # Komentarz
        fields["comment"] = row("Komentarz:", default="NQ100_AI")

        self._fields = fields

        # Przycisk odświeżenia ceny
        tk.Button(form, text="↻ Odśwież cenę", font=("Segoe UI", 9),
                  bg="#21262d", fg=TEXT_M, relief="flat", padx=8,
                  command=self._refresh_price).pack(anchor="w", pady=(4, 0))

        # Wymagana marża (info)
        self.margin_lbl = tk.Label(form, text="Wymagana marża: oblicz →",
                                    font=("Segoe UI", 9), bg=BG, fg=TEXT_M)
        self.margin_lbl.pack(anchor="w", pady=(8, 0))
        tk.Button(form, text="Oblicz marżę", font=("Segoe UI", 9),
                  bg="#21262d", fg=TEXT_M, relief="flat", padx=8,
                  command=self._calc_margin).pack(anchor="w", pady=(4, 0))

        # Przyciski
        btn_f = tk.Frame(self, bg=BG, padx=20, pady=16)
        btn_f.pack(fill="x", side="bottom")

        cancel_btn = tk.Button(btn_f, text="✕  ANULUJ",
                               font=("Segoe UI", 11, "bold"),
                               bg="#21262d", fg=TEXT_M, relief="flat",
                               padx=20, pady=10, cursor="hand2",
                               command=self._cancel)
        cancel_btn.pack(side="left", expand=True, fill="x", padx=(0, 6))

        self.confirm_btn = tk.Button(btn_f, text="✓  POTWIERDŹ ZLECENIE",
                                      font=("Segoe UI", 11, "bold"),
                                      bg=RED if dir_default == "SELL" else GREEN,
                                      fg="#fff", relief="flat",
                                      padx=20, pady=10, cursor="hand2",
                                      command=self._confirm)
        self.confirm_btn.pack(side="right", expand=True, fill="x", padx=(6, 0))

        # Aktualizuj kolor przycisku przy zmianie kierunku
        fields["direction"].bind("<<ComboboxSelected>>", self._on_dir_change)

    def _on_dir_change(self, _=None):
        d = self._fields["direction"].get()
        self.confirm_btn.config(bg=RED if d == "SELL" else GREEN)

    def _refresh_price(self):
        sym = self._fields["symbol"].get()
        prices = self.xtb.get_symbol_price(sym)
        if prices:
            mid = (prices["bid"] + prices["ask"]) / 2
            self.price_lbl.config(text=f"{mid:,.2f}  (spread: {prices['spread']})")

    def _calc_margin(self):
        sym = self._fields["symbol"].get()
        try:
            vol = float(self._fields["volume"].get())
        except ValueError:
            return
        margin = self.xtb.calculate_margin(sym, vol)
        if margin is not None:
            self.margin_lbl.config(text=f"Wymagana marża: {margin:.2f} USD", fg=YELLOW)

    def _confirm(self):
        try:
            vol = float(self._fields["volume"].get())
            sl  = float(self._fields["sl"].get())
            tp  = float(self._fields["tp"].get())
        except ValueError:
            from tkinter import messagebox
            messagebox.showerror("Błąd", "Nieprawidłowe wartości liczbowe!", parent=self)
            return

        if vol <= 0:
            from tkinter import messagebox
            messagebox.showerror("Błąd", "Wolumen musi być większy od 0!", parent=self)
            return

        self.order_params = {
            "symbol":    self._fields["symbol"].get(),
            "direction": self._fields["direction"].get(),
            "volume":    vol,
            "sl":        sl,
            "tp":        tp,
            "comment":   self._fields["comment"].get(),
        }
        self.confirmed = True
        self.destroy()

    def _cancel(self):
        self.confirmed = False
        self.destroy()
