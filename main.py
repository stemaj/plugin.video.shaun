import sys
from urllib.parse import urlencode, parse_qsl

import xbmcgui
import xbmcplugin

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


def router(paramstring):
    params = dict(parse_qsl(paramstring))
    if params.get("action") == "season" and params.get("season") in SEASONS:
        list_episodes(params["season"])
    else:
        list_seasons()


if __name__ == "__main__":
    router(sys.argv[2][1:])
