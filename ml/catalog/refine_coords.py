"""Refine RailWatch damage coordinates and build labelled rail segments.

Run this on a machine with internet access (the Overpass API and the USGS
data release are not reachable from every sandbox).

Inputs
  --catalog   railwatch_damage_catalog.geojson (from build_catalog.py)
  --rupture   USGS surface rupture lines, GeoJSON. Download "surface_rupture_lines"
              from https://doi.org/10.5066/P985I7U2 (Reitman et al. 2023, v1.1).
  --rails     optional local railway GeoJSON. If omitted, OSM railway=rail is
              fetched from Overpass for the bbox.

Outputs (in --out)
  rail_rupture_crossings.geojson   every point where a 2023 rupture crosses a rail line
  catalog_refined.geojson          catalog with snapped coordinates + distances
  rail_segments.geojson            rail cut into --seg-m segments with labels/features

Example
  python refine_coords.py --catalog out/railwatch_damage_catalog.geojson \
      --rupture surface_rupture_lines.geojson --out refined --seg-m 200
"""
import argparse
import json
import urllib.parse
import urllib.request
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import LineString, MultiLineString, Point
from shapely.ops import substring

BBOX = (36.0, 35.8, 38.6, 38.5)  # minlat, minlon, maxlat, maxlon (Overpass order)
METRIC_CRS = 32637  # UTM 37N covers the 2023 zone
SNAP_MAX_M = 5000   # snap a crossing_estimate only if a real crossing is this close
LABEL_BUFFER_M = 500


def fetch_osm_rails(bbox=BBOX):
    q = f"""[out:json][timeout:180];
way["railway"~"^(rail|disused|construction)$"]({bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]});
out geom tags;"""
    data = urllib.parse.urlencode({"data": q}).encode()
    with urllib.request.urlopen("https://overpass-api.de/api/interpreter", data, timeout=240) as r:
        js = json.load(r)
    rows = []
    for el in js["elements"]:
        if el.get("type") != "way" or "geometry" not in el:
            continue
        coords = [(p["lon"], p["lat"]) for p in el["geometry"]]
        if len(coords) < 2:
            continue
        t = el.get("tags", {})
        rows.append({"osm_id": el["id"], "railway": t.get("railway"), "name": t.get("name"),
                     "ref": t.get("ref"), "usage": t.get("usage"), "geometry": LineString(coords)})
    return gpd.GeoDataFrame(rows, crs=4326)


def explode_points(geom):
    if geom.is_empty:
        return []
    if geom.geom_type == "Point":
        return [geom]
    if geom.geom_type == "MultiPoint":
        return list(geom.geoms)
    if hasattr(geom, "geoms"):  # GeometryCollection or lines overlapping
        out = []
        for g in geom.geoms:
            out += explode_points(g) if g.geom_type != "LineString" else [g.interpolate(0.5, normalized=True)]
        return out
    if geom.geom_type == "LineString":
        return [geom.interpolate(0.5, normalized=True)]
    return []


