# Instrukcja: GitHub + Auto-Updater krok po kroku

## Co to daje?

Gdy będę miał nową wersję aplikacji, wgram ją na GitHub.
Ty klikasz **"🔄 Aktualizuj"** w aplikacji — ona sama pobierze i zainstaluje zmiany.
**Żadnego pobierania ZIP, żadnego rozpakowywania.**

---

## KROK 1 — Załóż konto GitHub (5 minut)

1. Wejdź na: **https://github.com**
2. Kliknij **"Sign up"** (prawy górny róg)
3. Wpisz:
   - Email (np. twój email)
   - Hasło
   - Nazwę użytkownika (np. `jankowalski` — zapamiętaj ją!)
4. Potwierdź email (sprawdź skrzynkę)
5. Po zalogowaniu jesteś na stronie głównej GitHub ✓

---

## KROK 2 — Utwórz repozytorium dla aplikacji

1. Kliknij **"+"** w prawym górnym rogu → **"New repository"**
2. Wypełnij:
   - **Repository name:** `nq100-trader`
   - **Description:** NQ100 CFD Intelligence Dashboard (opcjonalnie)
   - Zaznacz: ● **Public** (darmowe, aplikacja może pobierać aktualizacje)
   - Zaznacz: ✅ **Add a README file**
3. Kliknij **"Create repository"**
4. Jesteś teraz na stronie repozytorium ✓

---

## KROK 3 — Wgraj pliki aplikacji na GitHub

**Metoda A — przez przeglądarkę (najłatwiej):**

1. Na stronie repozytorium kliknij **"Add file"** → **"Upload files"**
2. Przeciągnij WSZYSTKIE pliki z folderu `nq100_trader_v3`:
   - `main.py`
   - `version.json`
   - `requirements.txt`
   - `URUCHOM.bat`
   - Cały folder `modules/` (przeciągnij folder)
3. Na dole wpisz opis: `Wersja inicjalna`
4. Kliknij **"Commit changes"**

**Metoda B — przez GitHub Desktop (wygodna dla przyszłości):**
1. Pobierz: https://desktop.github.com
2. Zaloguj się i sklonuj swoje repozytorium na dysk
3. Skopiuj pliki aplikacji do folderu repozytorium
4. W GitHub Desktop kliknij "Commit" → "Push"

---

## KROK 4 — Skonfiguruj aplikację (jednorazowo)

Otwórz plik `modules/auto_updater.py` w Notatniku i zmień dwie linie na górze:

```python
GITHUB_USER = "TWOJ_LOGIN_GITHUB"   # ← wpisz swój login z GitHub
GITHUB_REPO = "nq100-trader"        # ← nazwa repozytorium (zostawić jeśli taka sama)
```

**Przykład:** jeśli Twój login to `jankowalski`:
```python
GITHUB_USER = "jankowalski"
GITHUB_REPO = "nq100-trader"
```

Zapisz plik.

---

## KROK 5 — Uruchom aplikację

Kliknij dwukrotnie `URUCHOM.bat` — aplikacja zainstaluje biblioteki i się uruchomi.

W górnym pasku zobaczysz przycisk **"🔄 Aktualizuj"**.

---

## Jak działa aktualizacja?

### Ty (użytkownik):
1. Klikasz **"🔄 Aktualizuj"** w aplikacji
2. Aplikacja sama sprawdza GitHub
3. Jeśli jest nowa wersja — klikasz **"Pobierz i zainstaluj"**
4. Aplikacja pobiera, robi kopię zapasową, instaluje
5. Restartujesz aplikację — masz nową wersję ✓

### Ja (deweloper):
1. Wgrywam nowe pliki na GitHub
2. Aktualizuję `version.json` z nowym numerem wersji
3. Ty automatycznie dostaniesz powiadomienie przy następnym sprawdzeniu

---

## Struktura version.json (informacja techniczna)

Plik `version.json` w repozytorium kontroluje wersje:

```json
{
  "version": "2.1.0",
  "date": "2026-06-10",
  "changelog": "Opis co nowego w tej wersji"
}
```

Gdy zmienię numer wersji na wyższy — aplikacja zaproponuje aktualizację.

---

## Kopia zapasowa

Przed każdą aktualizacją aplikacja automatycznie tworzy kopię w folderze `_backup/`.
Są przechowywane 3 ostatnie kopie — możesz zawsze wrócić do poprzedniej wersji ręcznie.

---

## Problemy? Najczęstsze pytania

**"Nie można sprawdzić aktualizacji"**
→ Sprawdź internet. Upewnij się że wpisałeś poprawny login GitHub w `auto_updater.py`.

**"Repozytorium nie znalezione"**
→ Sprawdź czy nazwa repozytorium w `auto_updater.py` zgadza się z tą na GitHub.

**Jak sprawdzić swoją aktualną wersję?**
→ Tytuł okna aplikacji pokazuje wersję, np. `NQ100 CFD Intelligence v2.0.0`

---

## Twój GitHub URL po ustawieniu

```
https://github.com/TWOJ_LOGIN/nq100-trader
```

Zachowaj ten link — będziesz go potrzebować.
