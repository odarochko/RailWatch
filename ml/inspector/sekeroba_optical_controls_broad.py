"""Select disjoint 15-day controls using clean Sentinel-2 masks along the survey line."""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta
from functools import lru_cache

import numpy as np
import rasterio
from rasterio.vrt import WarpedVRT
from rasterio.transform import from_origin
from rasterio.windows import Window
from scipy.ndimage import binary_erosion

from case_paths import source_manifest
from fetch_sekeroba_pilot import RAW, CRS, LEFT, TOP, WIDTH, HEIGHT, crop
from sekeroba_image_tracking import railway, source_grid, SEARCH_PX
from sekeroba_optical_controls import (CENTERS, ENDPOINTS, EVENT_START, fetch_month,
                                      fetch_crops, measure_controls, summarize, plot, OUT)


def scan_scene(item, positions):
    day, items = item
    px = np.asarray(positions)
    margin = 24 + SEARCH_PX + 3
    left, top = px.min(axis=0) - margin
    right, bottom = px.max(axis=0) + margin + 1
    window = Window(left, top, right - left, bottom - top)
    cached = RAW / f"s2_{day}_scl.tif"
    if cached.exists():
        grid, _ = source_grid(cached)
        scl = grid[top:bottom, left:right]
    else:
        url = items[0]["assets"]["scl"]["href"]
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_TIMEOUT="16",
                          GDAL_HTTP_MAX_RETRY="1"), rasterio.open(url) as src:
            with WarpedVRT(src, crs=CRS, transform=from_origin(LEFT, TOP, 10, 10),
                           width=WIDTH // 10, height=HEIGHT // 10) as vrt:
                scl = vrt.read(1, window=window, masked=True).filled(0)
    valid = binary_erosion(np.isin(scl, [4, 5]), iterations=2)
    radius = 24 + SEARCH_PX
    allowed = {int(d): bool(valid[y-radius:y+radius, x-radius:x+radius].all())
               for d, (x, y) in zip(ENDPOINTS, px - (left, top))}
    return day, np.array([allowed[d-250] and allowed[d+250] for d in CENTERS])


def choose(items):
    track, anchor, _ = railway()
    tr = from_origin(LEFT, TOP, 10, 10)
    positions = [tuple(int(v) for v in ((~tr) * tuple(track.interpolate(anchor+d).coords[0])))
                 for d in ENDPOINTS]
    possible = [(a, a+timedelta(days=15)) for a in sorted(items)
                if a+timedelta(days=15) in items and a+timedelta(days=15) < EVENT_START]
    days = sorted({d for pair in possible for d in pair})
    masks = {}
    with ThreadPoolExecutor(max_workers=12) as pool:
        calls = {pool.submit(scan_scene, (d, items[d]), positions): d for d in days}
        for future in as_completed(calls):
            d = calls[future]
            try:
                _, masks[d] = future.result()
            except (OSError, ValueError, rasterio.errors.RasterioError) as error:
                print(f"Mask unavailable {d}: {type(error).__name__}", flush=True)
    pairs = []
    for a, b in possible:
        if a not in masks or b not in masks:
            continue
        both = masks[a] & masks[b]
        if both[len(CENTERS)//2]:
            q = max(float(items[d][0]["properties"].get("eo:cloud_cover", 100)) for d in (a,b))
            pairs.append((a, b, q, int(both.sum())))

    @lru_cache(None)
    def best(i):
        if i == len(pairs):
            return ()
        next_i = next((j for j in range(i+1, len(pairs)) if pairs[j][0] > pairs[i][1]), len(pairs))
        return min(((pairs[i],) + best(next_i), best(i+1)),
                   key=lambda p: (-len(p), -sum(x[3] for x in p), sum(x[2] for x in p), p))

    return [(a,b,q) for a,b,q,_ in best(0)]


def pinned_controls(fetch):
    inventory = json.loads(source_manifest(RAW, "optical_controls_broad_sources.json").read_text())
    pairs = [(date.fromisoformat(row["start"]), date.fromisoformat(row["end"]), row["maximum_tile_cloud_pct"])
             for row in inventory["pairs"]]
    if fetch:
        tasks = [(f"s2_{day}_{band}", [scene["assets"][band] for scene in scenes], 10, band == "scl")
                 for day, scenes in inventory["scenes"].items() for band in ("nir", "scl")]
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(crop, tasks))
    return pairs


def discover_controls():
    months = [(2022,m) for m in range(2,13)] + [(2023,1)]
    items = {}
    with ThreadPoolExecutor(max_workers=7) as pool:
        for values in pool.map(fetch_month, months):
            for item in values:
                if not any(f"_{tile}_" in item["id"] for tile in ("37SBB", "37SCB")):
                    continue
                if all(item["assets"].get(band, {}).get("href", "").startswith("https://")
                       for band in ("nir", "scl")):
                    d = date.fromisoformat(item["properties"]["datetime"][:10])
                    items.setdefault(d, []).append(item)
    for day, scenes in list(items.items()):
        scenes.sort(key=lambda item: ("_37SBB_" not in item["id"], item["id"]))
        if "_37SBB_" not in scenes[0]["id"]:
            del items[day]
    pairs = choose(items)
    print("Mask-screened pairs", len(pairs), pairs, flush=True)
    fetch_crops(pairs, items, manifest_name="optical_controls_broad_sources.json",
                selection="February 2022 through 24 January 2023; disjoint 15-day pairs; select using the local Sentinel-2 scene mask, maximizing pair count, then railway coverage, then minimizing tile cloud")
    return pairs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--fetch", action="store_true", help="download the pinned historical crops")
    choice.add_argument("--discover", action="store_true", help="select pairs from the current catalog")
    args = parser.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    pairs = discover_controls() if args.discover else pinned_controls(args.fetch)
    raw = measure_controls(pairs)
    out = summarize(raw)
    raw.to_csv(OUT / "optical_iqr_control_measurements.csv", index=False)
    out.to_csv(OUT / "optical_iqr_controls.csv", index=False)
    plot(out, scope=f"Broader-season controls, {pairs[0][0]:%B %Y} to {pairs[-1][1]:%B %Y}")
    print(out[out.center_m.eq(0)].to_string(index=False), flush=True)
    print(out.groupby("chip_m").above_upper_fence.agg(["count","sum"]).to_string(), flush=True)


if __name__ == "__main__":
    main()
