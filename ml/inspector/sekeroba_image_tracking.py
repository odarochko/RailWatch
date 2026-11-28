"""Measure local Sentinel-2 and Sentinel-1 RTC image shifts on the Şekeroba railway."""

from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from scipy.ndimage import binary_erosion
from scipy.signal import correlate2d
from shapely.geometry import LineString, Point

from fetch_sekeroba_pilot import CENTER, CRS, RAW
from railwatch.raster_stack import grid_issues

from case_paths import OUT, ROOT, source_manifest
TR = ROOT / "data/raw/turkiye_2023"
S2 = (
    ("event", "2023-01-25", "2023-02-09"),
    ("control1", "2023-01-05", "2023-01-20"),
    ("control2", "2022-12-16", "2022-12-31"),
    ("control3", "2022-10-27", "2022-11-11"),
    ("control_replacement", "2023-01-10", "2023-01-25"),
)
S1 = (
    ("event", "2023-01-28", "2023-02-09"),
    ("control1", "2023-01-16", "2023-01-28"),
    ("control2", "2023-01-04", "2023-01-16"),
    ("control3", "2022-12-23", "2023-01-04"),
)
OFFSETS = (-2200, -1100, -550, 0, 550, 1100, 2200)
SEARCH_PX = 4
MIN_NCC = 0.70
MAX_CLOSURE_PX = 0.35


def railway():
    source = gpd.read_file(source_manifest(TR / "geometry", "prior_corridor.geojson")).to_crs(CRS)
    track = source.loc[source.site.eq("sekeroba") & source.role.eq("rail_centerline"), "geometry"].item()
    if track.coords[0][1] > track.coords[-1][1]:
        track = LineString(list(track.coords)[::-1])
    point = Point(Transformer.from_crs(4326, CRS, always_xy=True).transform(*CENTER))
    anchor = track.project(point)
    if track.distance(point) > 5 or min(anchor, track.length - anchor) < 2500:
        raise ValueError("Check railway geometry around the photographed crossing")
    return track, anchor, source.loc[source.site.eq("sekeroba") & ~source.role.eq("rail_centerline")]


def source_grid(path, reference=None):
    with rasterio.open(path) as raster:
        if reference is not None:
            with rasterio.open(reference) as ref:
                if grid_issues(raster, ref):
                    raise ValueError(f"Misaligned study crop: {path}")
        return raster.read(1, masked=True).astype(float).filled(np.nan), raster.transform


def load_image(sensor, date):
    if sensor == "S2 optical":
        path = RAW / f"s2_{date}_nir.tif"
        image, transform = source_grid(path)
        classification, _ = source_grid(RAW / f"s2_{date}_scl.tif", path)
        # Retain only vegetation or bare/urban land and erode the mask by 20 m.
        valid = binary_erosion(np.isin(classification, [4, 5]), iterations=2)
        return image, valid & np.isfinite(image) & (image > 0), transform
    path = RAW / f"s1_{date}_vv.tif"
    image, transform = source_grid(path)
    valid = np.isfinite(image) & (image > 0)
    amplitude = np.full_like(image, np.nan)
    amplitude[valid] = 10 * np.log10(image[valid])
    return amplitude, valid, transform


def ncc_shift(template, search):
    template = template - template.mean()
    norm_template = np.linalg.norm(template)
    if not norm_template:
        return (np.nan, np.nan, np.nan)
    ones = np.ones(template.shape)
    summed = correlate2d(search, ones, mode="valid")
    squares = correlate2d(search ** 2, ones, mode="valid")
    denom = norm_template * np.sqrt(np.maximum(squares - summed ** 2 / template.size, 0))
    numerator = correlate2d(search, template, mode="valid")
    ncc = np.full_like(numerator, -np.inf)
    np.divide(numerator, denom, out=ncc, where=denom > 0)
    row, col = np.unravel_index(np.argmax(ncc), ncc.shape)
    peak = ncc[row, col]
    if not (0 < row < ncc.shape[0] - 1 and 0 < col < ncc.shape[1] - 1 and np.isfinite(peak)):
        return (np.nan, np.nan, np.nan)
    # Refine the peak independently in the row and column directions.
    refined = []
    for before, after in ((ncc[row - 1, col], ncc[row + 1, col]), (ncc[row, col - 1], ncc[row, col + 1])):
        curvature = before - 2 * peak + after
        delta = 0.5 * (before - after) / curvature if np.isfinite(curvature) and curvature < 0 else 0
        refined.append(delta)
    return row + refined[0] - SEARCH_PX, col + refined[1] - SEARCH_PX, peak


