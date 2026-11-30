import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode, parse_qsl

import xbmc
import xbmcaddon
import xbmcgui
import xbmcplugin
import xbmcvfs

ADDON = xbmcaddon.Addon()
sys.path.insert(0, xbmcvfs.translatePath(ADDON.getAddonInfo("path") + "/resources/lib"))
import imagecache  # noqa: E402
import infocache  # noqa: E402
import mediathek  # noqa: E402
import structure  # noqa: E402

HANDLE = int(sys.argv[1])
BASE_URL = sys.argv[0]

PROFILE = xbmcvfs.translatePath(ADDON.getAddonInfo("profile"))
IMAGES = imagecache.ImageCache(PROFILE)
MAX_WORKERS = 4
MEDIATHEK_TTL = 3600  # Sekunden, bis die Mediathek-Daten neu geladen werden
missing_images = []


def tr(string_id, *args):
    return ADDON.getLocalizedString(string_id).format(*args)


def build_url(**query):
    return "{}?{}".format(BASE_URL, urlencode(query))


def load_structure():
    return structure.build(infocache.load(PROFILE), mediathek.load(PROFILE))


def add_folder(label, **query):
    xbmcplugin.addDirectoryItem(
        HANDLE, build_url(**query), xbmcgui.ListItem(label=label), isFolder=True
    )


def list_root():
    data = load_structure()
    for season in data["seasons"]:
        label = tr(30011, season["number"])
        if season["name"]:
            label += ": " + season["name"]
        add_folder(label, action="season", season=season["number"])
    if data["other"]:
        add_folder(tr(30012), action="other")
    add_folder(tr(30015), action="search")
    xbmcplugin.endOfDirectory(HANDLE, cacheToDisc=False)


def quality():
    return ("low", "medium", "hd")[min(max(ADDON.getSettingInt("quality"), 0), 2)]


def add_entry(label, title, plot="", episode=None, season=None, sources=()):
    item = xbmcgui.ListItem(label=label)
    tag = item.getVideoInfoTag()
    tag.setTitle(title)
    tag.setPlot(plot)
    tag.setMediaType("episode" if episode else "video")
    if episode:
        tag.setEpisode(episode)
    if season:
        tag.setSeason(season)
    page_urls = [src["url_website"] for src in sources if src.get("url_website")]
    image = next((IMAGES.get(u) for u in page_urls if IMAGES.get(u)), "")
    if image:
        item.setArt({"thumb": image, "poster": image, "landscape": image})
    else:
        missing_images.extend(u for u in page_urls if u not in IMAGES)
    url = structure.pick_url(sources, quality())
    if url:
        item.setProperty("IsPlayable", "true")
    else:
        url = build_url(action="noop")
    xbmcplugin.addDirectoryItem(HANDLE, url, item, isFolder=False)


def add_season_episode(ep, number, prefix=""):
    label = "%s%02d. %s" % (prefix, ep["kika_nr"], ep["title"])
    if not ep["available"]:
        label = "[COLOR gray]%s[/COLOR]" % label
    add_entry(label, ep["title"], ep["plot"], ep["kika_nr"], number, ep["sources"])


def add_other_episode(ep):
    src = ep["sources"][0]
    label = ep["title"] if ep["is_shaun_topic"] else "%s: %s" % (src["topic"], ep["title"])
    add_entry(label, ep["title"], src.get("description") or "", sources=ep["sources"])


def list_season(number):
    data = load_structure()
    for season in data["seasons"]:
        if season["number"] != number:
            continue
        for ep in season["episodes"]:
            add_season_episode(ep, number)
    xbmcplugin.setContent(HANDLE, "episodes")
    xbmcplugin.endOfDirectory(HANDLE, cacheToDisc=False)
    load_images()


def list_other():
    for ep in load_structure()["other"]:
        add_other_episode(ep)
    xbmcplugin.endOfDirectory(HANDLE, cacheToDisc=False)
    load_images()


