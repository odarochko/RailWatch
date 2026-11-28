"""Screen Şekeroba radar brightness and interferometric coherence against matched controls."""
from case_paths import source_manifest

import json
import xml.etree.ElementTree as ET

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from rasterio.features import geometry_mask
from rasterio.windows import Window
from scipy.spatial import cKDTree
from shapely.ops import substring

from sekeroba_radar_controls import CENTERS, CRS, EVENTS, OUT, RAW, SWATHS, prepared_track, railway

MIN_CONTROLS = 8


def plan():
    extended = json.loads(source_manifest(RAW, "asf_radar_extended_pairs.json").read_text())
    planned = {}
    for track, event in EVENTS.items():
        days = pd.date_range(end=event.split("_")[0], periods=4, freq="12D").strftime("%Y-%m-%d")
        controls = list(zip(days[:-1], days[1:])) + extended[str(track)]
        planned[track] = [event, *("_".join(pair) for pair in controls)]
    return planned


def rtc_path(track, date, band):
    path = RAW / f"rtc_{track}_{date}_{band}.tif"
    if track == 14 and not path.is_file():
        return RAW / f"s1_{date}_{band}.tif"
    return path


def brightness(track, pairs, sections):
    masks = None
    rows = []
    for dates in pairs:
        before, after = dates.split("_")
        for band in ("vv", "vh"):
            paths = [rtc_path(track, date, band) for date in (before, after)]
            if not all(p.is_file() for p in paths):
                continue
            with rasterio.open(paths[0]) as first, rasterio.open(paths[1]) as second:
                grid = first.transform, first.shape, first.crs
                if grid != (second.transform, second.shape, second.crs):
                    raise ValueError(f"Brightness grids differ for Track {track} {dates} {band}")
                if masks is None:
                    masks = [geometry_mask([section], transform=first.transform, out_shape=first.shape,
                                           invert=True) for section in sections]
                    common_grid = grid
                if grid != common_grid:
                    raise ValueError(f"Brightness grid changes for Track {track} {dates} {band}")
                a, b = first.read(1), second.read(1)
            good = np.isfinite(a) & np.isfinite(b) & (a > 0) & (b > 0)
            changes = np.full(a.shape, np.nan, dtype=float)
            changes[good] = 10 * np.abs(np.log10(b[good]) - np.log10(a[good]))
            for center, mask in zip(CENTERS, masks, strict=True):
                selected = changes[good & mask]
                value = np.median(selected) if len(selected) >= .8 * mask.sum() else np.nan
                rows.append((track, dates, band.upper(), center, value, len(selected)))
    return rows


