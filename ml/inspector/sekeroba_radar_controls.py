"""Sample Track 14 and Track 21 range and azimuth offsets on the same railway."""
import os
from pathlib import Path
import warnings
import xml.etree.ElementTree as ET

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer

from fetch_sekeroba_slc import ROOT, RAW
from rasterio.errors import NotGeoreferencedWarning
from sekeroba_image_tracking import CRS, OUT, railway

WORK = ROOT / "data/work/sekeroba_radar_controls"
EVENTS = {14: "2023-01-28_2023-02-09", 21: "2023-01-29_2023-02-10"}
SWATHS = {14: 3, 21: 2}
CENTERS = np.arange(-2200,2201,100)
LIMITS = {"range": (0.5, 5, 3), "azimuth": (3.0, 3, 3)}


def sample_isce_vrt(path, xy, grid_origin):
    attrs = dict(line.split(None, 1) for line in path.with_suffix(".rsc").read_text().splitlines() if line.strip())
    col = np.rint((xy[:, 0] - float(attrs["X_FIRST"])) / float(attrs["X_STEP"]) - grid_origin).astype(int)
    row = np.rint((xy[:, 1] - float(attrs["Y_FIRST"])) / float(attrs["Y_STEP"]) - grid_origin).astype(int)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", NotGeoreferencedWarning)
        with rasterio.open(path) as src:
            if src.shape != (int(attrs["LENGTH"]), int(attrs["WIDTH"])) or attrs["UNIT"] != "m":
                raise ValueError(f"Unexpected ISCE grid metadata for {path}")
            raster = src.read(1)
    inside = (col >= 0) & (col < raster.shape[1]) & (row >= 0) & (row < raster.shape[0])
    result = np.full(len(xy), np.nan)
    result[inside] = raster[row[inside], col[inside]]
    result[result == float(attrs.get("NO_DATA_VALUE", "-10000"))] = np.nan
    return result


def prepared_track(track):
    root = WORK / f"{track:03d}"
    jobs = {p.name:p for p in root.iterdir() if p.is_dir() and "_" in p.name} if root.exists() else {}
    if track == 14:
        jobs[EVENTS[14]] = ROOT / "data/work/sekeroba_isce/event"
    return jobs


def published_file(track, direction, std=False):
    published = Path(os.environ.get("RAILWATCH_PUBLISHED_RADAR", RAW / "published_radar"))
    event = EVENTS[track].replace("-", "")
    track_id = "A014" if track == 14 else "D021"
    code = "RG" if direction == "range" else "AZ"
    names = {"range": ("offRg_ERA5_SET", "offRgStd"), "azimuth": ("offAz", "offAzStd")}
    return published / f"S1_{track_id}_{event}_OFF_{code}" / code / f"{names[direction][std]}.geo.vrt"


def endpoints():
    track, anchor, _ = railway()
    coordinate = Transformer.from_crs(CRS, 4326, always_xy=True)
    points = np.array([track.interpolate(anchor+d).coords[0]
                       for d in np.r_[CENTERS - 250, CENTERS + 250]])
    return np.column_stack(coordinate.transform(points[:,0],points[:,1]))


def movement_spacing(track, folder):
    reference = ET.parse(folder / f"reference/IW{SWATHS[track]}.xml").getroot()
    ranges = {float(p.findtext("value")) for p in reference.iter("property")
              if p.get("name") == "rangepixelsize"}
    range_pixel, = ranges
    path = published_file(track, "range").with_suffix(".rsc")
    attrs = dict(line.split(None, 1) for line in path.read_text().splitlines() if line.strip())
    earth, height, az = [float(attrs[name]) for name in ("EARTH_RADIUS", "HEIGHT", "AZIMUTH_PIXEL_SIZE")]
    return range_pixel, az * earth / (earth + height)


