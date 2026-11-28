"""Run smaller-margin Ampcor on aligned Sentinel-1 data around the Şekeroba crossing."""
import csv
from concurrent.futures import ThreadPoolExecutor
import subprocess
from pathlib import Path
import sys

import isce
import isceobj
import numpy as np
from mroipac.ampcor.DenseAmpcor import DenseAmpcor
from osgeo import gdal

from case_paths import ROOT
WORK = ROOT / "data/work/sekeroba_radar_controls"
COL, WIDTH, HEIGHT, PAD = 21504, 1536, 544, 64
HALF_X, HALF_Y, SEARCH = 64, 32, 8


def track14_crop(merged):
    lon, lat = (gdal.Open(str(merged / f"{axis}.rdr.vrt")) for axis in ("lon", "lat"))
    nx, ny = (lon.RasterXSize + 15) // 16, (lon.RasterYSize + 15) // 16
    x, y = (src.ReadAsArray(buf_xsize=nx, buf_ysize=ny) for src in (lon, lat))
    distance = ((x - 36.783344) * .8) ** 2 + (y - 37.270502) ** 2
    row, col = np.unravel_index(np.nanargmin(distance), distance.shape)
    if distance[row, col] > .0001:
        raise ValueError(f"The crossing is outside the radar geometry in {merged}")
    height = 768
    left = int((col + .5) * lon.RasterXSize / nx) - WIDTH // 2
    top = int((row + .5) * lon.RasterYSize / ny) - height // 2
    return max(0, min(left, lon.RasterXSize - WIDTH)), max(0, min(top, lon.RasterYSize - height)), WIDTH, height


def raster(path, crop):
    src = gdal.Open(str(path))
    if src is None:
        raise RuntimeError(f"Cannot read {path}")
    return src.ReadAsArray(*crop)


def write_slc(data, path):
    np.pad(data.astype("complex64"), ((PAD, 0), (0, 0))).tofile(path)
    image = isceobj.createSlcImage()
    image.setFilename(str(path))
    image.setWidth(WIDTH)
    image.setLength(data.shape[0] + PAD)
    image.setAccessMode("read")
    return image


def valid_patch(mask, row, col):
    y, x = HALF_Y + SEARCH, HALF_X + SEARCH
    height, width = mask.shape
    if not (row >= y and col >= x and row + y < height and col + x < width):
        return False
    window = mask[row-y:row+y, col-x:col+x]
    # Complex quantization can produce isolated zeros in otherwise valid radar data.
    return window.mean() >= .99 and window.mean(axis=0).min() >= .95 and window.mean(axis=1).min() >= .95


def track_pair(folder, track):
    target = folder / "edge_offsets"
    output = target / "matches_checked.csv"
    if output.is_file():
        return output
    target.mkdir(exist_ok=True)
    merged = folder / "merged"
    crop = track14_crop(merged) if track == 14 else (COL, 0, WIDTH, HEIGHT)
    first, second = (raster(merged / f"{name}.slc.vrt", crop) for name in ("reference", "secondary"))
    lon, lat = (raster(merged / f"{name}.rdr.vrt", crop) for name in ("lon", "lat"))
    valid = np.isfinite(first) & np.isfinite(second) & (first != 0) & (second != 0)
    ref, sec = (write_slc(a, target / f"{name}.slc") for a, name in ((first, "ref"), (second, "sec")))
    match = DenseAmpcor(name="sekeroba_edge")
    match.configure()
    match.windowSizeWidth = 2 * HALF_X
    match.windowSizeHeight = 2 * HALF_Y
    match.searchWindowSizeWidth = SEARCH
    match.searchWindowSizeHeight = SEARCH
    match.skipSampleAcross = 32
    match.skipSampleDown = 12
    match.margin = 0
    match.setAcrossGrossOffset(0)
    match.setDownGrossOffset(0)
    match.oversamplingFactor = 32
    match.setImageDataType1("mag")
    match.setImageDataType2("mag")
    match.setFirstPRF(1.0)
    match.setSecondPRF(1.0)
    match.numberThreads = 1
    match.offsetImageName = str(target / "offsets.bil")
    match.snrImageName = str(target / "snr.bil")
    match.covImageName = str(target / "covariance.bil")
    match.denseampcor(ref, sec)
    cols = match.locationAcross.astype(int).ravel() - 1
    rows = match.locationDown.astype(int).ravel() - 1 - PAD
    amp = zip(rows, cols, match.locationAcrossOffset.ravel(), match.locationDownOffset.ravel(),
              match.snr.ravel(), match.cov1.ravel(), match.cov2.ravel())
    with output.with_suffix(".part").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("lon", "lat", "range_px", "azimuth_px", "snr", "range_var",
                         "azimuth_var", "valid_patch"))
        for r, c, dx, dy, snr, vx, vy in amp:
            if 0 <= r < crop[3] and 0 <= c < WIDTH and lon[r,c] != 0 and lat[r,c] != 0:
                writer.writerow((lon[r,c], lat[r,c], dx, dy, snr, vx, vy, valid_patch(valid, r, c)))
    output.with_suffix(".part").replace(output)
    return output


def main():
    gdal.UseExceptions()
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--track", type=int, choices=(14, 21), default=21)
    parser.add_argument("pairs", nargs="*")
    args = parser.parse_args()
    folders = sorted(p for p in (WORK / f"{args.track:03d}").iterdir()
                     if p.is_dir() and (p / "PICKLE/mergebursts").is_file())
    if args.track == 14:
        folders.append(ROOT / "data/work/sekeroba_isce/event")
    if args.pairs:
        for folder in folders:
            if folder.name in args.pairs:
                print(track_pair(folder, args.track), flush=True)
        return

    def launch(folder):
        stage = folder / "edge_offsets"
        stage.mkdir(exist_ok=True)
        if (stage / "matches_checked.csv").is_file():
            return
        with (stage / "run.log").open("w") as log:
            subprocess.run([sys.executable, str(Path(__file__).resolve()), "--track", str(args.track), folder.name],
                           cwd=stage, stdout=log, stderr=subprocess.STDOUT, check=True)
        print(f"Finished Track {args.track} edge match {folder.name}", flush=True)

    # DenseAmpcor sets the multiprocessing method on each invocation.
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(launch, folders))

if __name__ == "__main__":
    main()
