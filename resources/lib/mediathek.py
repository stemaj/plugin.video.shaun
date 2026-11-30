"""Holt alle verfügbaren Shaun-Folgen über die MediathekViewWeb-API und cached sie als JSON."""
import json
import os
import re
import time
from urllib.request import Request, urlopen

API_URL = "https://mediathekviewweb.de/api/query"
CACHE_FILE = "mediathek.json"
PAGE_SIZE = 500
CHANNEL_PRIORITY = ("KiKA", "WDR", "ARD")
FIELDS = ("channel", "topic", "title", "description", "timestamp", "duration", "size",
          "url_website", "url_subtitle", "url_video", "url_video_low", "url_video_hd", "id")


def _query(offset):
    body = {
        "queries": [{"fields": ["title", "topic"], "query": "shaun schaf"}],
        "sortBy": "timestamp",
        "sortOrder": "desc",
        "future": False,
        "offset": offset,
        "size": PAGE_SIZE,
    }
    # Die API erwartet JSON mit Content-Type text/plain (CORS-Workaround)
    req = Request(API_URL, data=json.dumps(body).encode("utf-8"), method="POST",
                  headers={"Content-Type": "text/plain",
                           "User-Agent": "plugin.video.shaun (Kodi addon)"})
    with urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if data.get("err"):
        raise ValueError(data["err"])
    return data["result"]


def _norm(title):
    title = title.lower().replace("shaun das schaf -", "").replace("shaun, das schaf -", "")
    # "(1/2)" und ", Teil 1" als gleiche Teilnummer behandeln
    title = re.sub(r"\(?(\d)/\d\)?\s*$", r"teil\1", title)
    title = re.sub(r",?\s*teil\s*(\d)\s*$", r"teil\1", title)
    return re.sub(r"[^a-z0-9äöüß]", "", title)


def _is_shaun(entry):
    return re.sub(r"[^a-z]", "", entry["topic"].lower()).startswith("shaundasschaf")


def fetch():
    entries, offset = [], 0
    while True:
        result = _query(offset)
        results = result["results"]
        entries += [{k: r.get(k) for k in FIELDS} for r in results]
        offset += len(results)
        if not results or offset >= result["queryInfo"]["totalResults"]:
            break

    # Dieselbe Folge liegt oft bei KiKA, WDR und ARD: zu einer Folge zusammenfassen
    groups = {}
    for e in entries:
        # Fremdtreffer (anderes Topic) nicht mit echten Shaun-Folgen vermischen
        key = (_is_shaun(e), "" if _is_shaun(e) else e["topic"], _norm(e["title"]))
        groups.setdefault(key, []).append(e)

    def prio(e):
        c = e["channel"]
        return CHANNEL_PRIORITY.index(c) if c in CHANNEL_PRIORITY else len(CHANNEL_PRIORITY)

    episodes = []
    for (is_shaun, _, _), sources in groups.items():
        sources.sort(key=prio)
        episodes.append({"title": sources[0]["title"], "is_shaun_topic": is_shaun,
                         "sources": sources})
    episodes.sort(key=lambda ep: ep["sources"][0]["timestamp"] or 0, reverse=True)
    return episodes


def save(profile_dir, episodes):
    os.makedirs(profile_dir, exist_ok=True)
    data = {"source": API_URL, "updated": int(time.time()), "episodes": episodes}
    with open(os.path.join(profile_dir, CACHE_FILE), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def load(profile_dir):
    try:
        with open(os.path.join(profile_dir, CACHE_FILE), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None