def geocoded_values(folder, xy):
    merged = folder / "merged"
    arrays = {}
    for key in ("filt_dense_offsets", "dense_offsets_cov", "dense_offsets_snr"):
        with rasterio.open(merged / f"{key}.bil.geo.vrt") as src:
            if not all(src.bounds.left <= x < src.bounds.right and src.bounds.bottom < y <= src.bounds.top
                       for x, y in xy):
                raise ValueError(f"The route is outside {src.name}")
            arrays[key] = np.vstack(list(src.sample(xy, masked=True))).astype(float)
    return arrays["filt_dense_offsets"], arrays["dense_offsets_cov"], arrays["dense_offsets_snr"][:,0]


def add_rows(rows, track, direction, label, dates, xy_m, std_m, usable):
    half = len(CENTERS)
    counts = usable[:half] & usable[half:]
    for i, at in enumerate(CENTERS):
        rows.append({"track": track, "direction": direction, "pair": label, "dates": dates,
                     "center_m": at, "usable": bool(counts[i]),
                     "difference_m": (xy_m[i+half] - xy_m[i]) if counts[i] else np.nan,
                     "max_endpoint_fit_std_m": max(std_m[i], std_m[i+half]) if counts[i] else np.nan})


def edge_values(folder, xy):
    from scipy.spatial import cKDTree
    path = folder / "edge_offsets/matches_checked.csv"
    d = pd.read_csv(path)
    project = Transformer.from_crs(4326, CRS, always_xy=True)
    grid = np.column_stack(project.transform(d.lon.to_numpy(), d.lat.to_numpy()))
    query = np.column_stack(project.transform(xy[:,0], xy[:,1]))
    distance, i = cKDTree(grid).query(query)
    selected = d.iloc[i]
    displacement = selected[["azimuth_px","range_px"]].to_numpy()
    covariance = selected[["range_var","azimuth_var"]].to_numpy()
    snr = selected.snr.where(selected.valid_patch & (distance <= 150), 0).to_numpy()
    return displacement, covariance, snr


def measurements(edge_tracks=()):
    xy = endpoints()
    rows = []
    for track in EVENTS:
        for direction in LIMITS:
            for origin in (0, .5):
                value = sample_isce_vrt(published_file(track, direction), xy, origin)
                std = sample_isce_vrt(published_file(track, direction, std=True), xy, origin)
                ok = np.isfinite(value) & np.isfinite(std) & (std>=0) & (std<=LIMITS[direction][0])
                add_rows(rows, track, direction, f"published_{origin:g}", EVENTS[track], value, std, ok)
        for dates, folder in sorted(prepared_track(track).items()):
            use_edge = track in edge_tracks
            marker = "edge_offsets/matches_checked.csv" if use_edge else "PICKLE/geocodeoffsets"
            if not (folder / marker).is_file():
                continue
            scales = movement_spacing(track, folder)
            offsets, covariance, snr = edge_values(folder, xy) if use_edge else geocoded_values(folder, xy)
            for c, direction in enumerate(LIMITS):
                fit_limit, a14_snr, d21_snr = LIMITS[direction]
                scale = scales[c]
                value = offsets[:, 1-c] * scale
                variance = covariance[:, c]
                std = np.sqrt(np.where(variance > 0, variance, np.nan)) * scale
                snr_min = a14_snr if track == 14 else d21_snr
                okay = (np.abs(value) <= 5) & (std <= fit_limit) & (snr >= 1) & (
                    (snr >= snr_min) | (np.abs(value) > 3*std))
                add_rows(rows, track, direction, "event" if dates == EVENTS[track] else "control", dates, value, std, okay)
    return pd.DataFrame(rows)