def measure(before, after, good_before, good_after, row, col, half):
    radius = half + SEARCH_PX
    if min(row, col) < radius or row + radius > before.shape[0] or col + radius > before.shape[1]:
        return dict(status="outside_grid")
    chip = np.s_[row-half:row+half, col-half:col+half]
    region = np.s_[row-radius:row+radius, col-radius:col+radius]
    if not (good_before[region].all() and good_after[region].all()):
        return dict(status="input_masked")
    f_row, f_col, forward = ncc_shift(before[chip], after[region])
    b_row, b_col, reverse = ncc_shift(after[chip], before[region])
    closure = np.hypot(f_row + b_row, f_col + b_col)
    ncc = min(forward, reverse)
    if not np.isfinite(closure):
        return dict(status="no_interior_match")
    status = "usable" if ncc >= MIN_NCC and closure <= MAX_CLOSURE_PX else "low_match_quality"
    return dict(status=status, east_m=f_col * 10, north_m=-f_row * 10,
                min_ncc=ncc, closure_m=closure * 10)


def benchmark_values(route):
    raw = ROOT / "data/raw/alternative_deformation/turkiye"
    samples = {}
    for product, names in {
        "GIV": ("giv_EW.tif", "giv_NS.tif"),
        "COSI-Corr": ("cosicorr_East.tif", "cosicorr_North.tif"),
    }.items():
        values = []
        for name in names:
            with rasterio.open(raw / name) as raster:
                if raster.crs.to_string() != CRS:
                    raise ValueError(f"Unverified optical benchmark grid: {name}")
                values.append(np.ma.vstack(list(raster.sample(zip(route.east, route.north), masked=True)))[:, 0]
                              .astype(float).filled(np.nan))
        samples[product] = dict(zip(("east", "north"), values))
    return samples


def track_images(track, anchor):
    # Include all endpoint locations required by the 45 positions on the 4.4 km route.
    positions = np.arange(-2450, 2451, 50)
    points = [track.interpolate(anchor + distance) for distance in positions]
    route = pd.DataFrame(dict(offset_m=positions, east=[p.x for p in points], north=[p.y for p in points]))
    benchmarks = benchmark_values(route)
    point_results, diffs = [], []
    for sensor, intervals in (("S2 optical", S2), ("S1 RTC VV map-plane", S1)):
        images = {date: load_image(sensor, date) for date in {date for _, start, end in intervals for date in (start, end)}}
        for role, start, end in intervals:
            before, valid_pre, transform = images[start]
            after, valid_post, other = images[end]
            if transform != other:
                raise ValueError(f"Inconsistent grid for {sensor}, {start}–{end}")
            for half in (16, 24):
                matches = []
                for point in route.itertuples(index=False):
                    col, row = (~transform) * (point.east, point.north)
                    result = measure(before, after, valid_pre, valid_post, int(row), int(col), half)
                    matches.append(result)
                df = pd.DataFrame(matches, index=route.offset_m)
                shared = dict(sensor=sensor, pair_role=role, start=start, end=end, chip_m=20*half)
                point_results.append(pd.concat([route, df.reset_index(drop=True)], axis=1).assign(**shared))
                for offset in range(-2200, 2201, 100):
                    south, north = offset - 250, offset + 250
                    a, b = df.loc[south], df.loc[north]
                    valid = a.status == b.status == "usable"
                    record = dict(shared, center_m=offset, south_status=a.status, north_status=b.status,
                                  usable=valid)
                    if valid:
                        d_e, d_n = b.east_m - a.east_m, b.north_m - a.north_m
                        record.update(east_m=d_e, north_m=d_n, difference_m=np.hypot(d_e, d_n),
                                      worst_endpoint_closure_m=max(a.closure_m, b.closure_m))
                    if sensor == "S2 optical" and role == "event":
                        south_idx, north_idx = (np.searchsorted(positions, edge) for edge in (south, north))
                        for product, components in benchmarks.items():
                            for component in ("east", "north"):
                                field = components[component]
                                record[f"{product}_{component}_m"] = field[north_idx] - field[south_idx]
                    diffs.append(record)
    return pd.concat(point_results, ignore_index=True), pd.DataFrame(diffs)


