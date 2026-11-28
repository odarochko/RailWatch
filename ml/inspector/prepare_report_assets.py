"""Prepare the regional rail layer and Sentinel-2 basemap inputs for the report."""
import argparse
import json
from pathlib import Path
from urllib.request import urlretrieve

from case_paths import ROOT
from fetch_sekeroba_pilot import CENTER, EARTH_SEARCH, RAW, catalog, crop
from shapely.geometry import Point, shape

WORK = ROOT / "data/work/inspector_brief"
DATE = "2023-01-25"
ITEM = "S2B_37SBB_20230125_0_L2A"
BOUNDARIES = "https://naturalearth.s3.amazonaws.com/50m_cultural/ne_50m_admin_0_countries.zip"


def basemaps():
    RAW.mkdir(parents=True, exist_ok=True)
    boundaries = WORK / "countries.zip"
    if not boundaries.exists():
        partial = boundaries.with_suffix(".part")
        urlretrieve(BOUNDARIES, partial)
        partial.replace(boundaries)
    sources = [i for i in catalog(EARTH_SEARCH, "sentinel-2-l2a", DATE, DATE)
               if i["id"] == ITEM and shape(i["geometry"]).covers(Point(*CENTER))]
    item, = sources
    for band in ("red", "green", "blue"):
        href = item["assets"][band]["href"].replace(
            "s3://sentinel-cogs/", "https://sentinel-cogs.s3.us-west-2.amazonaws.com/"
        )
        crop((f"brief_{DATE}_{band}", [href], 10, False))
    (WORK / "background_source.json").write_text(json.dumps({"date": DATE, "id": ITEM}) + "\n")


def region_rail(files):
    import osmium

    class Railways(osmium.SimpleHandler):
        def __init__(self):
            super().__init__()
            self.routes = []

        def way(self, way):
            if way.tags.get("railway") != "rail":
                return
            points = [(node.lon, node.lat) for node in way.nodes if node.location.valid()]
            if len(points) > 1 and any(33.9 <= x <= 40.1 and 34.5 <= y <= 40.1 for x, y in points):
                self.routes.append(points)

    railways = Railways()
    for path in files:
        railways.apply_file(str(path), locations=True, idx="flex_mem")
    (WORK / "region_rail.json").write_text(json.dumps(railways.routes) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--basemaps", action="store_true", help="fetch the report image crops and boundaries")
    parser.add_argument("--rail-pbf", nargs=2, type=Path, metavar=("TURKIYE", "SYRIA"),
                        help="read the mapped railway from the two local OSM extracts")
    args = parser.parse_args()
    if not args.basemaps and not args.rail_pbf:
        parser.error("select --basemaps, --rail-pbf, or both")
    WORK.mkdir(parents=True, exist_ok=True)
    if args.basemaps:
        basemaps()
    if args.rail_pbf:
        region_rail(args.rail_pbf)


if __name__ == "__main__":
    main()
