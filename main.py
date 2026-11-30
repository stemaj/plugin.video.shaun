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

HANDLE = int(sys.argv[1])
BASE_URL = sys.argv[0]

V1 = "https://samplelib.com/lib/preview/mp4/sample-5s.mp4"
V2 = "https://download.blender.org/durian/trailer/sintel_trailer-480p.mp4"
V3 = "https://test-videos.co.uk/vids/bigbuckbunny/mp4/h264/360/Big_Buck_Bunny_360_10s_1MB.mp4"

SEASONS = {
    "1": {
        "title": "Staffel 1",
        "episodes": [("Folge 1", V1), ("Folge 2", V2), ("Folge 3", V3)],
    },
    "2": {
        "title": "Staffel 2",
        "episodes": [("Folge 1", V3), ("Folge 2", V1), ("Folge 3", V2)],
    },
}


def build_url(**query):
    return "{}?{}".format(BASE_URL, urlencode(query))


def list_seasons():
    for key, season in SEASONS.items():
        item = xbmcgui.ListItem(label=season["title"])
        xbmcplugin.addDirectoryItem(
            HANDLE, build_url(action="season", season=key), item, isFolder=True
        )
    xbmcplugin.endOfDirectory(HANDLE)


def list_episodes(season_key):
    season = SEASONS[season_key]
    for title, url in season["episodes"]:
        item = xbmcgui.ListItem(label=title)
        item.setProperty("IsPlayable", "true")
        item.setInfo("video", {"title": title, "mediatype": "video"})
        xbmcplugin.addDirectoryItem(HANDLE, url, item, isFolder=False)
    xbmcplugin.endOfDirectory(HANDLE)


def update_infocache():
    dialog = xbmcgui.Dialog()
    progress = xbmcgui.DialogProgress()
    progress.create("Infocache", ADDON.getLocalizedString(30003))
    try:
        seasons = infocache.fetch()
        infocache.save(xbmcvfs.translatePath(ADDON.getAddonInfo("profile")), seasons)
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
        mediathek.save(xbmcvfs.translatePath(ADDON.getAddonInfo("profile")), episodes)
        xbmc.log("plugin.video.shaun: %d Mediathek-Folgen gecached" % len(episodes), xbmc.LOGINFO)
    except Exception as exc:
        xbmc.log("plugin.video.shaun: mediathek refresh failed: %r" % exc, xbmc.LOGERROR)


def router(paramstring):
    params = dict(parse_qsl(paramstring))
    if params.get("action") == "infocache":
        update_infocache()
    elif params.get("action") == "season" and params.get("season") in SEASONS:
        list_episodes(params["season"])
    else:
        refresh_mediathek()
        list_seasons()


if __name__ == "__main__":
    router(sys.argv[2][1:])
