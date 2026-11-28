"""Measure satellite product coverage on fixed railway comparisons."""
import argparse
import json
from pathlib import Path
import warnings

import geopandas as gpd
import numpy as np
import pandas as pd
from pyproj import CRS, Transformer
import rasterio
from rasterio.errors import NotGeoreferencedWarning
from rasterio.windows import Window, from_bounds
from scipy.spatial import cKDTree
from shapely import line_interpolate_point, line_merge, unary_union
from shapely.geometry import LineString

from .raster_stack import grid_issues

ENDPOINTS = ("start", "end")
COORDS = [f"{side}_{coord}" for side in (*ENDPOINTS, "center") for coord in ("lon", "lat")]


def projected_crs(value):
    crs = CRS.from_user_input(value)
    if not crs.is_projected or not all(axis.unit_conversion_factor == 1 for axis in crs.axis_info[:2]):
        raise ValueError(f"Use a projected CRS with metre units, got {value}")
    return crs


def archive_positions(root, spec):
    route = pd.read_csv(root / spec["corridor"]).drop_duplicates("chainage_m")
    route = route.assign(scope="corridor")
    if "sites" in spec:
        site = pd.read_csv(root / spec["sites"])
        site = site.loc[site.labeled_zone].drop_duplicates(["site", "offset_m"]).assign(scope="field_sites")
        route = pd.concat([route, site], ignore_index=True)
    keys = [key for key in ("scope", "chainage_m", "site", "offset_m", *COORDS) if key in route]
    return route[keys].reset_index(drop=True)


def line_parts(geometry):
    if geometry.is_empty:
        return
    if geometry.geom_type == "LineString":
        yield geometry
    elif hasattr(geometry, "geoms"):
        for part in geometry.geoms:
            yield from line_parts(part)


def footprint_positions(root, spec):
    """Sample along connected railway through a given assessment polygon."""
    crs = projected_crs(spec["crs"])
    rail_path = root / spec["railway"]
    if spec.get("railway_format") == "lines_json":
        rail = gpd.GeoSeries([LineString(part) for part in json.loads(rail_path.read_text())], crs=4326)
    else:
        rail = gpd.read_file(rail_path).geometry
    area = gpd.read_file(root / spec["footprint"]).to_crs(crs).geometry.union_all()
    # Node and deduplicate the mapped graph before clipping. Line merges end at junctions.
    candidates = rail.to_crs(crs)
    candidates = candidates[candidates.intersects(area)]
    clipped = line_merge(unary_union(candidates.array)).intersection(area)
    segments = sorted(line_parts(line_merge(clipped)), key=lambda line: line.bounds)
    to_geo = Transformer.from_crs(crs, 4326, always_xy=True)
    spacing = float(spec.get("spacing_m", 100))
    half = float(spec.get("baseline_m", 500)) / 2
    if spacing <= 0 or half <= 0:
        raise ValueError("The sampling interval and baseline must be positive")
    rows = []
    for part, line in enumerate(segments):
        distances = np.arange(half, line.length - half + 1e-6, spacing)
        if not len(distances):
            continue
        row = {"scope": "corridor", "rail_part": part, "chainage_m": distances}
        for side, offset in (("start", -half), ("center", 0), ("end", half)):
            points = line_interpolate_point(line, distances + offset)
            row[f"{side}_lon"], row[f"{side}_lat"] = to_geo.transform(
                [point.x for point in points], [point.y for point in points])
        rows.append(pd.DataFrame(row))
    if not rows:
        raise ValueError("No railway parts can accommodate the comparison baseline in this footprint")
    return pd.concat(rows, ignore_index=True)


def read_positions(root, spec):
    if spec["kind"] == "archive":
        return archive_positions(root, spec)
    if spec["kind"] == "footprint":
        return footprint_positions(root, spec)
    raise ValueError(f"Unsupported railway input {spec['kind']!r}")