def coherence_window(merged, xy):
    with rasterio.open(merged / "lon.rdr.vrt") as x, rasterio.open(merged / "lat.rdr.vrt") as y:
        shape = ((x.height + 15) // 16, (x.width + 15) // 16)
        coarse = np.stack([x.read(1, out_shape=shape), y.read(1, out_shape=shape)], axis=-1)
        row, col = np.unravel_index(np.argmin(np.sum((coarse - xy.mean(axis=0))**2, axis=-1)), shape)
        left = max(0, int((col + .5) * x.width / shape[1]) - 760)
        top = max(0, int((row + .5) * x.height / shape[0]) - 440)
        window = Window(left, top, min(1520, x.width-left), min(880, x.height-top))
        lon = x.read(1, window=window)
        lat = y.read(1, window=window)
    return window, lon, lat


def burst_layout(vrt, window):
    sources = ET.parse(vrt).getroot().findall(".//SimpleSource")
    layout = np.zeros((int(window.height), int(window.width)), dtype=np.uint8)
    for index, source in enumerate(sources, start=1):
        dst = {key: int(value) for key, value in source.find("DstRect").attrib.items()}
        rect = Window(dst["xOff"], dst["yOff"], dst["xSize"], dst["ySize"])
        if rasterio.windows.intersect(rect, window):
            span = rasterio.windows.intersection(rect, window)
            row = int(span.row_off - window.row_off)
            col = int(span.col_off - window.col_off)
            layout[row:row+int(span.height), col:col+int(span.width)] = index
        yield index, source, rect, layout


def flattened_samples(folder, track, window):
    merged = folder / "merged"
    product = ET.parse(folder / f"secondary/IW{SWATHS[track]}.xml").getroot()
    metadata = {node.attrib.get("name"): float(node.findtext("value")) for node in product.iter("property")
                if node.attrib.get("name") in ("rangepixelsize", "radarwavelength")}
    factor = 4*np.pi*metadata["rangepixelsize"]/metadata["radarwavelength"]
    paths = [merged / f"{name}.slc.vrt" for name in ("reference", "secondary")]
    with rasterio.open(paths[0]) as ref, rasterio.open(paths[1]) as sec:
        a, b = ref.read(1, window=window), sec.read(1, window=window)
    phase = np.full(a.shape, np.nan, dtype=np.float32)
    for index, source, rect, sec_layout in burst_layout(paths[1], window):
        if not rasterio.windows.intersect(rect, window):
            continue
        src = {key: int(value) for key, value in source.find("SrcRect").attrib.items()}
        span = rasterio.windows.intersection(rect, window)
        raster_window = Window(span.col_off-rect.col_off+src["xOff"],
                               span.row_off-rect.row_off+src["yOff"], span.width, span.height)
        path = folder / f"fine_offsets/IW{SWATHS[track]}/range_{index:02d}.off.vrt"
        with rasterio.open(path) as off:
            values = off.read(1, window=raster_window)
        r, c = int(span.row_off-window.row_off), int(span.col_off-window.col_off)
        phase[r:r+int(span.height), c:c+int(span.width)] = values
    *_, ref_last = burst_layout(paths[0], window)
    ref_layout = ref_last[-1]
    valid = (ref_layout == sec_layout) & (ref_layout > 0) & (a != 0) & (b != 0)
    valid &= np.isfinite(a) & np.isfinite(b) & np.isfinite(phase) & (abs(phase) < 1e5)
    interferogram = a*np.conj(b)*np.exp(-1j*factor*np.where(valid, phase, 0))
    return a, b, interferogram, valid


def coherence(track, pairs, xy):
    folders = prepared_track(track)
    rows = []
    project = Transformer.from_crs(4326, CRS, always_xy=True)
    for dates in pairs:
        folder = folders.get(dates)
        if folder is None or not (folder / "PICKLE/mergebursts").is_file():
            continue
        window, lon, lat = coherence_window(folder / "merged", xy)
        geocoded = np.isfinite(lon) & np.isfinite(lat) & (lon != 0) & (lat != 0)
        distances, index = cKDTree(np.column_stack(project.transform(lon[geocoded], lat[geocoded]))).query(
            np.column_stack(project.transform(*xy.T)))
        yy, xx = np.where(geocoded)
        a, b, interferogram, valid = flattened_samples(folder, track, window)
        for center, i, distance in zip(CENTERS, index, distances, strict=True):
            y, x = yy[i], xx[i]
            value, count = np.nan, 0
            if distance < 30 and 5 <= y < a.shape[0]-5 and 30 <= x < a.shape[1]-30:
                patch = np.s_[y-5:y+6, x-30:x+31]
                good = valid[patch]
                count = int(good.sum())
                if count >= .8 * good.size:
                    value = abs(interferogram[patch][good].sum(dtype=np.complex128)) / np.sqrt(
                        np.sum(abs(a[patch][good])**2, dtype=float)*np.sum(abs(b[patch][good])**2, dtype=float))
            rows.append((track, dates, "Coherence", center, value, count))
    return rows


def analyze(rows, name, units, low, high):
    data = pd.DataFrame(rows, columns=["track", "dates", "metric", "center_m", "value", "pixels"])
    data["event"] = data.dates.eq(data.track.map(EVENTS))
    key = ["track", "metric", "center_m"]
    history = data.loc[~data.event].groupby(key).value
    bands = history.agg(controls="count", control_min="min", control_max="max")
    bands = bands.join(history.quantile([.25, .75]).unstack().rename(columns={.25:"q1", .75:"q3"}))
    iqr = bands.q3 - bands.q1
    bands["lower"] = (bands.q1 - 1.5*iqr).clip(lower=low)
    bands["upper"] = bands.q3 + 1.5*iqr
    if high is not None:
        bands["upper"] = bands.upper.clip(upper=high)
    bands.loc[bands.controls < MIN_CONTROLS, ["lower", "upper"]] = np.nan
    result = data.loc[data.event].set_index(key)[["value", "pixels"]].join(bands, how="outer").reset_index()
    result["flagged"] = result.value.lt(result.lower) if name == "coherence" else result.value.gt(result.upper)
    result["flagged"] = result.flagged.astype("boolean").where(result.value.notna() & result.lower.notna())
    data.to_csv(OUT / f"radar_{name}_control_measurements.csv", index=False)
    result.to_csv(OUT / f"radar_{name}_controls.csv", index=False)
    metrics = sorted(data.metric.unique(), reverse=True)
    fig, ax = plt.subplots(len(metrics), 2, figsize=(10, 2.65*len(metrics)+1.25), sharex=True,
                           sharey="row", squeeze=False, layout="constrained")
    for row, metric in enumerate(metrics):
        for col, track in enumerate(EVENTS):
            a = ax[row, col]
            series = result.loc[result.track.eq(track) & result.metric.eq(metric)].sort_values("center_m")
            x = series.center_m / 1000
            a.fill_between(x, series.lower, series.upper, color="#86b5ae", alpha=.55, label="Historical IQR band (8+ pairs)")
            a.plot(x, series.value, "-o", lw=1.7, ms=2.5, color="#1e466d", label="Earthquake pair")
            a.axvline(0, lw=1, ls=":", color="#b54132", label="Documented crossing")
            a.set_title(f"Track {track} · {metric}" if name == "brightness" else f"Track {track}", loc="left")
            a.grid(axis="y", alpha=.24)
            a.spines[["top", "right"]].set_visible(False)
            if name == "coherence":
                a.set_ylim(0, 1)
            if col == 0:
                a.set_ylabel(units)
            if row == len(metrics)-1:
                a.set_xlabel("Distance from crossing (km)")
    handles, labels = ax[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncol=3, frameon=False)
    title = "Radar brightness change" if name == "brightness" else "Radar phase consistency"
    fig.suptitle(f"Şekeroba · {title}", weight="bold")
    fig.savefig(OUT / f"radar_{name}_controls.png", dpi=180)
    plt.close(fig)
    print(name, result[result.center_m.eq(0)].to_string(index=False), flush=True)


def main():
    track, anchor, _ = railway()
    geographic = Transformer.from_crs(CRS, 4326, always_xy=True)
    sections = [substring(track, anchor+c-250, anchor+c+250).buffer(120) for c in CENTERS]
    xy = np.array([geographic.transform(*track.interpolate(anchor+c).coords[0]) for c in CENTERS])
    import sys
    selected = sys.argv[1:] or ["brightness", "coherence"]
    planned = plan()
    if "brightness" in selected:
        rows = [row for view, pairs in planned.items() for row in brightness(view, pairs, sections)]
        analyze(rows, "brightness", "Median absolute change (dB)", 0, None)
    if "coherence" in selected:
        phase_pairs = planned.copy()
        # The original January pair failed alignment. Use a 12-day gap with both scenes cached.
        phase_pairs[21] = ["2022-10-25_2022-11-06" if dates == "2022-01-10_2022-01-22" else dates
                           for dates in planned[21]]
        rows = [row for view, pairs in phase_pairs.items() for row in coherence(view, pairs, xy)]
        analyze(rows, "coherence", "Interferometric coherence", 0, 1)


if __name__ == "__main__":
    main()
