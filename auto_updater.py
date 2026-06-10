"""
Auto-updater — sprawdza aktualizacje z GitHub i aktualizuje aplikację
Wystarczy że wgrasz nowe pliki na GitHub — aplikacja pobierze je automatycznie
"""

import urllib.request
import urllib.error
import json
import os
import sys
import shutil
import zipfile
import threading
from datetime import datetime

# ══════════════════════════════════════════════════════════════════════════════
#  KONFIGURACJA — zmień na swoje dane GitHub po założeniu konta
# ══════════════════════════════════════════════════════════════════════════════
GITHUB_USER = "TWOJ_LOGIN_GITHUB"       # np. "jankowalski"
GITHUB_REPO = "nq100-trader"            # nazwa repozytorium
GITHUB_BRANCH = "main"                  # gałąź (domyślnie main)
# ══════════════════════════════════════════════════════════════════════════════

VERSION_FILE = "version.json"
BACKUP_DIR   = "_backup"


class AutoUpdater:

    def __init__(self, current_version="1.0.0"):
        self.current_version = current_version
        self.github_user     = GITHUB_USER
        self.github_repo     = GITHUB_REPO
        self.branch          = GITHUB_BRANCH
        self.app_dir         = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self._on_progress    = None   # callback(msg: str)
        self._on_done        = None   # callback(success: bool, msg: str)

    # ── Publiczne API ─────────────────────────────────────────────────────────

    def check_for_update(self):
        """
        Sprawdź czy jest dostępna aktualizacja.
        Zwraca: (bool: dostępna, str: nowa_wersja, str: info)
        """
        try:
            remote = self._fetch_remote_version()
            if remote is None:
                return False, self.current_version, "Nie można sprawdzić aktualizacji"
            if self._version_gt(remote["version"], self.current_version):
                return True, remote["version"], remote.get("changelog", "Brak opisu")
            return False, self.current_version, "Aplikacja jest aktualna"
        except Exception as e:
            return False, self.current_version, f"Błąd: {e}"

    def update_async(self, on_progress=None, on_done=None):
        """Pobierz i zastosuj aktualizację w tle."""
        self._on_progress = on_progress
        self._on_done     = on_done
        threading.Thread(target=self._do_update, daemon=True).start()

    # ── Wewnętrzne ────────────────────────────────────────────────────────────

    def _fetch_remote_version(self):
        url = (f"https://raw.githubusercontent.com/"
               f"{self.github_user}/{self.github_repo}/{self.branch}/version.json")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "NQ100Trader"})
            with urllib.request.urlopen(req, timeout=8) as r:
                return json.loads(r.read().decode())
        except Exception:
            return None

    def _fetch_zip(self):
        """Pobierz archiwum ZIP repozytorium z GitHub."""
        url = (f"https://github.com/{self.github_user}/{self.github_repo}"
               f"/archive/refs/heads/{self.branch}.zip")
        zip_path = os.path.join(self.app_dir, "_update_download.zip")
        self._progress("Pobieranie aktualizacji z GitHub...")

        req = urllib.request.Request(url, headers={"User-Agent": "NQ100Trader"})
        with urllib.request.urlopen(req, timeout=30) as r:
            total = int(r.headers.get("Content-Length", 0))
            downloaded = 0
            chunk = 8192
            with open(zip_path, "wb") as f:
                while True:
                    data = r.read(chunk)
                    if not data:
                        break
                    f.write(data)
                    downloaded += len(data)
                    if total > 0:
                        pct = int(downloaded / total * 100)
                        self._progress(f"Pobieranie... {pct}%  ({downloaded//1024} KB)")
        return zip_path

    def _do_update(self):
        try:
            self._progress("Sprawdzam wersję na GitHub...")
            remote = self._fetch_remote_version()
            if remote is None:
                self._done(False, "Nie można połączyć z GitHub. Sprawdź internet.")
                return

            new_ver = remote.get("version", "?")
            if not self._version_gt(new_ver, self.current_version):
                self._done(True, f"Aplikacja jest już aktualna (v{self.current_version})")
                return

            self._progress(f"Dostępna v{new_ver} — pobieranie...")

            # Backup
            self._backup()

            # Pobierz ZIP
            zip_path = self._fetch_zip()

            # Rozpakuj
            self._progress("Rozpakowywanie...")
            extract_dir = os.path.join(self.app_dir, "_update_extracted")
            if os.path.exists(extract_dir):
                shutil.rmtree(extract_dir)
            with zipfile.ZipFile(zip_path, "r") as zf:
                zf.extractall(extract_dir)
            os.remove(zip_path)

            # Znajdź folder z zawartością (GitHub dodaje -main suffix)
            inner = None
            for name in os.listdir(extract_dir):
                candidate = os.path.join(extract_dir, name)
                if os.path.isdir(candidate):
                    inner = candidate
                    break

            if inner is None:
                self._done(False, "Błąd: nie znaleziono plików w archiwum")
                return

            # Skopiuj nowe pliki
            self._progress("Instalowanie plików...")
            self._copy_update(inner, self.app_dir)

            # Posprzątaj
            shutil.rmtree(extract_dir, ignore_errors=True)

            # Zapisz nową wersję lokalnie
            ver_path = os.path.join(self.app_dir, VERSION_FILE)
            with open(ver_path, "w", encoding="utf-8") as f:
                json.dump(remote, f, indent=2, ensure_ascii=False)

            self._done(True,
                f"✓ Zaktualizowano do v{new_ver}!\n"
                f"Uruchom ponownie aplikację aby zastosować zmiany.")

        except Exception as e:
            self._done(False, f"Błąd aktualizacji: {e}")

    def _backup(self):
        """Zrób kopię zapasową przed aktualizacją."""
        self._progress("Tworzę kopię zapasową...")
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = os.path.join(self.app_dir, BACKUP_DIR, f"backup_{ts}")
        os.makedirs(backup_path, exist_ok=True)

        for name in ["main.py", "modules", VERSION_FILE]:
            src = os.path.join(self.app_dir, name)
            if os.path.exists(src):
                dst = os.path.join(backup_path, name)
                if os.path.isdir(src):
                    shutil.copytree(src, dst)
                else:
                    shutil.copy2(src, dst)

        # Usuń stare backupy (zostaw ostatnie 3)
        backup_root = os.path.join(self.app_dir, BACKUP_DIR)
        backups = sorted(os.listdir(backup_root))
        for old in backups[:-3]:
            shutil.rmtree(os.path.join(backup_root, old), ignore_errors=True)

    def _copy_update(self, src_dir, dst_dir):
        """Skopiuj pliki z pobranej aktualizacji, pomijając dane użytkownika."""
        SKIP = {VERSION_FILE, "signal_history.csv", BACKUP_DIR,
                "_update_download.zip", "_update_extracted", ".git"}
        for item in os.listdir(src_dir):
            if item in SKIP:
                continue
            src = os.path.join(src_dir, item)
            dst = os.path.join(dst_dir, item)
            if os.path.isdir(src):
                if os.path.exists(dst):
                    shutil.rmtree(dst)
                shutil.copytree(src, dst)
            else:
                shutil.copy2(src, dst)

    def _version_gt(self, a, b):
        """Czy wersja a jest nowsza niż b? (np. '1.2.0' > '1.1.3')"""
        try:
            return tuple(int(x) for x in a.split(".")) > \
                   tuple(int(x) for x in b.split("."))
        except Exception:
            return False

    def _progress(self, msg):
        if self._on_progress:
            self._on_progress(msg)

    def _done(self, success, msg):
        if self._on_done:
            self._on_done(success, msg)