def crossings(rails, rupture):
    r_m, f_m = rails.to_crs(METRIC_CRS), rupture.to_crs(METRIC_CRS)
    sidx = r_m.sindex
    rows = []
    for fi, f in f_m.iterrows():
        for ri in sidx.query(f.geometry, predicate="intersects"):
            for p in explode_points(f.geometry.intersection(r_m.geometry.iloc[ri])):
                rows.append({"rail_idx": int(ri), "rupture_idx": int(fi), "geometry": p})
    if not rows:
        return gpd.GeoDataFrame(columns=["rail_idx", "rupture_idx", "geometry"], geometry="geometry", crs=METRIC_CRS)
    g = gpd.GeoDataFrame(rows, crs=METRIC_CRS)
    # merge duplicates closer than 30 m (rupture strands, double track)
    g["key"] = (g.geometry.x // 30).astype(int).astype(str) + "_" + (g.geometry.y // 30).astype(int).astype(str)
    return g.drop_duplicates("key").drop(columns="key").reset_index(drop=True)


def refine_catalog(cat, rails, rupture, xing):
    cat_m = cat.to_crs(METRIC_CRS)
    r_m, f_m = rails.to_crs(METRIC_CRS), rupture.to_crs(METRIC_CRS)
    r_union, f_union = r_m.union_all(), f_m.union_all()
    out = cat_m.copy()
    out["dist_to_rail_m"] = np.nan
    out["dist_to_rupture_m"] = np.nan
    out["snapped"] = False
    for i, row in out.iterrows():
        g = row.geometry
        if g is None or g.is_empty or g.geom_type != "Point":
            continue
        if row["coord_quality"] in ("crossing_estimate", "settlement") and len(xing):
            d = xing.distance(g)
            j = d.idxmin()
            if d[j] <= SNAP_MAX_M:
                out.at[i, "geometry"] = xing.geometry[j]
                out.at[i, "coord_quality"] = "crossing_usgs_osm"
                out.at[i, "coord_uncertainty_m"] = 30
                out.at[i, "coord_note"] = f"{row['coord_note']} | snapped {d[j]:.0f} m to USGS×OSM crossing"
                out.at[i, "snapped"] = True
                g = xing.geometry[j]
        out.at[i, "dist_to_rail_m"] = g.distance(r_union)
        out.at[i, "dist_to_rupture_m"] = g.distance(f_union)
    return out.to_crs(4326)


def segment_rails(rails, rupture, cat_refined, seg_m=200):
    r_m = rails.to_crs(METRIC_CRS)
    f_union = rupture.to_crs(METRIC_CRS).union_all()
    cat_m = cat_refined.to_crs(METRIC_CRS)
    cat_pts = cat_m[cat_m.geometry.notna() & (cat_m.geometry.geom_type == "Point")]
    rows = []
    for ri, r in r_m.iterrows():
        lines = r.geometry.geoms if isinstance(r.geometry, MultiLineString) else [r.geometry]
        for line in lines:
            n = max(1, int(np.ceil(line.length / seg_m)))
            for k in range(n):
                seg = substring(line, k * seg_m, min((k + 1) * seg_m, line.length))
                rows.append({"osm_id": r.get("osm_id"), "seg_idx": k, "geometry": seg})
    seg = gpd.GeoDataFrame(rows, crs=METRIC_CRS)
    seg["dist_to_rupture_m"] = seg.distance(f_union)
    seg["crosses_rupture"] = seg.intersects(f_union)
    seg["label"] = "unlabelled"
    seg["catalog_ids"] = ""
    for _, c in cat_pts.iterrows():
        unc = c.get("coord_uncertainty_m")
        buf = max(LABEL_BUFFER_M, float(unc) if pd.notna(unc) else 0)
        hit = seg.distance(c.geometry) <= buf
        seg.loc[hit, "catalog_ids"] = seg.loc[hit, "catalog_ids"].str.cat([c["id"]] * hit.sum(), sep=" ").str.strip()
        lab = c["label"]
        # a damage point known only to ~km precision must not paint a whole km of track as damaged
        if lab == "damage" and pd.notna(unc) and float(unc) > 1000 and not c.get("snapped", False):
            lab = "damage_approx"
        # damage overrides everything; no_damage only fills unlabelled
        if lab == "damage":
            seg.loc[hit, "label"] = "damage"
        elif lab == "no_damage":
            seg.loc[hit & (seg["label"] == "unlabelled"), "label"] = "no_damage"
        elif lab in ("candidate", "ground_failure_near_rail", "damage_approx", "damage_unverified"):
            seg.loc[hit & (seg["label"] == "unlabelled"), "label"] = lab
    # rupture crossings are positives even if not in the catalogue
    seg.loc[seg["crosses_rupture"] & (seg["label"] == "unlabelled"), "label"] = "crosses_rupture"
    return seg.to_crs(4326)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog", required=True)
    ap.add_argument("--rupture", required=True)
    ap.add_argument("--rails")
    ap.add_argument("--out", default="refined")
    ap.add_argument("--seg-m", type=int, default=200)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    cat = gpd.read_file(a.catalog)
    rupture = gpd.read_file(a.rupture).to_crs(4326)
    rails = gpd.read_file(a.rails).to_crs(4326) if a.rails else fetch_osm_rails()
    minlat, minlon, maxlat, maxlon = BBOX
    rails = rails.cx[minlon:maxlon, minlat:maxlat]
    rupture = rupture.cx[minlon:maxlon, minlat:maxlat]
    print(f"rails: {len(rails)} lines, rupture: {len(rupture)} lines")

    xing = crossings(rails, rupture)
    xing.to_crs(4326).to_file(out / "rail_rupture_crossings.geojson", driver="GeoJSON")
    print(f"crossings: {len(xing)}")

    ref = refine_catalog(cat, rails, rupture, xing)
    ref.to_file(out / "catalog_refined.geojson", driver="GeoJSON")
    print(ref[["id", "coord_quality", "snapped", "dist_to_rail_m", "dist_to_rupture_m"]].to_string())

    seg = segment_rails(rails, rupture, ref, a.seg_m)
    seg.to_file(out / "rail_segments.geojson", driver="GeoJSON")
    print(seg["label"].value_counts().to_string())


if __name__ == "__main__":
    main()
