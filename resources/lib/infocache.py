"""Parst die Folgenliste von Wikipedia (deutsche KiKA-Zählung) und cached sie als JSON."""
import json
import os
import re
import time
from html.parser import HTMLParser
from urllib.request import Request, urlopen

URL = "https://de.wikipedia.org/wiki/Shaun_das_Schaf"
CACHE_FILE = "infocache.json"
SEASON_RE = re.compile(r"^\s*(\d+)\.\s*Staffel\s*(?::\s*(.*?))?\s*(?:\(.*\))?\s*$")
SKIP_TAGS = ("style", "script", "sup")


class _ListParser(HTMLParser):
    """Sammelt alle wikitable-Tabellen samt der Textzeile davor als Überschrift."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self._text = []
        self._last_text = ""
        self._in_table = 0
        self._row = None
        self._cell = None
        self._skip = 0  # style/script/sup (Fußnoten)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in SKIP_TAGS:
            self._skip += 1
        if tag == "table":
            if not self._in_table and "wikitable" in (a.get("class") or ""):
                self._in_table = 1
                self.tables.append({"heading": self._last_text, "rows": []})
            elif self._in_table:
                self._in_table += 1
        elif self._in_table and tag == "tr":
            self._row = []
        elif self._in_table and tag in ("td", "th"):
            self._cell = []

    def handle_endtag(self, tag):
        if tag in SKIP_TAGS:
            self._skip = max(0, self._skip - 1)
        if tag == "table" and self._in_table:
            self._in_table -= 1
        elif self._in_table and tag in ("td", "th") and self._cell is not None:
            self._row.append(re.sub(r"\s+", " ", "".join(self._cell)).strip())
            self._cell = None
        elif self._in_table and tag == "tr" and self._row is not None:
            if self._row:
                self.tables[-1]["rows"].append(self._row)
            self._row = None
        elif not self._in_table and tag in ("p", "div", "span", "h2", "h3", "h4", "b"):
            text = re.sub(r"\s+", " ", "".join(self._text)).strip()
            if text:
                self._last_text = text
            self._text = []

    def handle_data(self, data):
        if self._skip:
            return
        if self._cell is not None:
            self._cell.append(data)
        elif not self._in_table:
            self._text.append(data)


def parse(html):
    start = html.find('id="Liste_der_Folgen"')
    end = html.find('id="Anspielungen"', start)
    if start < 0 or end < 0:
        raise ValueError("Abschnitt 'Liste der Folgen' nicht gefunden")
    parser = _ListParser()
    parser.feed(html[start:end])

    seasons = []
    for table in parser.tables:
        rows = table["rows"]
        if "Nr. des KiKA" not in rows[0]:
            continue  # z. B. Sonderfolgen ohne KiKA-Nummer
        m = SEASON_RE.match(table["heading"])
        if not m:
            continue
        episodes = []
        i = 1
        while i < len(rows):
            cells = rows[i]
            if len(cells) >= 5 and cells[0].isdigit():
                plot = ""
                if i + 1 < len(rows) and len(rows[i + 1]) == 1:
                    plot = rows[i + 1][0]
                    i += 1
                episodes.append({
                    "kika_nr": int(cells[0]),
                    "bbc_nr": int(cells[1]) if cells[1].isdigit() else None,
                    "title": cells[2],
                    "title_en": cells[3],
                    "aired": cells[4],
                    "plot": plot,
                })
            i += 1
        seasons.append({
            "number": int(m.group(1)),
            "name": m.group(2) or "",
            "episodes": episodes,
        })
    if not seasons:
        raise ValueError("Keine Staffeln erkannt")
    return seasons


def fetch():
    req = Request(URL, headers={"User-Agent": "plugin.video.shaun (Kodi addon)"})
    with urlopen(req, timeout=30) as resp:
        return parse(resp.read().decode("utf-8"))


def save(profile_dir, seasons):
    os.makedirs(profile_dir, exist_ok=True)
    data = {"source": URL, "updated": int(time.time()), "seasons": seasons}
    with open(os.path.join(profile_dir, CACHE_FILE), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def load(profile_dir):
    try:
        with open(os.path.join(profile_dir, CACHE_FILE), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None