def search(query):
    if not query:
        query = xbmcgui.Dialog().input(tr(30016))
        # Ergebnisliste als eigene URL öffnen, damit sie sich später aktualisieren lässt
        xbmcplugin.endOfDirectory(HANDLE, succeeded=False)
        if query:
            xbmc.executebuiltin("Container.Update(%s)" % build_url(action="search", q=query))
        return
    needle = query.lower()
    data = load_structure()
    found = 0
    for season in data["seasons"]:
        for ep in season["episodes"]:
            if needle in ep["title"].lower() or needle in ep.get("title_en", "").lower():
                add_season_episode(ep, season["number"], prefix="S%d: " % season["number"])
                found += 1
    for ep in data["other"]:
        if needle in ep["title"].lower():
            add_other_episode(ep)
            found += 1
    if not found:
        xbmcgui.Dialog().notification(tr(30015), tr(30017), xbmcgui.NOTIFICATION_INFO)
    xbmcplugin.setContent(HANDLE, "episodes")
    xbmcplugin.endOfDirectory(HANDLE, cacheToDisc=False)
    load_images()


def clear_cache():
    IMAGES.clear()
    try:
        os.remove(os.path.join(PROFILE, mediathek.CACHE_FILE))
    except OSError:
        pass
    xbmcgui.Dialog().notification(tr(30013), tr(30014), xbmcgui.NOTIFICATION_INFO)


def load_images():
    """Lädt fehlende Folgenbilder nach der Anzeige und aktualisiert die Liste, falls noch offen."""
    pages = list(dict.fromkeys(missing_images))
    if not pages:
        return
    monitor = xbmc.Monitor()
    new = 0
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        for page_url, image in pool.map(imagecache.fetch_image, pages):
            if image is not None:
                IMAGES.put(page_url, image)
                new += 1
            if monitor.abortRequested():
                break
    if new:
        IMAGES.save()
        if xbmc.getInfoLabel("Container.FolderPath") == BASE_URL + sys.argv[2]:
            xbmc.executebuiltin("Container.Refresh")


def update_infocache():
    dialog = xbmcgui.Dialog()
    progress = xbmcgui.DialogProgress()
    progress.create("Infocache", ADDON.getLocalizedString(30003))
    try:
        seasons = infocache.fetch()
        infocache.save(PROFILE, seasons)
    except Exception as exc:
        xbmc.log("plugin.video.shaun: infocache failed: %r" % exc, xbmc.LOGERROR)
        progress.close()
        dialog.notification("Infocache", ADDON.getLocalizedString(30005).format(exc),
                            xbmcgui.NOTIFICATION_ERROR)
        return
    progress.close()
    count = sum(len(x["episodes"]) for x in seasons)
    dialog.notification("Infocache",
                        ADDON.getLocalizedString(30004).format(len(seasons), count),
                        xbmcgui.NOTIFICATION_INFO)


def refresh_mediathek():
    # Bei Fehlern bleibt der alte Cache bestehen
    try:
        episodes = mediathek.fetch()
        mediathek.save(PROFILE, episodes)
        xbmc.log("plugin.video.shaun: %d Mediathek-Folgen gecached" % len(episodes), xbmc.LOGINFO)
    except Exception as exc:
        xbmc.log("plugin.video.shaun: mediathek refresh failed: %r" % exc, xbmc.LOGERROR)


def refresh_infocache():
    try:
        infocache.save(PROFILE, infocache.fetch())
    except Exception as exc:
        xbmc.log("plugin.video.shaun: infocache failed: %r" % exc, xbmc.LOGERROR)


def start():
    """Zeigt die Staffeln sofort aus dem Cache und aktualisiert veraltete Daten danach.

    Nur beim allerersten Start (leerer Cache) wird vor der Anzeige geladen.
    """
    cached = mediathek.load(PROFILE)
    if cached is None:
        refresh_mediathek()
    if infocache.load(PROFILE) is None:
        refresh_infocache()
    list_root()
    if cached is not None and time.time() - cached.get("updated", 0) > MEDIATHEK_TTL:
        refresh_mediathek()


def router(paramstring):
    params = dict(parse_qsl(paramstring))
    action = params.get("action")
    if action == "infocache":
        update_infocache()
    elif action == "season":
        list_season(int(params["season"]))
    elif action == "other":
        list_other()
    elif action == "search":
        search(params.get("q", ""))
    elif action == "clear_cache":
        clear_cache()
    elif action == "noop":
        pass
    else:
        start()


if __name__ == "__main__":
    router(sys.argv[2][1:])
