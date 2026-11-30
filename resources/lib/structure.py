"""Baut die Ordnerstruktur aus Infocache (Wikipedia) und Mediathek-Cache."""
import re


def norm(title):
    """Titel für den Vergleich normalisieren; Teilnummern werden ignoriert."""
    title = title.lower().replace("shaun das schaf -", "").replace("shaun, das schaf -", "")
    title = re.sub(r",?\s*teil\s*\d\s*$", "", title)
    title = re.sub(r"\(?\d/\d\)?\s*$", "", title)
    return re.sub(r"[^a-z0-9äöüß]", "", title)


def build(infocache_data, mediathek_data):
    """Liefert {"seasons": [...], "other": [...], "related": [...]}.

    seasons: Staffeln der Wikipedia-Liste, jede Folge mit "available" (in der Mediathek gefunden)
    other:   Mediathek-Folgen mit Shaun-Topic, die in keiner Staffel vorkommen
    related: Fremdtreffer (anderes Topic)
    """
    mediathek_eps = (mediathek_data or {}).get("episodes", [])
    available = {norm(e["title"]) for e in mediathek_eps if e.get("is_shaun_topic")}

    seasons, known = [], set()
    for season in (infocache_data or {}).get("seasons", []):
        episodes = []
        for ep in season["episodes"]:
            key = norm(ep["title"])
            known.add(key)
            episodes.append(dict(ep, available=key in available))
        seasons.append(dict(season, episodes=episodes))

    other = [e for e in mediathek_eps if e.get("is_shaun_topic") and norm(e["title"]) not in known]
    related = [e for e in mediathek_eps if not e.get("is_shaun_topic")]
    return {"seasons": seasons, "other": other, "related": related}
