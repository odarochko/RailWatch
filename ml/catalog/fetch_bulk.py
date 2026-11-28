"""Download and flatten the Copernicus EMS damage-grading vectors for RailWatch.

Covers EMSR648 (Türkiye, 6 Feb 2023, 20 AOIs, 37 grading products) and
EMSR491 (Petrinja, Croatia, 29 Dec 2020, 3 AOIs). Each vector package holds
graded features: buildings / built-up areas, transportation (roads, railways,
bridges) and facilities, with a damage grade and the post-event image date.

Run on a machine with internet access:
    pip install geopandas pyogrio requests
    python fetch_bulk.py --out bulk

Outputs
    bulk/zips/...                    original packages (kept for provenance)
    bulk/cems_damage_points.gpkg     every graded feature as a point (centroid), one layer
    bulk/cems_damage_points.csv      same, with lat/lon columns
    bulk/cems_layer_summary.csv      which layers/columns each package contained

The CEMS attribute schema differs between product versions, so the script keeps
all original attributes (column `attrs_json`) and fills normalised columns
(`damage_grade`, `asset_type`, `image_date`) by matching column names. Check
cems_layer_summary.csv after the first run and adjust GRADE_KEYS / TYPE_KEYS if
a package used names not listed here.
"""
import argparse
import io
import json
import re
import zipfile
from pathlib import Path

import geopandas as gpd
import pandas as pd
import requests

PREFIX = "https://cems-mapping-website.s3.eu-west-1.amazonaws.com/static/activations/{act}/{f}"

MANIFEST = {
    "EMSR648": [  # Türkiye 2023, file names as listed on mapping.emergency.copernicus.eu/activations/EMSR648
        "EMSR648_AOI01_GRA_MONIT01_r1_RTP01_v1_vector.zip", "EMSR648_AOI01_GRA_PRODUCT_r1_RTP01_v1_vector.zip",
        "EMSR648_AOI02_GRA_MONIT01_r1_RTP01_v1_vector.zip", "EMSR648_AOI02_GRA_PRODUCT_r1_RTP01_v1_vector.zip",
        "EMSR648_AOI03_GRA_MONIT01_r1_RTP01_v1_vector.zip", "EMSR648_AOI03_GRA_PRODUCT_r1_RTP01_v1_vector.zip",
        "EMSR648_AOI04_GRA_MONIT01_r1_RTP01_v1_vector.zip", "EMSR648_AOI04_GRA_PRODUCT_r1_RTP01_v1_vector.zip",
        "EMSR648_AOI05_GRA_PRODUCT_r1_VECTORS_v1_vector.zip",
        "EMSR648_AOI06_GRA_MONIT01_r1_RTP01_v2_vector.zip", "EMSR648_AOI06_GRA_PRODUCT_r1_RTP01_v1_vector.zip",
        "EMSR648_AOI07_GRA_PRODUCT_r1_RTP01_v1_vector.zip",
        "EMSR648_AOI08_GRA_MONIT01_r1_RTP01_v1_vector.zip", "EMSR648_AOI08_GRA_PRODUCT_r1_RTP01_v1_vector.zip",
        "EMSR648_AOI09_GRA_MONIT01_r1_RTP01_v1_vector.zip", "EMSR648_AOI09_GRA_PRODUCT_r1_RTP01_v2_vector.zip",
        "EMSR648_AOI10_GRA_MONIT02_r1_RTP01_v1_vector.zip", "EMSR648_AOI10_GRA_MONIT01_r1_RTP01_v1_vector.zip",
        "EMSR648_AOI10_GRA_PRODUCT_r1_RTP01_v1_vector.zip",
        "EMSR648_AOI11_GRA_MONIT01_r1_RTP01_v2_vector.zip", "EMSR648_AOI11_GRA_PRODUCT_r1_RTP01_v2_vector.zip",
        "EMSR648_AOI12_GRA_MONIT01_r1_RTP01_v1_vector.zip", "EMSR648_AOI12_GRA_PRODUCT_r1_RTP01_v1_vector.zip",
        "EMSR648_AOI13_GRA_MONIT02_r1_RTP01_v2_vector.zip", "EMSR648_AOI13_GRA_MONIT01_r1_RTP01_v1_vector.zip",
        "EMSR648_AOI13_GRA_PRODUCT_r1_RTP01_v1_vector.zip",
        "EMSR648_AOI14_GRA_MONIT01_r1_RTP01_v1_vector.zip",
        "EMSR648_AOI15_GRA_PRODUCT_r1_RTP01_v2_vector.zip", "EMSR648_AOI15_GRA_MONIT01_r1_RTP01_v1_vector.zip",
        "EMSR648_AOI16_GRA_MONIT01_r1_RTP01_v1_vector.zip", "EMSR648_AOI16_GRA_PRODUCT_r1_RTP01_v1_vector.zip",
        "EMSR648_AOI17_GRA_PRODUCT_r1_RTP01_v2_vector.zip",
        "EMSR648_AOI18_GRA_PRODUCT_r1_RTP01_v1_vector.zip",
        "EMSR648_AOI19_GRA_PRODUCT_r1_RTP01_v1_vector.zip",
        "EMSR648_AOI20_GRA_MONIT01_r1_RTP01_v1_vector.zip", "EMSR648_AOI20_GRA_PRODUCT_r1_RTP01_v1_vector.zip",
    ],
    "EMSR491": [  # Petrinja 2020
        "EMSR491_AOI01_GRA_PRODUCT_r2_RTP01_v2_vector.zip",
        "EMSR491_AOI02_GRA_PRODUCT_r2_RTP01_v1_vector.zip",
        "EMSR491_AOI03_GRA_PRODUCT_r1_VECTORS_v1_vector.zip",
    ],
}

