# NQ100 CFD Intelligence Dashboard

Profesjonalny dashboard tradingowy dla Windows z sygnałami AI w czasie rzeczywistym.

---

## Wymagania

- Windows 10 / 11
- Python 3.10 lub nowszy (https://www.python.org/downloads/)
- Konto XTB (demo lub real) — opcjonalne, do integracji z xStation
- Połączenie z internetem

---

## Szybki start (najprostszy sposób)

1. **Zainstaluj Python**
   - Pobierz z: https://www.python.org/downloads/
   - Podczas instalacji KONIECZNIE zaznacz: ✅ "Add Python to PATH"

2. **Uruchom aplikację**
   - Kliknij dwukrotnie plik: `URUCHOM.bat`
   - Skrypt automatycznie zainstaluje wszystkie biblioteki i uruchomi aplikację

---

## Ręczna instalacja (jeśli bat nie działa)

Otwórz wiersz poleceń (cmd) w folderze aplikacji i wpisz:

```
pip install yfinance pandas numpy websocket-client
python main.py
```

---

## Jak połączyć z XTB xStation

1. Uruchom aplikację
2. W lewym dolnym panelu "XTB xStation — konto":
   - Wpisz swój **login** z XTB (numer konta)
   - Wpisz **hasło** do xStation 5
   - Wybierz tryb: **Demo** (zalecane na start) lub **Real**
3. Kliknij przycisk **"XTB: Rozłączony"** w prawym górnym rogu
4. Status zmieni się na **"XTB: Połączony"** — zielony

**Ważne:** Aplikacja łączy się przez oficjalne API XTB (xStation WebSocket API).
Automatyczne składanie zleceń jest WYŁĄCZONE — aplikacja służy wyłącznie do analizy.

---

## Co robi aplikacja

### Dane rynkowe (Yahoo Finance — bezpłatne)
- Cena NQ100 Futures (^NDX / NQ=F) aktualizowana co 30 sekund
- VIX (indeks strachu)
- S&P 500, DAX, Gold, Oil WTI, EUR/USD
- Wolumen relative vs średnia 3-miesięczna
- Sentyment sektorów (ETF proxy: XLK, SOXX, IBB, FINX...)

### Sygnały techniczne
- **RSI (14)** — wykupienie/wyprzedanie
- **MACD** — krzyże, dywergencje
- **EMA 50/200** — golden cross / death cross
- **Bollinger Bands** — pozycja ceny w paśmie
- **ATR (14)** — zmienność rynku
- **Stochastic** — momentum

### Newsy rynkowe
- RSS z Yahoo Finance, CNBC, MarketWatch
- Automatyczna ocena wpływu na NQ100 (wysoki/średni/niski)
- Analiza sentymentu (bycze/niedźwiedzie)

### Integracja XTB
- Połączenie przez oficjalne xStation WebSocket API
- Odczyt salda, otwartych pozycji, notowań w czasie rzeczywistym

---

## Ostrzeżenie

**Ta aplikacja jest narzędziem pomocniczym — NIE gwarantuje zysku.**
Handel CFD wiąże się z wysokim ryzykiem straty kapitału.
Używaj wyłącznie na własną odpowiedzialność.
Przed handlem na koncie REAL zawsze testuj na DEMO.

---

## Struktura plików

```
nq100_trader/
├── main.py              — główna aplikacja (GUI)
├── URUCHOM.bat          — instalator i launcher Windows
├── requirements.txt     — lista bibliotek
├── README.md            — ta instrukcja
└── modules/
    ├── market_data.py   — dane rynkowe (Yahoo Finance)
    ├── signal_engine.py — wskaźniki techniczne i sygnały
    ├── news_feed.py     — newsy RSS
    └── xtb_client.py    — XTB xStation WebSocket API
```

---

## Rozbudowa (dla zaawansowanych)

- Edytuj `modules/signal_engine.py` aby zmienić wagi wskaźników
- Edytuj `modules/xtb_client.py` aby odblokować składanie zleceń (po własnych testach!)
- Dodaj własne symbole w `modules/market_data.py` → słownik `SYMBOLS`
