"""
Moduł newsów rynkowych — RSS feeds
Pobiera newsy z głównych źródeł finansowych
"""

import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
import re


class NewsFeed:

    FEEDS = [
        {
            "url": "https://feeds.finance.yahoo.com/rss/2.0/headline?s=^NDX&region=US&lang=en-US",
            "source": "Yahoo Finance",
            "impact": "high"
        },
        {
            "url": "https://www.investing.com/rss/news_285.rss",
            "source": "Investing.com",
            "impact": "high"
        },
        {
            "url": "https://feeds.marketwatch.com/marketwatch/realtimeheadlines/",
            "source": "MarketWatch",
            "impact": "med"
        },
        {
            "url": "https://www.cnbc.com/id/100003114/device/rss/rss.html",
            "source": "CNBC",
            "impact": "high"
        },
    ]

    NQ_KEYWORDS_HIGH = [
        "nasdaq", "fed", "federal reserve", "inflation", "cpi", "ppi",
        "rate", "interest rate", "nvidia", "apple", "microsoft", "google",
        "meta", "amazon", "recession", "gdp", "jobs", "nonfarm", "tech",
        "interest", "fomc", "powell", "earnings", "beat", "miss"
    ]

    BULLISH_WORDS = [
        "beat", "surge", "rally", "gain", "rise", "higher", "record",
        "above", "strong", "growth", "positive", "upgrade", "buy"
    ]

    BEARISH_WORDS = [
        "miss", "drop", "fall", "decline", "below", "weak", "cut",
        "downgrade", "sell", "concern", "risk", "loss", "crisis"
    ]

    def fetch(self):
        """Pobierz newsy ze wszystkich źródeł."""
        all_news = []
        for feed in self.FEEDS:
            try:
                items = self._fetch_rss(feed["url"], feed["source"], feed["impact"])
                all_news.extend(items)
            except Exception:
                pass

        # Sortuj według trafności (NQ100 keywords)
        all_news.sort(key=lambda x: x.get("relevance", 0), reverse=True)

        # Ogranicz do 20 newsów
        return all_news[:20]

    def _fetch_rss(self, url, source, default_impact):
        """Pobierz i parsuj RSS feed."""
        headers = {"User-Agent": "Mozilla/5.0 NQ100Trader/1.0"}
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=8) as resp:
            content = resp.read()

        root = ET.fromstring(content)
        ns = {"atom": "http://www.w3.org/2005/Atom"}

        items = []
        # Szukaj <item> (RSS) lub <entry> (Atom)
        entries = root.findall(".//item") or root.findall(".//atom:entry", ns)

        for entry in entries[:10]:
            title_el = entry.find("title") or entry.find("atom:title", ns)
            if title_el is None:
                continue
            title = self._clean(title_el.text or "")
            if not title:
                continue

            pub_el = entry.find("pubDate") or entry.find("atom:published", ns)
            pub_text = pub_el.text if pub_el is not None else ""
            time_str = self._relative_time(pub_text)

            title_lower = title.lower()

            # Trafność dla NQ100
            relevance = sum(1 for kw in self.NQ_KEYWORDS_HIGH if kw in title_lower)

            # Sentyment
            bull = sum(1 for w in self.BULLISH_WORDS if w in title_lower)
            bear = sum(1 for w in self.BEARISH_WORDS if w in title_lower)
            if bull > bear:
                sentiment = "Bycze ▲"
            elif bear > bull:
                sentiment = "Niedźwiedzie ▼"
            else:
                sentiment = "Neutralny"

            # Wpływ
            if relevance >= 3:
                impact = "high"
            elif relevance >= 1:
                impact = "med"
            else:
                impact = "low"

            items.append({
                "title":     title,
                "source":    source,
                "time":      time_str,
                "sentiment": sentiment,
                "impact":    impact,
                "relevance": relevance,
            })

        return items

    def _clean(self, text):
        """Usuń HTML tagi i whitespace."""
        text = re.sub(r"<[^>]+>", "", text)
        text = re.sub(r"&amp;", "&", text)
        text = re.sub(r"&lt;", "<", text)
        text = re.sub(r"&gt;", ">", text)
        return text.strip()

    def _relative_time(self, pub_str):
        """Konwertuj datę publikacji na względny czas."""
        if not pub_str:
            return "niedawno"
        try:
            # RFC 2822
            from email.utils import parsedate_to_datetime
            dt = parsedate_to_datetime(pub_str)
            diff = datetime.now(dt.tzinfo) - dt
            minutes = int(diff.total_seconds() / 60)
            if minutes < 1:
                return "przed chwilą"
            elif minutes < 60:
                return f"{minutes} min temu"
            elif minutes < 1440:
                return f"{minutes // 60} godz. temu"
            else:
                return f"{minutes // 1440} dni temu"
        except Exception:
            return "niedawno"
