"""Baut die Ordnerstruktur aus Infocache (Wikipedia) und Mediathek-Cache."""
import re


def norm(title):
    """Titel für den Vergleich normalisieren; Teilnummern werden ignoriert."""
    title = title.lower().replace("shaun das schaf -", "").replace("shaun, das schaf -", "")
    title = re.sub(r",?\s*teil\s*\d\s*$", "", title)
    title = re.sub(r"\(?\d/\d\)?\s*$", "", title)
    return re.sub(r"[^a-z0-9äöüß]", "", title)


# Qualitätsstufe -> Reihenfolge der Mediathek-Felder (mit Fallback)
QUALITY_FIELDS = {
    "low": ("url_video_low", "url_video", "url_video_hd"),
    "medium": ("url_video", "url_video_low", "url_video_hd"),
    "hd": ("url_video_hd", "url_video", "url_video_low"),
}


def pick_url(sources, quality):
    """Beste passende Video-URL; Quellen sind nach Sender-Priorität sortiert."""
    for source in sources:
        for field in QUALITY_FIELDS.get(quality, QUALITY_FIELDS["medium"]):
            if source.get(field):
                return source[field]
    return None


def build(infocache_data, mediathek_data):
    """Liefert {"seasons": [...], "other": [...], "related": [...]}.

    seasons: Staffeln der Wikipedia-Liste, jede Folge mit "available" (in der Mediathek gefunden)
    other:   Mediathek-Folgen mit Shaun-Topic, die in keiner Staffel vorkommen
    related: Fremdtreffer (anderes Topic)
    """
    mediathek_eps = (mediathek_data or {}).get("episodes", [])
    available = {}
    for e in sorted(mediathek_eps, key=lambda e: e["title"]):
        if e.get("is_shaun_topic"):
            available.setdefault(norm(e["title"]), e["sources"])

    seasons, known = [], set()
    for season in (infocache_data or {}).get("seasons", []):
        episodes = []
        for ep in season["episodes"]:
            key = norm(ep["title"])
            known.add(key)
            episodes.append(dict(ep, available=key in available, sources=available.get(key, [])))
        seasons.append(dict(season, episodes=episodes))

    other = [e for e in mediathek_eps if e.get("is_shaun_topic") and norm(e["title"]) not in known]
    related = [e for e in mediathek_eps if not e.get("is_shaun_topic")]
    return {"seasons": seasons, "other": other, "related": related}