EVENT_TIME = {"EMSR648": "2023-02-06T01:17:34Z", "EMSR491": "2020-12-29T11:19:54Z"}

GRADE_KEYS = ["damage_gra", "damage_grade", "grading", "dmg_grade", "damage"]
TYPE_KEYS = ["obj_type", "obj_desc", "type", "info"]
DATE_KEYS = ["or_src_id", "src_date", "date", "acq_date", "image_date"]

# layer-name / obj_type text -> asset_type used in the RailWatch catalogue
ASSET_RULES = [
    (r"rail", "railway"), (r"bridge|viaduct", "bridge"), (r"road|street|highway|motorway|transport", "road"),
    (r"power|electric|substation|transmission", "power"), (r"pipe|gas|oil", "pipeline"),
    (r"dam\b|reservoir", "dam"), (r"airport|airfield", "airport"), (r"port|harbour|harbor", "port"),
    (r"hospital|school|facilit", "facility"), (r"built|building|block", "building"),
]


def guess_asset(layer, row_text):
    t = f"{layer} {row_text}".lower()
    for pat, a in ASSET_RULES:
        if re.search(pat, t):
            return a
    return "other"


def first_col(cols, keys):
    low = {c.lower(): c for c in cols}
    for k in keys:
        for lc, c in low.items():
            if lc == k or lc.startswith(k):
                return c
    return None


def download(act, fname, zdir):
    zdir.mkdir(parents=True, exist_ok=True)
    dst = zdir / fname
    if dst.exists() and dst.stat().st_size > 0:
        return dst
    r = requests.get(PREFIX.format(act=act, f=fname), timeout=300)
    r.raise_for_status()
    dst.write_bytes(r.content)
    return dst


def read_package(act, zpath):
    rows, summary = [], []
    aoi = re.search(r"_(AOI\d+)_", zpath.name).group(1)
    product = "MONIT" if "_MONIT" in zpath.name else "PRODUCT"
    with zipfile.ZipFile(zpath) as z:
        names = [n for n in z.namelist() if n.lower().endswith((".shp", ".json", ".geojson", ".kml"))]
        shp_first = [n for n in names if n.lower().endswith(".shp")] or names
        tmp = zpath.with_suffix("")
        z.extractall(tmp)
    for n in shp_first:
        layer = Path(n).stem
        try:
            g = gpd.read_file(tmp / n)
        except Exception as e:  # noqa: BLE001 - keep going, report in summary
            summary.append({"package": zpath.name, "layer": layer, "n": 0, "error": str(e)})
            continue
        summary.append({"package": zpath.name, "layer": layer, "n": len(g), "columns": ";".join(g.columns)})
        if g.empty or g.geometry.isna().all():
            continue
        gc, tc, dc = first_col(g.columns, GRADE_KEYS), first_col(g.columns, TYPE_KEYS), first_col(g.columns, DATE_KEYS)
        if gc is None:  # AOI outlines, source footprints, hydrography etc.
            continue
        g = g.to_crs(4326)
        pts = g.geometry.to_crs(3857).centroid.to_crs(4326)
        for i in range(len(g)):
            attrs = {k: (None if pd.isna(v) else str(v)) for k, v in g.iloc[i].drop("geometry").items()}
            rows.append({
                "activation": act, "aoi": aoi, "product": product, "package": zpath.name, "layer": layer,
                "asset_type": guess_asset(layer, attrs.get(tc, "") if tc else ""),
                "damage_grade": attrs.get(gc), "obj_type": attrs.get(tc) if tc else None,
                "image_date": attrs.get(dc) if dc else None, "event_time_utc": EVENT_TIME[act],
                "geom_type": g.geometry.iloc[i].geom_type,
                "lat": round(pts.iloc[i].y, 6), "lon": round(pts.iloc[i].x, 6),
                "attrs_json": json.dumps(attrs, ensure_ascii=False),
            })
    return rows, summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="bulk")
    ap.add_argument("--only", choices=list(MANIFEST), help="download one activation only")
    a = ap.parse_args()
    out = Path(a.out)
    all_rows, all_sum = [], []
    for act, files in MANIFEST.items():
        if a.only and act != a.only:
            continue
        for f in files:
            try:
                z = download(act, f, out / "zips" / act)
            except Exception as e:  # noqa: BLE001
                print(f"!! {f}: {e}")
                all_sum.append({"package": f, "layer": "", "n": 0, "error": str(e)})
                continue
            rows, summ = read_package(act, z)
            print(f"{f}: {len(rows)} graded features")
            all_rows += rows
            all_sum += summ
    pd.DataFrame(all_sum).to_csv(out / "cems_layer_summary.csv", index=False)
    if not all_rows:
        print("No graded features found — check cems_layer_summary.csv and GRADE_KEYS.")
        return
    df = pd.DataFrame(all_rows)
    df.to_csv(out / "cems_damage_points.csv", index=False)
    gdf = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.lon, df.lat), crs=4326)
    gdf.to_file(out / "cems_damage_points.gpkg", layer="cems_damage", driver="GPKG")
    print(df.groupby(["activation", "asset_type", "damage_grade"]).size().to_string())


if __name__ == "__main__":
    main()
