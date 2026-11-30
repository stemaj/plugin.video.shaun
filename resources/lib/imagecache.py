"""Folgenbilder: og:image der Mediathek-Seiten, im Addon-Profil gecached."""
import html
import json
import os
import re
from urllib.parse import quote
from urllib.error import HTTPError
from urllib.request import Request, urlopen

CACHE_FILE = "images.json"
IMAGE_WIDTH = "640"
META_RE = re.compile(r"<meta\b[^>]*>", re.I)
ATTR_RE = re.compile(r'([\w:-]+)\s*=\s*"([^"]*)"')


def fetch_image(page_url):
    """Gibt (page_url, bild_url) zurück; bild_url ist None bei Netzwerkfehlern (nicht cachen)."""
    try:
        req = Request(quote(page_url, safe=":/?&=%#"),
                      headers={"User-Agent": "Mozilla/5.0 (plugin.video.shaun)"})
        with urlopen(req, timeout=20) as resp:
            page = resp.read(300000).decode("utf-8", "ignore")
    except HTTPError as exc:
        return page_url, "" if exc.code in (404, 410) else None
    except Exception:
        return page_url, None
    for tag in META_RE.findall(page):
        attrs = dict(ATTR_RE.findall(tag))
        if attrs.get("property") == "og:image" or attrs.get("name") == "og:image":
            image = html.unescape(attrs.get("content", ""))
            return page_url, image.replace("%7Bwidth%7D", IMAGE_WIDTH).replace("{width}", IMAGE_WIDTH)
    return page_url, ""


class ImageCache:
    """Bild-URL pro Seiten-URL; "" bedeutet: Seite hat kein Bild (nicht erneut laden)."""

    def __init__(self, profile_dir):
        self._path = os.path.join(profile_dir, CACHE_FILE)
        self._dir = profile_dir
        self._data = self._load()
        self._new = {}

    def _load(self):
        try:
            with open(self._path, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}

    def __contains__(self, page_url):
        return page_url in self._data

    def get(self, page_url):
        return self._data.get(page_url, "")

    def put(self, page_url, image_url):
        self._data[page_url] = self._new[page_url] = image_url

    def clear(self):
        self._data, self._new = {}, {}
        try:
            os.remove(self._path)
        except OSError:
            pass

    def save(self):
        # Mit der Datei mergen, falls eine andere Liste zwischenzeitlich gespeichert hat
        os.makedirs(self._dir, exist_ok=True)
        merged = {**self._load(), **self._new}
        tmp = self._path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(merged, f, ensure_ascii=False)
        os.replace(tmp, self._path)
