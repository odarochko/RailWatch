"""Fetch same-date terrain-corrected VV and VH on both tracks."""
from concurrent.futures import ThreadPoolExecutor
from case_paths import source_manifest

import json
import sys
from threading import Lock
from time import sleep
from urllib.error import HTTPError
from urllib.parse import urlsplit
from shapely.geometry import Point, box, shape

from fetch_sekeroba_pilot import BOUNDS, CENTER, PLANETARY, RAW, catalog, crop, signed_rtc

TOKENS = {}
TOKEN_LOCK = Lock()


def signed_asset(asset):
    url = urlsplit(asset)
    key = (url.netloc, url.path.split("/")[1])
    with TOKEN_LOCK:
        if key not in TOKENS:
            for attempt in range(4):
                try:
                    TOKENS[key] = signed_rtc(asset).split("?", 1)[1]
                    break
                except HTTPError as error:
                    if error.code != 429 or attempt == 3:
                        raise
                    sleep(3 * (attempt + 1))
        return asset + "?" + TOKENS[key]


def fetch(entry):
    track, date = entry["track"], entry["date"]
    for band in ("vv", "vh"):
        urls = entry[band]
        existing = f"s1_{date}_{band}" if track == 14 else f"rtc_{track}_{date}_{band}"
        name = existing if (RAW / f"{existing}.tif").exists() else f"rtc_{track}_{date}_{band}"
        if not (RAW / f"{name}.tif").exists():
            crop((name, [signed_asset(url) for url in urls], 10, False))
    print(track, date, flush=True)
    return entry


def discover():
    keys = set()
    for filename in ("asf_radar_control_scenes.geojson", "asf_radar_extended_scenes.geojson"):
        inventory = json.loads(source_manifest(RAW, filename).read_text())
        keys.update((int(p["pilot_track"]), p["startTime"][:10])
                    for p in (f["properties"] for f in inventory["features"]))
    dates = sorted({d for _, d in keys})
    base = f"{PLANETARY}/api/stac/v1"
    with ThreadPoolExecutor(max_workers=8) as pool:
        by_date = dict(zip(dates, pool.map(lambda d: catalog(base, "sentinel-1-rtc", d, d), dates)))
        items = []
        for track, date in sorted(keys):
            matches = [i for i in by_date[date] if i["properties"].get("sat:relative_orbit") == track
                       and {"vv", "vh"} <= i["assets"].keys() and shape(i["geometry"]).intersects(box(*BOUNDS))]
            matches.sort(key=lambda i: (not shape(i["geometry"]).covers(Point(*CENTER)), i["id"]))
            if matches:
                assets = {band: [i["assets"][band]["href"] for i in matches] for band in ("vv", "vh")}
                items.append(dict(track=track, date=date, items=[i["id"] for i in matches], **assets))
            else:
                print(f"Track {track} {date}: {len(matches)} covering RTC items", flush=True)
    return items


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    name = "rtc_historical_sources.json"
    if "--discover" in sys.argv:
        inputs = discover()
    else:
        inputs = json.loads(source_manifest(RAW, name).read_text())
    with ThreadPoolExecutor(max_workers=8) as pool:
        manifest = list(pool.map(fetch, inputs))
    if "--discover" in sys.argv:
        (RAW / name).write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