def summarize(d):
    key = ["track", "direction", "center_m"]
    control = (d[d.pair.eq("control")].assign(magnitude=lambda x: x.difference_m.abs())
               .groupby(key).magnitude)
    q = control.quantile([.25,.75]).unstack().reindex(columns=[.25,.75])
    q.columns = ["q1_m","q3_m"]
    controls = control.agg(usable_controls="count", observed_max_m="max").join(q)
    controls["iqr_upper_m"] = controls.q3_m + 1.5*(controls.q3_m-controls.q1_m)
    curves = d[~d.pair.eq("control")].pivot(index=key,columns="pair",values="difference_m").join(controls)
    curves["usable_controls"] = curves.usable_controls.fillna(0).astype(int)
    curves["outside_observed_controls"] = (curves.event.abs() - curves.observed_max_m).gt(1e-6).where(
        curves.event.notna() & curves.usable_controls.ge(3))
    curves["outside_iqr"] = (curves.event.abs() - curves.iqr_upper_m).gt(1e-6).where(
        curves.event.notna() & curves.usable_controls.ge(8))
    return curves.reset_index()


def replay_controls(measurements):
    controls = measurements.loc[measurements.pair.eq("control")].copy()
    controls["magnitude"] = controls.difference_m.abs()
    rows = []
    for (track, direction), group in controls.groupby(["track", "direction"]):
        history = group.pivot(index="center_m", columns="dates", values="magnitude")
        for dates, target in history.items():
            peers = history.drop(columns=dates)
            eligible = target.notna() & peers.count(axis=1).ge(8)
            q1 = peers.quantile(.25, axis=1)
            q3 = peers.quantile(.75, axis=1)
            exceeds = eligible & (target - (q3 + 1.5 * (q3 - q1))).gt(1e-6)
            rows.append(dict(track=track, direction=direction, control_pair=dates,
                             eligible=int(eligible.sum()), exceeds=int(exceeds.sum()),
                             crossing_exceeds=exceeds.loc[0] if eligible.loc[0] else None))
    return pd.DataFrame(rows)


def plot(curves, filename="radar_14_21_controls.png", track21_edge=False, subtitle=None):
    fig, axes = plt.subplots(2,2, figsize=(10.8,6.3),sharex=True,sharey="row",layout="constrained")
    for col, track in enumerate(EVENTS):
        for row, direction in enumerate(LIMITS):
            ax = axes[row,col]
            d = curves[(curves.track==track)&(curves.direction==direction)]
            width = d.iqr_upper_m.where(d.usable_controls.ge(8))
            x = d.center_m / 1000
            ax.fill_between(x, -width, width, color="#6CA9A0", alpha=.33, linewidth=0,
                            label="IQR screening band (8+ controls)")
            ax.plot(x, d.event, "-o", color="#1E466D",lw=1.6,ms=2.7,label="Local earthquake pair")
            ax.axvline(0,color="#A43D30",linewidth=.9,linestyle=":",label="Documented crossing")
            ax.axhline(0,color="#ACBAC0",lw=.7)
            ax.spines[["top","right"]].set_visible(False)
            suffix = " · edge test" if track == 21 and track21_edge else ""
            ax.set_title(f"Track {track} · {direction}{suffix}",loc="left",fontweight="bold")
            if col==0:
                ax.set_ylabel("Signed 500 m difference (m)")
            if row==1:
                ax.set_xlabel("Distance from crossing (km)")
            ax.grid(axis="y",color="#DFE8E9",lw=.6)
            ax.set_axisbelow(True)
    axes[0,0].legend(fontsize=8,frameon=False,loc="best")
    title = "Şekeroba · Sentinel-1 range and azimuth tracking"
    if subtitle:
        title += f"\n{subtitle}"
    fig.suptitle(title, fontweight="bold", fontsize=15)
    fig.savefig(OUT / filename,dpi=180)
    plt.close(fig)


def compare_matched_settings():
    data = measurements(edge_tracks=(14, 21))
    curves = summarize(data)
    data.to_csv(OUT / "radar_14_21_matched_measurements.csv", index=False)
    curves.to_csv(OUT / "radar_14_21_matched_controls.csv", index=False)
    plot(curves, filename="radar_14_21_matched_controls.png", track21_edge=True)
    print(curves[curves.center_m.eq(0)].to_string(index=False))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    compare_matched_settings()
