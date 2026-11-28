"""Compare Şekeroba earthquake optical tracking with disjoint 15-day controls."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from functools import lru_cache
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from fetch_sekeroba_pilot import RAW, EARTH_SEARCH, catalog, crop
from sekeroba_image_tracking import OUT, S2, load_image, measure, railway, verify_matcher

EVENT_START, EVENT_END = (date.fromisoformat(d) for d in S2[0][1:])
MIN_SUPPORT = 8
CENTERS = np.arange(-2200, 2201, 100)
ENDPOINTS = np.arange(-2450, 2451, 100)
SEASONS = range(2017, 2023)


def fetch_month(ym):
    first = date(*ym, 1)
    following = date(first.year + (first.month == 12), first.month % 12 + 1, 1)
    return catalog(EARTH_SEARCH, "sentinel-2-l2a", first.isoformat(),
                   min(following - timedelta(days=1), EVENT_START - timedelta(days=1)).isoformat())


def pick_pairs(items):
    pairs = []
    for start in sorted(items):
        end = start + timedelta(days=15)
        if end not in items:
            continue
        if not (items[start][0]["id"].startswith("S2B") and items[end][0]["id"].startswith("S2A")):
            continue
        cloud = max(float(items[d][0]["properties"].get("eo:cloud_cover", 100)) for d in (start, end))
        if cloud <= 35:
            pairs.append((start, end, cloud))

    @lru_cache(None)
    def best(index):
        if index == len(pairs):
            return ()
        pair = pairs[index]
        next_index = next((i for i in range(index + 1, len(pairs)) if pairs[i][0] > pair[1]), len(pairs))
        return min(((pair,) + best(next_index), best(index + 1)),
                   key=lambda selected: (-len(selected), sum(p[2] for p in selected), selected))

    return best(0)


def select_controls():
    months = [(year + (m == 1), m) for year in SEASONS for m in (10, 11, 12, 1)]
    by_date = {}
    with ThreadPoolExecutor(max_workers=7) as pool:
        for month_items in pool.map(fetch_month, months):
            for item in month_items:
                if not any(f"_{tile}_" in item["id"] for tile in ("37SBB", "37SCB")):
                    continue
                if all(item["assets"].get(band, {}).get("href", "").startswith("https://")
                       for band in ("nir", "scl")):
                    acquisition = date.fromisoformat(item["properties"]["datetime"][:10])
                    by_date.setdefault(acquisition, []).append(item)
    for day, items in list(by_date.items()):
        items.sort(key=lambda item: ("_37SBB_" not in item["id"], item["id"]))
        if "_37SBB_" not in items[0]["id"]:
            del by_date[day]
    return pick_pairs(by_date), by_date


def fetch_crops(pairs, items, manifest_name="optical_controls_sources.json", selection=None):
    days = sorted({day for a, b, _ in pairs for day in (a, b)})
    manifest = {
        "selection": selection or "Oct-Jan seasons 2017-18 through 2022-23, 15-day S2B to S2A, 35% maximum primary-tile cloud; maximize nonoverlapping pair count then minimize summed tile cloud",
        "pairs": [{"start": str(a), "end": str(b), "maximum_tile_cloud_pct": cloud} for a, b, cloud in pairs],
        "scenes": {str(d): [{"id": i["id"], "assets": {k: i["assets"][k]["href"] for k in ("nir", "scl")}}
                            for i in items[d]] for d in days},
    }
    (RAW / manifest_name).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    tasks = [(f"s2_{day}_{asset}", [i["assets"][asset]["href"] for i in items[day]], 10, asset == "scl")
             for day in days for asset in ("nir", "scl")]
    with ThreadPoolExecutor(max_workers=8) as pool:
        for name, valid in pool.map(crop, tasks):
            print(name, valid, flush=True)


def measure_controls(pairs):
    verify_matcher()
    track, anchor, _ = railway()
    points = [track.interpolate(anchor + v) for v in ENDPOINTS]
    rows = []
    for start, end in [(a, b) for a, b, _ in pairs] + [(EVENT_START, EVENT_END)]:
        before, pre_ok, transform = load_image("S2 optical", str(start))
        after, post_ok, other = load_image("S2 optical", str(end))
        if transform != other:
            raise ValueError(f"Crop transforms differ for {start} and {end}")
        coords = [(int(y), int(x)) for x, y in ((~transform) * (p.x, p.y) for p in points)]
        for half in (16, 24):
            matches = {int(v): measure(before, after, pre_ok, post_ok, y, x, half)
                       for v, (y, x) in zip(ENDPOINTS, coords)}
            for center in CENTERS:
                south, north = matches[center - 250], matches[center + 250]
                de = north.get("east_m", np.nan) - south.get("east_m", np.nan)
                dn = north.get("north_m", np.nan) - south.get("north_m", np.nan)
                ok = south["status"] == north["status"] == "usable"
                rows.append(dict(pair="event" if start == EVENT_START else "control",
                                 start=str(start), end=str(end), chip_m=20 * half, center_m=center,
                                 south_status=south["status"], north_status=north["status"],
                                 difference_m=np.hypot(de, dn) if ok else np.nan))
        print(f"Matched {start} to {end}", flush=True)
    return pd.DataFrame(rows)


def summarize(raw):
    keys = ["chip_m", "center_m"]
    ctl = raw[raw.pair.eq("control")].groupby(keys)["difference_m"]
    q = ctl.quantile([.25, .75]).unstack().rename(columns={.25: "q1_m", .75: "q3_m"})
    out = q.join(ctl.agg(usable_controls="count", max_control_m="max"))
    out["lower_m"] = (out.q1_m - 1.5 * (out.q3_m - out.q1_m)).clip(lower=0)
    out["upper_m"] = out.q3_m + 1.5 * (out.q3_m - out.q1_m)
    event = raw[raw.pair.eq("event")].set_index(keys).difference_m.rename("event_m")
    out = out.join(event)
    supported = out.usable_controls.ge(MIN_SUPPORT)
    out["above_upper_fence"] = out.event_m.gt(out.upper_m).where(supported & out.event_m.notna())
    return out.reset_index()


def plot(out, scope="Fall and winter controls", filename="optical_iqr_controls.png"):
    fig, axes = plt.subplots(2, 1, figsize=(9.2, 6.4), sharex=True, sharey=True, layout="constrained")
    for (window, data), ax in zip(out.groupby("chip_m"), axes):
        x = data.center_m / 1000
        keep = data.usable_controls.ge(MIN_SUPPORT)
        ax.fill_between(x, data.lower_m, data.upper_m, where=keep, color="#4A9A94",
                        alpha=.29, linewidth=0, label=f"IQR screening band ({MIN_SUPPORT}+ usable controls)")
        ax.plot(x, data.event_m, color="#183B69", linewidth=2,
                marker=".", markersize=3, label="Earthquake pair")
        ax.axvline(0, color="#A64937", linewidth=1, linestyle=":", label="Documented crossing")
        ax.set_title(f"{window} m matching window", loc="left", fontweight="bold")
        ax.set_ylabel("500 m difference (m)")
        ax.set_ylim(bottom=0)
        ax.grid(axis="y", color="#D9E0E7", linewidth=.7)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].legend(frameon=False, loc="upper left", ncol=2, fontsize=8.5)
    axes[-1].set_xlabel("Distance along railway from crossing (km, north positive)")
    fig.suptitle(f"Şekeroba optical tracking vs pre-earthquake controls\n{scope}", fontweight="bold", fontsize=13)
    fig.savefig(OUT / filename, dpi=210)
    plt.close(fig)


def main():
    pairs, items = select_controls()
    print(f"Selected {len(pairs)} disjoint pairs: {pairs}", flush=True)
    fetch_crops(pairs, items)
    raw = measure_controls(pairs)
    out = summarize(raw)
    OUT.mkdir(parents=True, exist_ok=True)
    raw.to_csv(OUT / "optical_iqr_seasonal_measurements.csv", index=False)
    out.to_csv(OUT / "optical_iqr_seasonal_controls.csv", index=False)
    plot(out, filename="optical_iqr_seasonal_controls.png")
    print(out[out.center_m.eq(0)].to_string(index=False))
    print(out.groupby("chip_m").above_upper_fence.agg(["count", "sum"]).to_string())


if __name__ == "__main__":
    main()