def verify_matcher():
    from scipy.ndimage import gaussian_filter, shift

    rng = np.random.default_rng(42)
    original = gaussian_filter(rng.normal(size=(80, 80)), sigma=1.2)
    moved = shift(original, (0.38, -0.32), order=3, mode="reflect")
    valid = np.ones(original.shape, dtype=bool)
    result = measure(original, moved, valid, valid, 40, 40, 16)
    np.testing.assert_allclose([result["east_m"], result["north_m"]], [-3.2, -3.8], atol=0.6)


def historical_support(differences):
    key = ["sensor", "chip_m", "center_m"]
    controls = differences.loc[differences.pair_role.ne("event")]
    prior = controls.groupby(key).difference_m.agg(usable_controls="count", max_control_difference_m="max")
    event = differences.loc[differences.pair_role.eq("event")].join(prior, on=key).copy()
    event["excess_m"] = event.difference_m - event.max_control_difference_m
    return event


def optical_agreement(event):
    rows = []
    optical = event.loc[event.sensor.eq("S2 optical") & event.usable]
    for chip, data in optical.groupby("chip_m"):
        for product in ("GIV", "COSI-Corr"):
            reference = data[[f"{product}_east_m", f"{product}_north_m"]].to_numpy()
            observed = data[["east_m", "north_m"]].to_numpy()
            common = np.isfinite(reference).all(axis=1)
            error = np.linalg.norm(observed[common] - reference[common], axis=1)
            rows.append(dict(chip_m=chip, product=product, common_positions=int(common.sum()),
                             median_vector_disagreement_m=np.median(error),
                             p95_vector_disagreement_m=np.percentile(error, 95)))
    return pd.DataFrame(rows)


def plot_optical(event):
    import matplotlib.pyplot as plt

    optical = event.loc[event.sensor.eq("S2 optical")]
    fig, axes = plt.subplots(2, 1, sharex=True, sharey=True, figsize=(9, 6), layout="constrained")
    for (chip, data), axis in zip(optical.groupby("chip_m"), axes):
        x = data.center_m / 1000
        axis.plot(x, data.difference_m, color="#24517d", marker="o", markersize=3, label="Earthquake pair")
        axis.plot(x, data.max_control_difference_m.where(data.usable_controls.eq(3)),
                  color="#a46a3f", linestyle="--", label="Maximum of three pre-event pairs")
        axis.axvline(0, color="#333333", alpha=.65, linewidth=1, label="Documented crossing")
        axis.set_ylabel("500 m difference (m)")
        axis.set_title(f"{chip} m matching window")
        axis.grid(alpha=.2)
    axes[0].legend(loc="upper right", fontsize=8)
    axes[-1].set_xlabel("Distance from crossing along the railway (km)")
    fig.savefig(OUT / "optical_event_and_controls.png", dpi=150)
    plt.close(fig)


def main():
    verify_matcher()
    track, anchor, _ = railway()
    points, differences = track_images(track, anchor)
    OUT.mkdir(parents=True, exist_ok=True)
    points.to_csv(OUT / "image_tracking_endpoints.csv", index=False)
    differences.to_csv(OUT / "image_tracking_500m.csv", index=False)
    summary = differences.groupby(["sensor", "chip_m", "pair_role", "start", "end"], sort=False).agg(
        positions=("usable", "size"), usable=("usable", "sum"), median_difference_m=("difference_m", "median"),
        p95_difference_m=("difference_m", lambda x: x.quantile(.95)),
        median_worst_endpoint_closure_m=("worst_endpoint_closure_m", "median"),
    )
    summary.to_csv(OUT / "image_tracking_summary.csv")
    event = historical_support(differences)
    event.to_csv(OUT / "image_tracking_event_support.csv", index=False)
    optical_agreement(event).to_csv(OUT / "optical_benchmark_agreement.csv", index=False)
    plot_optical(event)
    print(summary.to_string())


if __name__ == "__main__":
    main()
