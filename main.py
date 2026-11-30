import sys
from urllib.parse import urlencode, parse_qsl

import xbmc
import xbmcaddon
import xbmcgui
import xbmcplugin
import xbmcvfs

ADDON = xbmcaddon.Addon()
sys.path.insert(0, xbmcvfs.translatePath(ADDON.getAddonInfo("path") + "/resources/lib"))
import infocache  # noqa: E402
import mediathek  # noqa: E402
import structure  # noqa: E402

HANDLE = int(sys.argv[1])
BASE_URL = sys.argv[0]

PROFILE = xbmcvfs.translatePath(ADDON.getAddonInfo("profile"))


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
        label = "Staffel %d" % season["number"]
        if season["name"]:
            label += ": " + season["name"]
        add_folder(label, action="season", season=season["number"])
    if data["other"]:
        add_folder("Weitere Folgen", action="other")
    if data["related"]:
        add_folder("Weitere Treffer", action="related")
    xbmcplugin.endOfDirectory(HANDLE)


def quality():
    return ("low", "medium", "hd")[min(max(ADDON.getSettingInt("quality"), 0), 2)]


def add_entry(label, title, plot="", episode=None, season=None, sources=()):
    item = xbmcgui.ListItem(label=label)
    info = {"title": title, "plot": plot, "mediatype": "episode" if episode else "video"}
    if episode:
        info["episode"] = episode
    if season:
        info["season"] = season
    item.setInfo("video", info)
    url = structure.pick_url(sources, quality())
    if url:
        item.setProperty("IsPlayable", "true")
    else:
        url = build_url(action="noop")
    xbmcplugin.addDirectoryItem(HANDLE, url, item, isFolder=False)


def list_season(number):
    data = load_structure()
    for season in data["seasons"]:
        if season["number"] != number:
            continue
        for ep in season["episodes"]:
            label = "%02d. %s" % (ep["kika_nr"], ep["title"])
            if not ep["available"]:
                label = "[COLOR gray]%s[/COLOR]" % label
            add_entry(label, ep["title"], ep["plot"], ep["kika_nr"], number, ep["sources"])
    xbmcplugin.setContent(HANDLE, "episodes")
    xbmcplugin.endOfDirectory(HANDLE)


def list_mediathek(key):
    for ep in load_structure()[key]:
        src = ep["sources"][0]
        label = ep["title"] if key == "other" else "%s: %s" % (src["topic"], ep["title"])
        add_entry(label, ep["title"], src.get("description") or "", sources=ep["sources"])
    xbmcplugin.endOfDirectory(HANDLE)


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
    # Beim Start aktualisieren; bei Fehlern bleibt der alte Cache bestehen
    try:
        episodes = mediathek.fetch()
        mediathek.save(PROFILE, episodes)
        xbmc.log("plugin.video.shaun: %d Mediathek-Folgen gecached" % len(episodes), xbmc.LOGINFO)
    except Exception as exc:
        xbmc.log("plugin.video.shaun: mediathek refresh failed: %r" % exc, xbmc.LOGERROR)


def router(paramstring):
    params = dict(parse_qsl(paramstring))
    action = params.get("action")
    if action == "infocache":
        update_infocache()
    elif action == "season":
        list_season(int(params["season"]))
    elif action in ("other", "related"):
        list_mediathek(action)
    elif action == "noop":
        pass
    else:
        refresh_mediathek()
        if infocache.load(PROFILE) is None:
            try:
                infocache.save(PROFILE, infocache.fetch())
            except Exception as exc:
                xbmc.log("plugin.video.shaun: infocache failed: %r" % exc, xbmc.LOGERROR)
        list_root()


if __name__ == "__main__":
    router(sys.argv[2][1:])
