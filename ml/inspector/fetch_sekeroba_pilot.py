"""Fetch Şekeroba source imagery, terrain and ShakeMaps for the fixed pilot."""

from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

import numpy as np
from pyproj import Transformer
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import reproject, Resampling
from shapely.geometry import box, shape

from case_paths import ROOT
RAW = ROOT / "data/raw/sekeroba_pilot"
CRS = "EPSG:32637"
CENTER = (36.783344, 37.270502)
S2_DATES = ("2022-10-27", "2022-11-11", "2022-12-16", "2022-12-31",
            "2023-01-05", "2023-01-10", "2023-01-20", "2023-01-25", "2023-02-09")
S1_DATES = ("2022-12-23", "2023-01-04", "2023-01-16", "2023-01-28", "2023-02-09")
EARTH_SEARCH = "https://earth-search.aws.element84.com/v1"
PLANETARY = "https://planetarycomputer.microsoft.com"
E, N = Transformer.from_crs(4326, CRS, always_xy=True).transform(*CENTER)
# Align both 10 m and 30 m rasters to a common projected origin.
LEFT, TOP = math.floor((E - 4200) / 30) * 30, math.ceil((N + 5000) / 30) * 30
WIDTH, HEIGHT = 8400, 10020
BOUNDS = Transformer.from_crs(CRS, 4326, always_xy=True).transform_bounds(
    LEFT, TOP - HEIGHT, LEFT + WIDTH, TOP)


def request_json(url, body=None):
    data = None if body is None else json.dumps(body).encode()
    with urlopen(Request(url, data=data, headers={"Content-Type": "application/json"}), timeout=25) as response:
        return json.load(response)


def catalog(base, collection, start=None, end=None):
    body = dict(collections=[collection], bbox=list(BOUNDS), limit=100)
    if start:
        body["datetime"] = f"{start}T00:00:00Z/{end}T23:59:59Z"
    return request_json(base + "/search", body)["features"]


def signed_rtc(href):
    url = urlsplit(href)
    container = url.path.split("/")[1]
    token = request_json(f"{PLANETARY}/api/sas/v1/token/{url.netloc.split('.')[0]}/{container}")
    return href + "?" + token["token"].lstrip("?")


def crop(task):
    name, hrefs, resolution, categorical = task
    out = RAW / f"{name}.tif"
    if out.exists():
        with rasterio.open(out) as cached:
            return name, int(np.isfinite(cached.read(1)).sum())
    transform = from_origin(LEFT, TOP, resolution, resolution)
    merged = np.full((HEIGHT // resolution, WIDTH // resolution), np.nan, dtype=np.float32)
    # Prefer the first item wherever on-grid products overlap.
    for href in hrefs:
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_TIMEOUT="24",
                          GDAL_HTTP_MAX_RETRY="2"):
            try:
                with rasterio.open(href) as src:
                    result = np.full_like(merged, np.nan)
                    reproject(rasterio.band(src, 1), result, dst_transform=transform, dst_crs=CRS,
                              src_nodata=src.nodata, dst_nodata=np.nan,
                              resampling=Resampling.nearest if categorical else Resampling.bilinear)
            except Exception:
                # Signed RTC URLs can contain credentials. Keep them out of the traceback.
                raise RuntimeError(f"Unable to read source imagery for {name}") from None
        take = np.isfinite(result) & ~np.isfinite(merged)
        merged[take] = result[take]
    if not np.isfinite(merged).any():
        raise ValueError(f"{name} misses the entire study grid")
    tmp = out.with_suffix(f".{os.getpid()}.part.tif")
    with rasterio.open(tmp, "w", driver="GTiff", width=merged.shape[1], height=merged.shape[0], count=1,
                       dtype="float32", crs=CRS, transform=transform, nodata=np.nan, compress="deflate") as dst:
        dst.write(merged, 1)
    tmp.replace(out)
    return name, int(np.isfinite(merged).sum())


def shake(event):
    item = request_json(f"https://earthquake.usgs.gov/earthquakes/feed/v1.0/detail/{event}.geojson")
    product = item["properties"]["products"]["shakemap"][0]
    location = product["contents"]["download/grid.xml"]["url"]
    path = RAW / f"{event}_shakemap.xml"
    if not path.exists():
        with urlopen(location, timeout=30) as response:
            path.write_bytes(response.read())
    return dict(event=event, url=location, update_time=product["updateTime"])


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = {
            "optical": pool.submit(catalog, EARTH_SEARCH, "sentinel-2-l2a", S2_DATES[0], S2_DATES[-1]),
            "rtc": pool.submit(catalog, PLANETARY + "/api/stac/v1", "sentinel-1-rtc", S1_DATES[0], S1_DATES[-1]),
            "dem": pool.submit(catalog, EARTH_SEARCH, "cop-dem-glo-30"),
        }
        shakemaps = [pool.submit(shake, event) for event in ("us6000jllz", "us6000jlqa")]
        items = {name: future.result() for name, future in sources.items()}
        inventory = {"shake": [future.result() for future in shakemaps], "imagery": []}
    tasks, manifest = [], inventory["imagery"]
    site = box(*BOUNDS)
    for date in S2_DATES:
        matches = sorted((item for item in items["optical"] if item["properties"]["datetime"].startswith(date)
                          and "nir" in item["assets"] and "scl" in item["assets"]),
                         key=lambda item: ("37SBB" not in item["id"], item["id"]))
        if not matches:
            raise ValueError(f"Missing Sentinel-2 imagery for {date}")
        for asset in ("nir", "scl"):
            urls = [item["assets"][asset]["href"] for item in matches]
            tasks.append((f"s2_{date}_{asset}", urls, 10, asset == "scl"))
        manifest.extend(dict(sensor="Sentinel-2", date=date, item=i["id"],
                             nir=i["assets"]["nir"]["href"], scl=i["assets"]["scl"]["href"]) for i in matches)
    for date in S1_DATES:
        matches = [i for i in items["rtc"] if i["properties"]["datetime"].startswith(date)
                   and i["properties"].get("sat:relative_orbit") == 14 and shape(i["geometry"]).covers(site)]
        if len(matches) != 1:
            raise ValueError(f"Expected one Track 14 RTC item for {date}, found {len(matches)}")
        item = matches[0]
        manifest.append(dict(sensor="Sentinel-1 RTC", date=date, item=item["id"],
                             vv=item["assets"]["vv"]["href"], vh=item["assets"]["vh"]["href"]))
        for band in ("vv", "vh"):
            if not (RAW / f"s1_{date}_{band}.tif").exists():
                tasks.append((f"s1_{date}_{band}", [signed_rtc(item["assets"][band]["href"])], 10, False))
    dem = sorted(items["dem"], key=lambda i: i["id"])
    if not dem:
        raise ValueError("No terrain model in the catalog")
    dem_urls = [i["assets"]["data"]["href"].replace("s3://copernicus-dem-30m/",
                "https://copernicus-dem-30m.s3.amazonaws.com/") for i in dem]
    tasks.append(("elevation", dem_urls, 30, False))
    manifest.extend(dict(sensor="Copernicus DEM GLO-30", item=i["id"], href=i["assets"]["data"]["href"])
                    for i in dem)
    (RAW / "source_manifest.json").write_text(json.dumps(inventory, indent=2))
    errors = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        for task, future in [(task, pool.submit(crop, task)) for task in tasks]:
            try:
                print(*future.result(), flush=True)
            except Exception as error:
                errors.append(str(error))
                print(str(error), flush=True)
    if errors:
        raise RuntimeError(f"{len(errors)} pilot imagery crops unavailable")


if __name__ == "__main__":
    main()