def sample_raster(src, xy, fallback=None):
    crs = src.crs or fallback
    if not crs:
        raise ValueError(f"No verified geographic coordinates for {src.name}")
    transformer = Transformer.from_crs(4326, crs, always_xy=True)
    x, y = transformer.transform(*xy.T)
    col, row = (~src.transform) * (x, y)
    inside = (col >= 0) & (col < src.width) & (row >= 0) & (row < src.height)
    values = np.full(len(xy), np.nan)
    if np.any(inside):
        # Group queries by native raster block, including compressed sources.
        r, c = np.floor(row[inside]).astype(int), np.floor(col[inside]).astype(int)
        bh, bw = src.block_shapes[0]
        block_id = (r // bh) * ((src.width + bw - 1) // bw) + c // bw
        order = np.argsort(block_id)
        slices = np.split(order, np.flatnonzero(np.diff(block_id[order])) + 1)
        result = np.full(len(r), np.nan)
        for group in slices:
            rr, cc = (r[group] // bh) * bh, (c[group] // bw) * bw
            top, left = int(rr[0]), int(cc[0])
            window = Window(left, top, min(bw, src.width-left), min(bh, src.height-top))
            block = src.read(1, window=window, masked=True)
            result[group] = block[r[group]-top, c[group]-left].astype(float).filled(np.nan)
        values[inside] = result
    return values


def valid_values(values, settings):
    valid = np.isfinite(values)
    if settings.get("exclude_zero"):
        valid &= values != 0
    if "min" in settings:
        valid &= values >= settings["min"]
    if "max" in settings:
        valid &= values <= settings["max"]
    return valid


def validate_grid(primary, companion):
    problems = grid_issues(primary, companion)
    if primary.crs is None and companion.crs is None:
        problems = [p for p in problems if p != "missing CRS"]
    if problems:
        raise ValueError(f"Different grids for {primary.name} and {companion.name}: {problems}")


def raster_product(root, item, xy):
    fallback = item.get("crs")
    with rasterio.open(root / item["path"]) as src:
        for key, value in item.get("required_tags", {}).items():
            if src.tags().get(key) != value:
                raise ValueError(f"Unexpected {key} on {src.name}")
        values = sample_raster(src, xy, fallback)
        available = valid_values(values, item)
        if "component" in item:
            with rasterio.open(root / item["component"]) as extra:
                validate_grid(src, extra)
                component = sample_raster(extra, xy, fallback)
            available &= np.isfinite(component)
            if item.get("exclude_joint_zero"):
                available &= (values != 0) | (component != 0)
        if quality := item.get("quality"):
            with rasterio.open(root / quality["path"]) as aux:
                validate_grid(src, aux)
                if "dtype" in quality and aux.dtypes[0] != quality["dtype"]:
                    raise ValueError(f"Unexpected quality encoding in {aux.name}")
                q = sample_raster(aux, xy, fallback) * quality.get("scale", 1)
            available &= valid_values(q, quality)
    return available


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


def isce_product(root, item, xy):
    origin = item.get("origin", 0)
    values = sample_isce_vrt(root / item["path"], xy, origin)
    quality = item["quality"]
    error = sample_isce_vrt(root / quality["path"], xy, origin)
    return np.isfinite(values) & valid_values(error, quality)


def nearest_distance(points, xy, crs):
    if not len(points):
        return np.full(len(xy), np.inf)
    project = Transformer.from_crs(4326, projected_crs(crs), always_xy=True)
    distance, _ = cKDTree(np.column_stack(project.transform(*points.T))).query(
        np.column_stack(project.transform(*xy.T)))
    return distance


def search_bounds(xy, radius_m, margin):
    max_lat = min(89.99, np.max(np.abs(xy[:, 1])) + radius_m / 110_000)
    padding = np.maximum(margin, [radius_m / (110_000 * np.cos(np.deg2rad(max_lat))), radius_m / 110_000])
    return xy.min(axis=0) - padding, xy.max(axis=0) + padding


def point_distances(root, item, xy, radius_m):
    values = np.loadtxt(root / item["path"], usecols=item.get("columns", [0, 1, 6]), ndmin=2)
    values = values[np.isfinite(values).all(axis=1)]
    low, high = search_bounds(xy, radius_m, .01)
    points = values[:, :2]
    local = ((points >= low) & (points <= high)).all(axis=1)
    return nearest_distance(points[local], xy, item["distance_crs"])


def nearest_raster_distances(root, item, xy, radius_m):
    quality = item["quality"]
    with (rasterio.open(root / item["path"]) as src,
          rasterio.open(root / quality["path"]) as aux):
        validate_grid(src, aux)
        if src.crs != CRS.from_epsg(4326):
            raise ValueError("Nearest raster search currently requires a WGS84 source grid")
        low, high = search_bounds(xy, radius_m, .005)
        window = from_bounds(*low, *high, transform=src.transform).round_offsets().round_lengths()
        extent = Window(0, 0, src.width, src.height)
        if not rasterio.windows.intersect(window, extent):
            return np.full(len(xy), np.inf)
        window = window.intersection(extent)
        values = src.read(1, window=window, masked=True).astype(float).filled(np.nan)
        qs = aux.read(1, window=window, masked=True).astype(float).filled(np.nan) * quality.get("scale", 1)
        valid = valid_values(values, item) & valid_values(qs, quality)
        row, col = np.nonzero(valid)
        x, y = rasterio.transform.xy(src.window_transform(window), row, col)
    return nearest_distance(np.column_stack([x, y]), xy, item["distance_crs"])


def audit(root, spec, route):
    xy = np.concatenate([route[[f"{side}_lon", f"{side}_lat"]].to_numpy(dtype=float)
                         for side in ENDPOINTS])
    if not np.isfinite(xy).all():
        raise ValueError("Railway endpoint coordinates must be finite")
    masks, dist_cache = {}, {}
    max_radius = max((p["radius_m"] for p in spec["products"] if "radius_m" in p), default=0)
    readers = {"raster": raster_product, "isce": isce_product}
    for item in spec["products"]:
        name, kind = item["id"], item["kind"]
        if name in masks:
            raise ValueError(f"Duplicate product {name!r}")
        if kind == "union":
            masks[name] = np.logical_or.reduce([masks[member] for member in item["members"]])
            continue
        if kind in ("points", "nearest_raster"):
            options = {k: v for k, v in item.items() if k not in ("id", "group", "radius_m")}
            key = json.dumps(options, sort_keys=True)
            if key not in dist_cache:
                reader = point_distances if kind == "points" else nearest_raster_distances
                dist_cache[key] = reader(root, item, xy, max_radius)
            available = dist_cache[key] <= item["radius_m"]
        else:
            available = readers[kind](root, item, xy)
        count = len(route)
        masks[name] = available[:count] & available[count:]
    positions = pd.concat([route, pd.DataFrame(masks)], axis=1)
    corridor = route.scope.eq("corridor").to_numpy()
    field = route.scope.eq("field_sites")
    if not corridor.any():
        raise ValueError("At least one corridor comparison is required")
    baseline = masks[spec["baseline"]] if "baseline" in spec else None
    summaries, sites = [], []
    for item in spec["products"]:
        name = item["id"]
        available = masks[name]
        n = int(corridor.sum())
        covered = int(available[corridor].sum())
        row = dict(product=name, group=item.get("group", ""), positions=n, covered=covered,
                   coverage_percent=100 * covered / n)
        if baseline is not None:
            row["additional_vs_baseline"] = int((available[corridor] & ~baseline[corridor]).sum())
        summaries.append(row)
        if field.any():
            selected = route.loc[field, ["site"]].assign(covered=available[field])
            for name_site, group in selected.groupby("site"):
                sites.append(dict(product=name, site=name_site, positions=len(group), covered=int(group.covered.sum())))
    return positions, pd.DataFrame(summaries), pd.DataFrame(sites)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--root", type=Path, required=True, help="directory containing case inputs")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    spec = json.loads(args.config.read_text(encoding="utf-8"))
    route = read_positions(args.root, spec["railway"])
    positions, summary, field = audit(args.root, spec, route)
    args.out.mkdir(parents=True, exist_ok=True)
    positions.to_csv(args.out / "positions.csv", index=False)
    summary.to_csv(args.out / "coverage_summary.csv", index=False)
    if not field.empty:
        field.to_csv(args.out / "field_site_coverage.csv", index=False)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
