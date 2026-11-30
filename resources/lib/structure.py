"""Baut die Ordnerstruktur aus Infocache (Wikipedia) und Mediathek-Cache."""
import difflib
import re


PREFIX_RE = re.compile(r"^(lachgeschichte:\s*)?shaun,?\s*das\s*schaf\s*[-–—:]\s*(\d+\.\s*)?")
SIGN_LANGUAGE = "(mit gebärdensprache)"


def norm(title, keep_part=False):
    """Titel für den Vergleich normalisieren (Präfixe wie 'Shaun das Schaf –' entfallen)."""
    title = title.lower().replace(SIGN_LANGUAGE, "").strip()
    title = PREFIX_RE.sub("", title)
    title = re.sub(r"\(?(\d)/\d\)?\s*$", r"teil\1", title)
    title = re.sub(r",?\s*teil\s*(\d)\s*$", r"teil\1", title)
    title = re.sub(r"\s(\d)$", r"teil\1", title)
    if not keep_part:
        title = re.sub(r"teil\d$", "", title)
    title = re.sub(r"[^a-z0-9äöüß]", "", title)
    return re.sub(r"(.)\1+", r"\1", title)  # 'Pssst' == 'Psst'


FUZZY_CUTOFF = 0.8


def _source_rank(source, is_shaun_topic):
    """Sortierung: Shaun-Topic vor Fremdtreffern, Gebärdensprache zuletzt, dann Sender."""
    channels = ("KiKA", "WDR", "ARD", "SRF")
    channel = channels.index(source["channel"]) if source["channel"] in channels else len(channels)
    return (SIGN_LANGUAGE in source["title"].lower(), not is_shaun_topic, channel)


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
    """Liefert {"seasons": [...], "other": [...]}.

    Alle Mediathek-Einträge werden über den normalisierten Titel zu Folgen zusammengefasst,
    auch Fremdtreffer (z. B. SRF Guetnachtgschichtli, Sendung mit der Maus).

    seasons: Staffeln der Wikipedia-Liste, jede Folge mit "available" und "sources"
    other:   Folgen, die in keiner Staffel vorkommen (erst Shaun-Topic, dann Fremdtreffer)
    """
    groups = {}
    for ep in (mediathek_data or {}).get("episodes", []):
        shaun = ep.get("is_shaun_topic", False)
        group = groups.setdefault(norm(ep["title"], keep_part=True),
                                  {"title": ep["title"], "shaun": False, "sources": []})
        group["shaun"] = group["shaun"] or shaun
        group["sources"] += [(s, shaun) for s in ep["sources"]]
        if shaun and not group["shaun"]:
            group["title"] = ep["title"]

    def sources_of(keys):
        items = [i for k in keys for i in groups[k]["sources"]]
        items.sort(key=lambda i: _source_rank(*i))
        return [s for s, _ in items]

    by_plain = {}
    for key in sorted(groups):
        by_plain.setdefault(norm(groups[key]["title"]), []).append(key)

    seasons, used = [], set()
    for season in (infocache_data or {}).get("seasons", []):
        episodes = []
        for ep in season["episodes"]:
            exact = norm(ep["title"], keep_part=True)
            keys = [exact] if exact in groups else by_plain.get(norm(ep["title"]), [])[:1]
            used.update(keys)
            episodes.append(dict(ep, available=bool(keys), sources=sources_of(keys), _keys=keys))
        seasons.append(dict(season, episodes=episodes))

    # Rest: ähnliche Titel (Schreibvarianten) der passendsten Folge zuordnen, auch wenn diese
    # schon Quellen hat (z. B. KiKA und WDR schreiben denselben Titel unterschiedlich)
    all_eps = [ep for s in seasons for ep in s["episodes"]]
    for key in sorted(k for k in groups if k not in used):
        plain = norm(groups[key]["title"])
        part = re.search(r"teil(\d)$", key)
        best, best_ratio = None, FUZZY_CUTOFF
        for ep in all_eps:
            ep_part = re.search(r"teil(\d)$", norm(ep["title"], keep_part=True))
            if (part and part.group(1)) != (ep_part and ep_part.group(1)):
                continue
            ratio = difflib.SequenceMatcher(None, plain, norm(ep["title"])).ratio()
            if ratio >= best_ratio:
                best, best_ratio = ep, ratio
        if best:
            best["_keys"].append(key)
            best["sources"] = sources_of(best["_keys"])
            best["available"] = True
            used.add(key)
    for season in seasons:
        for ep in season["episodes"]:
            del ep["_keys"]

    def entries(shaun):
        result = []
        for key, group in groups.items():
            if key not in used and group["shaun"] == shaun:
                result.append({"title": group["title"], "is_shaun_topic": shaun,
                               "sources": sources_of([key])})
        return sorted(result, key=lambda e: e["title"])

    return {"seasons": seasons, "other": entries(True) + entries(False)}
