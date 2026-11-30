# Shaun das Schaf

A Kodi video add-on for **Shaun the Sheep** (German: *Shaun das Schaf*). It lists the episodes by
season, using the German KiKA numbering, and plays the freely available videos from the German
media libraries.

> **Unofficial.** This add-on is not affiliated with Aardman, KiKA, WDR, ARD or SRF. All videos,
> images and texts belong to their respective owners. They are only linked, not stored or
> redistributed. Icon and fanart come from [TVmaze](https://www.tvmaze.com/).

## Features

- Seasons 1 to 7 with all episodes, titles, plots and first broadcast info taken from the
  [Wikipedia episode list](https://de.wikipedia.org/wiki/Shaun_das_Schaf#Liste_der_Folgen).
- Playable episodes are found via [MediathekViewWeb](https://mediathekviewweb.de/) (KiKA, WDR, ARD, SRF).
  Episodes without a video are shown in gray.
- "Weitere Folgen" collects videos that match no season episode, for example specials.
- Episode images, loaded in the background after the list is shown and cached locally.
- Search by episode title.
- Selectable video quality (low, medium, high), default is medium.
- English and German user interface.

The list of available videos is refreshed every time the add-on starts. There is no official API
for the episode list, so the add-on reads the Wikipedia page and may stop working when it changes.

## Requirements

Kodi 20 (Nexus) or newer.

## Installation

1. Zip the `plugin.video.shaun` folder, or download a zip from the
   [GitHub releases](https://github.com/stemaj/plugin.video.shaun/releases).
2. In Kodi: *Add-ons → Install from zip file*, and select the zip.

For development, clone the repository into the Kodi `addons` folder and restart Kodi.

## Settings

| Group | Setting | Description |
| --- | --- | --- |
| Playback | Video quality | Low, medium or high. Falls back to the next best quality if missing |
| Cache | Infocache | Reloads the episode list from Wikipedia into the local cache |
| Cache | Clear cache | Deletes the cached images and the list of available videos (reloaded on next start) |

## Caches

Stored in the add-on profile (`userdata/addon_data/plugin.video.shaun`):

- `infocache.json`: seasons and episodes from Wikipedia
- `mediathek.json`: available videos from MediathekViewWeb
- `images.json`: episode image URLs

## License

[MIT](LICENSE), for the source code only.
