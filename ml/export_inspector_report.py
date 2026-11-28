"""Export browser-ready assets from the RailWatch inspector report."""
import argparse
import io
import json
import os
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile


def export(source, out):
    os.environ["RAILWATCH_CASE_ROOT"] = str(source)
    os.environ.setdefault("MPLBACKEND", "Agg")
    ml = Path(__file__).resolve().parent
    sys.path[:0] = [str(ml / "inspector"), str(ml / "src")]
    import report_figures as report
    import numpy as np
    import pandas as pd
    import rasterio
    from rasterio.features import shapes
    from rasterio.transform import from_bounds
    from shapely.geometry import LineString, box, mapping, shape
    from shapely import transform
    from shapely.ops import substring
    from PIL import Image
    from pyproj import Transformer
    from rasterio.warp import Resampling, calculate_default_transform, reproject

    field = "https://haberler.itu.edu.tr/docs/default-source/default-document-library/2023_itu_subat_2023_deprem_son_raporu.pdf#page=20"
    to_geo = report.TO_LL.transform

    def feature(geom, **props):
        geom = transform(geom, to_geo, interleaved=False)
        return {"type": "Feature", "geometry": mapping(geom), "properties": props}

    def collection(features):
        return {"type": "FeatureCollection", "features": list(features)}

    def number(value):
        return None if pd.isna(value) else round(float(value), 7)

    def panel(title, table, metric, units, value, lower, upper, support, flag, *, symmetric=False):
        points = []
        for row in table.to_dict("records"):
            high = number(row[upper])
            low = -high if symmetric and high is not None else (None if symmetric else number(row[lower]))
            points.append({
                "chainage_m": int(round(row["km"] * 1000)), "event": number(row[value]),
                "lower": low, "upper": high, "controls": int(row[support]),
                "flagged": None if pd.isna(row[flag]) else bool(row[flag]),
            })
        return dict(title=title, metric=metric, units=units, points=points)

    select = report.select
    panels = [
        *[panel(f"Optical {c} m", select(report.OP, chip_m=c), "optical", "m", "event_m", "lower_m",
                 "upper_m", "usable_controls", "above_upper_fence") for c in (320, 480)],
        *[panel(f"Track {t} {d}", select(report.RG, track=t, direction=d), "offset", "m", "event",
                 None, "iqr_upper_m", "usable_controls", "outside_iqr", symmetric=True)
          for d in ("range", "azimuth") for t in (14, 21)],
        *[panel(f"Track {t} {b}", select(report.BR, track=t, metric=b), "brightness", "dB", "value",
                 "lower", "upper", "controls", "flagged") for b in ("VV", "VH") for t in (14, 21)],
        *[panel(f"Track {t} coherence", select(report.CO, track=t), "coherence", "0–1", "value",
                 "lower", "upper", "controls", "flagged") for t in (14, 21)],
    ]
    route, start = report.TRACK, report.BEGIN
    inspected = substring(route, start, start+4400)
    scoped = substring(route, start-250, start+4650).buffer(120)
    sections = []
    for label, (lo, hi, flags) in zip(report.LETTERS, report.SPANS):
        counts = {key: int(n) for key, n in flags.sum().items()}
        sections.append(feature(substring(route, start+lo, start+hi), id=label,
                                start_m=int(lo), end_m=int(hi), length_m=int(hi-lo),
                                positions=len(flags), exceedances=counts))
    local = [feature(route, role="railway_context"), feature(inspected, role="assessed_railway"),
             feature(scoped, role="satellite_assessment_footprint")]
    stations = [feature(route.interpolate(start+int(chainage)), chainage_m=int(chainage))
                for chainage in report.CHAIN]
    comparison = feature(route.interpolate(report.ANCHOR), chainage_m=2200, segment_id="B",
                         label="Documented Şekeroba crossing", figure="İTÜ Fig. 1.13", source_url=field)
    network = json.loads((report.WORK / "region_rail.json").read_text())
    extent = box(33.92,34.54,40.08,40.03)
    railway = []
    for coords in network:
        geom = LineString(coords).intersection(extent)
        if geom.geom_type in ("LineString", "MultiLineString") and not geom.is_empty:
            railway.append({"type":"Feature","geometry":mapping(geom.simplify(.00013)),"properties":{}})

    x = np.linspace(34,40,721)
    y = np.linspace(40,34.6,649)
    lon,lat = np.meshgrid(x,y)
    query = np.stack((lat,lon),axis=-1)
    mmi = np.fmax(report.shake_grid("us6000jllz",query),report.shake_grid("us6000jlqa",query))
    bins = np.digitize(np.nan_to_num(mmi), [6,7,8]).astype("uint8")
    grid = from_bounds(x[0],y[-1],x[-1],y[0],len(x),len(y))
    shaking = collection({"type":"Feature","geometry":mapping(shape(g).simplify(.004)),
                          "properties":{"mmi_class":int(v)+5}}
                         for g,v in shapes(bins, mask=bins>0, transform=grid))

    sat = json.loads((report.WORK / "background_source.json").read_text())
    rgb = []
    merc = "EPSG:3857"
    for name in ("red","green","blue"):
        with rasterio.open(report.RAW / f"brief_{sat['date']}_{name}.tif") as asset:
            transform_out, width, height = calculate_default_transform(
                asset.crs, merc, asset.width, asset.height, *asset.bounds)
            band=np.full((height,width), np.nan, dtype="float32")
            reproject(rasterio.band(asset,1), band, dst_crs=merc, dst_transform=transform_out,
                      dst_nodata=np.nan, resampling=Resampling.bilinear)
            rgb.append(band)
    stack=np.stack(rgb, axis=-1)
    colors=np.nan_to_num(np.clip((stack-350)/3100,0,1)**.72*255).astype("uint8")
    rgba=np.dstack((colors, np.where(np.isfinite(stack).all(axis=-1),255,0).astype("uint8")))
    sat_png=io.BytesIO()
    Image.fromarray(rgba).save(sat_png,format="WEBP",lossless=False,quality=83)
    x0,y1=transform_out*(0,0)
    x1,y0=transform_out*(width,height)
    conv=Transformer.from_crs(merc,4326,always_xy=True)
    west,south=conv.transform(x0,y0)
    east,north=conv.transform(x1,y1)

    manifest = {
        "schema_version": 1, "id":"sekeroba-2023", "event_date":"2023-02-06",
        "scope":"4.4 km assessed by satellite; regional shaking and rail are context",
        "sample_interval_m":100, "chainage_origin":"southern end of assessed route",
        "display_order":["regional","satellite","recommendations","evidence","field_comparison"],
        "screening_rule":"At least two of Track 21 range, azimuth and VH exceed their historical bands at three or more consecutive positions.",
        "band_interpretation":"Empirical Tukey screening bands; not fixed-level confidence intervals. Comparisons overlap.",
        "optical_pair":"2023-01-25 to 2023-02-09",
        "track_14_pair":"2023-01-28 to 2023-02-09",
        "track_21_pair":"2023-01-29 to 2023-02-10",
        "imagery":{"file":"satellite.webp","leaflet_bounds":[[south,west],[north,east]],
                   "source":sat["id"],"acquired":sat["date"],"credit":"Contains modified Copernicus Sentinel data 2023"},
        "credits":{"rail":"© OpenStreetMap contributors","rail_license":"https://opendatacommons.org/licenses/odbl/1-0/",
                   "rail_copyright":"https://www.openstreetmap.org/copyright",
                   "shaking":["https://earthquake.usgs.gov/earthquakes/eventpage/us6000jllz/shakemap",
                              "https://earthquake.usgs.gov/earthquakes/eventpage/us6000jlqa/shakemap"],
                   "rtc":"https://planetarycomputer.microsoft.com/dataset/sentinel-1-rtc",
                   "field":field},
        "files":{"rail":"regional-rail.geojson","shaking":"shaking.geojson","route":"local-route.geojson",
                 "segments":"segments.geojson","samples":"samples.geojson","evidence":"evidence.json",
                 "field_comparison":"field-comparison.geojson","regional_preview":"regional-preview.png"},
    }
    report.figures()
    out.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(out, "w", ZIP_DEFLATED) as archive:
        def put(name, obj):
            archive.writestr("data/sekeroba/" + name, json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",",":")))
        put("manifest.json", manifest)
        put("regional-rail.geojson", collection(railway))
        put("shaking.geojson", shaking)
        put("local-route.geojson", collection(local))
        put("segments.geojson", collection(sections))
        put("samples.geojson", collection(stations))
        put("evidence.json", {"panels":panels})
        put("field-comparison.geojson", collection([comparison]))
        archive.writestr("data/sekeroba/satellite.webp",sat_png.getvalue())
        archive.write(report.FIGURE_DIR / "regional.png", "data/sekeroba/regional-preview.png")
        for name in ("satellite", "optical", "offsets", "brightness", "phase"):
            archive.write(report.FIGURE_DIR / f"{name}.png", f"figures/{name}.png")


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--source", type=Path, default=Path(__file__).resolve().parent,
                      help="case input root (default: ml/)")
    args.add_argument("--out", type=Path, required=True)
    options = args.parse_args()
    export(options.source.resolve(), options.out.resolve())
