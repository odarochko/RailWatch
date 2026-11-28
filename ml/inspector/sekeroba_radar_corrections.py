"""Apply physical range corrections to the matched Şekeroba controls."""
from case_paths import source_manifest

import argparse
import json

import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from rasterio.windows import Window
from scipy.interpolate import RegularGridInterpolator
from scipy.spatial import cKDTree

from sekeroba_radar_controls import (
    CENTERS, CRS, EVENTS, OUT, RAW, WORK, endpoints, plot, prepared_track, published_file, summarize,
)

CACHE = WORK / "corrections"


def acquisitions():
    result = {}
    for name in ("asf_radar_control_scenes.geojson", "asf_radar_extended_scenes.geojson"):
        for feature in json.loads(source_manifest(RAW, name).read_text())["features"]:
            props = feature["properties"]
            start = pd.Timestamp(props["startTime"])
            stop = pd.Timestamp(props["stopTime"])
            result[int(props["pilot_track"]), str(start.date())] = start + (stop - start) / 2
    return result


def geometry(track, xy):
    merged = prepared_track(track)[EVENTS[track]] / "merged"
    with rasterio.open(merged / "lon.rdr.vrt") as x, rasterio.open(merged / "lat.rdr.vrt") as y:
        shape = ((x.height + 15) // 16, (x.width + 15) // 16)
        coarse = np.stack([x.read(1, out_shape=shape), y.read(1, out_shape=shape)], axis=-1)
        row, col = np.unravel_index(np.argmin(np.sum((coarse - xy.mean(axis=0)) ** 2, axis=-1)), shape)
        left = max(0, int((col + .5) * x.width / shape[1]) - 600)
        top = max(0, int((row + .5) * x.height / shape[0]) - 500)
        window = Window(left, top, min(1200, x.width-left), min(1000, x.height-top))
        lon, lat = x.read(1, window=window), y.read(1, window=window)
    project = Transformer.from_crs(4326, CRS, always_xy=True)
    valid = (lon != 0) & (lat != 0) & np.isfinite(lon) & np.isfinite(lat)
    tree = cKDTree(np.column_stack(project.transform(lon[valid], lat[valid])))
    dist, index = tree.query(np.column_stack(project.transform(*xy.T)))
    if np.any(dist > 40):
        raise ValueError(f"Track {track} LOS geometry too far from railway endpoints")
    with rasterio.open(merged / "los.rdr.vrt") as los:
        incidence = los.read(1, window=window)[valid][index]
    if not np.all((incidence > 15) & (incidence < 60)):
        raise ValueError(f"Invalid Track {track} incidence")
    meta = dict(line.split(None, 1) for line in published_file(track, "range").with_suffix(".rsc")
                .read_text().splitlines() if line.strip())
    return np.deg2rad(incidence), np.deg2rad(float(meta["HEADING"]))


def tide(time, xy, incidence, heading):
    from pysolid import calc_solid_earth_tides_grid

    x0, y0 = xy.min(axis=0) - .005
    x1, y1 = xy.max(axis=0) + .005
    dx, dy = .005, .005
    width, length = int(np.ceil((x1-x0)/dx)) + 1, int(np.ceil((y1-y0)/dy)) + 1
    meta = dict(X_FIRST=x0, Y_FIRST=y0, X_STEP=dx, Y_STEP=dy, WIDTH=width, LENGTH=length)
    grid = calc_solid_earth_tides_grid(time.to_pydatetime(), meta, step_size=0, verbose=False)
    axes = y0 + dy*np.arange(length), x0 + dx*np.arange(width)
    e, n, u = [RegularGridInterpolator(axes, component)(xy[:, ::-1]) for component in grid]
    # Positive offset increases slant range. Right-looking radar points across the flight direction.
    return np.sin(incidence) * (np.cos(heading)*e - np.sin(heading)*n) - np.cos(incidence)*u


def atmosphere(profile, xy, heights, incidence):
    from scipy.integrate import trapezoid

    axes = (profile["latitude"], profile["longitude"])
    h, temperature, humidity = (RegularGridInterpolator(axes, values.transpose(1, 2, 0))(xy[:, ::-1])
                                for values in (profile["z"]/9.80665, profile["t"], profile["q"]))
    values = []
    pressure = profile["level"]
    for z, t, q, height in zip(h, temperature, humidity, heights, strict=True):
        order = np.argsort(z)
        z, t, q, p = z[order], t[order], q[order], pressure[order]
        if not (z[0] <= height < z[-1]):
            raise ValueError("DEM endpoint outside ERA5 pressure-level profile")
        surface_p = np.exp(np.interp(height, z, np.log(p)))
        e = p*q/(.622 + .378*q)
        wet = (22.1/t + 373900/t**2)*e
        above = z > height
        wet_delay = 1e-6 * trapezoid(np.r_[np.interp(height, z, wet), wet[above]], np.r_[height, z[above]])
        lat = np.deg2rad(xy[len(values), 1])
        dry_delay = .0022768 * surface_p / (1 - .00266*np.cos(2*lat) - .00000028*height)
        values.append(dry_delay + wet_delay)
    return np.asarray(values)/np.cos(incidence)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--era5", action="store_true")
    args = parser.parse_args()
    data = pd.read_csv(OUT / "radar_14_21_matched_measurements.csv")
    corrected = data.copy()
    times = acquisitions()
    xy = endpoints()
    na = len(CENTERS)
    with rasterio.open(RAW / "elevation.tif") as dem:
        x, y = Transformer.from_crs(4326, dem.crs, always_xy=True).transform(*xy.T)
        heights = np.asarray([row[0] for row in dem.sample(zip(x, y))])
    rows = []
    for track in EVENTS:
        incidence, heading = geometry(track, xy)
        series = data[data.track.eq(track) & data.direction.eq("range") & data.pair.isin(("event","control"))]
        for dates, group in series.groupby("dates"):
            start, stop = dates.split("_")
            delays = []
            tides = []
            for date in (start, stop):
                time = times[track, date]
                tides.append(tide(time, xy, incidence, heading))
                if args.era5:
                    profile = np.load(CACHE / f"era5_{time.round('h'):%Y%m%dT%H}.npz")
                    delays.append(atmosphere(profile, xy, heights, incidence))
            tide_change = tides[1] - tides[0]
            tropo_change = delays[1] - delays[0] if args.era5 else np.zeros_like(tide_change)
            tide_diff = tide_change[na:] - tide_change[:na]
            tropo_diff = tropo_change[na:] - tropo_change[:na]
            by_center = pd.DataFrame(dict(center_m=CENTERS, set_m=tide_diff, era5_m=tropo_diff)).set_index("center_m")
            sampled = by_center.loc[group.center_m]
            corrected.loc[group.index, "difference_m"] -= sampled.sum(axis=1).to_numpy()
            rows.append(by_center.assign(track=track, dates=dates).reset_index())
    label = "era5_set" if args.era5 else "set_only"
    curves = summarize(corrected)
    pd.concat(rows).to_csv(OUT / f"radar_14_21_{label}_adjustments.csv", index=False)
    curves.to_csv(OUT / f"radar_14_21_{label}_controls.csv", index=False)
    corrected.to_csv(OUT / f"radar_14_21_{label}_measurements.csv", index=False)
    subtitle = "Range corrected for ERA5 and solid Earth tides" if args.era5 else "Range corrected for solid Earth tides"
    plot(curves, filename=f"radar_14_21_{label}_controls.png", track21_edge=True, subtitle=subtitle)
    print(curves[curves.center_m.eq(0)].to_string(index=False))


if __name__ == "__main__":
    main()
