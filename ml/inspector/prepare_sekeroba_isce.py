"""Prepare the local ISCE2 event-pair inputs for the Şekeroba railway pilot."""
from pathlib import Path
from math import floor, ceil
from urllib.request import urlretrieve
import xml.etree.ElementTree as ET
import sys

import isce
import isceobj
import numpy as np
from osgeo import gdal

from case_paths import ROOT
RAW = ROOT / "data/raw/sekeroba_pilot"
WORK = ROOT / "data/work/sekeroba_isce"
ROI = (37.20, 37.43, 36.72, 36.85)
DEM_BOUNDS = (36.47, 37.04, 37.73, 37.68)
OFFSET_STEPS = (32, 12)


def source(folder, name, url):
    path = folder / name
    if not path.exists():
        tmp = path.with_suffix(".part")
        urlretrieve(url, tmp)
        tmp.replace(path)
    return str(path)


def prepare_dem(bounds=DEM_BOUNDS, name="sekeroba.wgs84"):
    gdal.UseExceptions()
    folder = WORK / "dem"
    folder.mkdir(parents=True, exist_ok=True)
    tile_base = "https://copernicus-dem-30m.s3.amazonaws.com"
    west, south, east, north = bounds
    tiles = [f"Copernicus_DSM_COG_10_N{lat:02}_00_E{lon:03}_00_DEM"
             for lat in range(floor(south), ceil(north)) for lon in range(floor(west), ceil(east))]
    mosaic = gdal.BuildVRT("", [source(folder, f"{tile}.tif", f"{tile_base}/{tile}/{tile}.tif")
                               for tile in tiles])
    elevation = gdal.Warp("", mosaic, format="MEM", outputBounds=bounds,
                          xRes=1/3600, yRes=1/3600, dstSRS="EPSG:4326",
                          outputType=gdal.GDT_Float32, dstNodata=-32768)
    geoid = source(folder, "us_nga_egm08_25.tif", "https://cdn.proj.org/us_nga_egm08_25.tif")
    _, dx, _, _, _, dy = elevation.GetGeoTransform()
    height = elevation.ReadAsArray()
    separation = gdal.Warp("", geoid, format="MEM", outputBounds=bounds,
                           width=elevation.RasterXSize, height=elevation.RasterYSize, dstSRS="EPSG:4326",
                           resampleAlg="bilinear", dstNodata=-32768).ReadAsArray()
    if np.any(height == -32768) or np.any(separation == -32768):
        raise ValueError("DEM or geoid has gaps inside the local study bounds")
    path = folder / name
    (height + separation).astype("<f4").tofile(path)
    x, _, _, y, _, _ = elevation.GetGeoTransform()
    dem = isceobj.createDemImage()
    dem.setFilename(str(path))
    dem.setAccessMode("read")
    dem.setWidth(elevation.RasterXSize)
    dem.setLength(elevation.RasterYSize)
    dem.coord1.coordStart, dem.coord1.coordDelta = x + dx / 2, dx
    dem.coord2.coordStart, dem.coord2.coordDelta = y + dy / 2, dy
    dem.dataType = "FLOAT"
    dem.reference = "WGS84"
    dem.renderHdr()
    dem.renderVRT()
    return path


def prepare_config(published_settings=False, *, run=None, scenes=None, swath=3, roi=ROI, dem=None):
    run = run or WORK / "event"
    run.mkdir(parents=True, exist_ok=True)
    root = ET.Element("topsApp")
    app = ET.SubElement(root, "component", name="topsinsar")
    vals = {
        "Sensor name": "SENTINEL1", "swaths": [swath], "region of interest": list(roi),
        "demFilename": dem or prepare_dem(), "do ESD": True, "do dense offsets": True,
        "do interferogram": False, "range looks": 1, "azimuth looks": 1, "do unwrap": False,
        "Ampcor window width": 128, "Ampcor window height": 64,
        "Ampcor search window width": 8, "Ampcor search window height": 8,
        "Ampcor skip width": OFFSET_STEPS[0], "Ampcor skip height": OFFSET_STEPS[1],
        "Ampcor oversampling factor": 32,
        "geocode bounding box": [37.232, 37.310, 36.735, 36.835],
    }
    if published_settings:
        vals.update({
            "Ampcor search window width": 20, "Ampcor search window height": 20,
            "Ampcor skip width": 64, "Ampcor skip height": 32, "filter window size": 5,
        })
    for name, value in vals.items():
        ET.SubElement(app, "property", name=name).text = str(value)
    if scenes is None:
        scenes = [next((RAW / "slc").glob(f"S1A*{d}T*.zip")) for d in ("20230128", "20230209")]
    for role, scene in zip(("reference", "secondary"), scenes, strict=True):

        sensor = ET.SubElement(app, "component", name=role)
        for name, value in {"safe": [str(scene)], "orbit directory": RAW / "orbits",
                            "swath number": swath, "polarization": "vv",
                            "output directory": role}.items():
            ET.SubElement(sensor, "property", name=name).text = str(value)
    ET.indent(root)
    config = run / ("topsApp_published_settings.xml" if published_settings else "topsApp.xml")
    ET.ElementTree(root).write(config, encoding="utf-8")
    print(config)
    return config


if __name__ == "__main__":
    prepare_config(published_settings="--published-settings" in sys.argv)
