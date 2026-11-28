"""Inspect aligned raster layers and read matching windows without resampling."""

import argparse
from contextlib import ExitStack
from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np
import rasterio
from rasterio.errors import RasterioError
from rasterio.windows import Window


def grid_issues(reference, candidate):
    """Compare grids in pixel units, including accumulated edge displacement."""
    issues = []
    if reference.crs is None or candidate.crs is None:
        issues.append("missing CRS")
    elif reference.crs != candidate.crs:
        issues.append("different CRS")
    if (reference.width, reference.height) != (candidate.width, candidate.height):
        issues.append("different raster dimensions")
    try:
        conversion = ~reference.transform @ candidate.transform
        for x, y in ((0, 0), (candidate.width, 0), (0, candidate.height),
                     (candidate.width, candidate.height)):
            actual = conversion @ (x, y)
            if not np.isfinite(actual).all() or not np.allclose(actual, (x, y), rtol=0, atol=1e-6):
                issues.append("different pixel grid (resolution, origin, or rotation)")
                break
    except ZeroDivisionError:
        issues.append("noninvertible pixel transform")
    return issues


def metadata(dataset):
    """Read header metadata only; this does not verify all raster pixels."""
    return {
        "path": dataset.name,
        "driver": dataset.driver,
        "crs": dataset.crs.to_string() if dataset.crs else None,
        "width": dataset.width,
        "height": dataset.height,
        "transform": list(dataset.transform)[:6],
        "bounds": list(dataset.bounds),
        "pixel_size_crs_units": list(dataset.res),
        "bands": [
            {"index": index, "description": description, "dtype": dtype,
             "nodata": nodata if nodata is None or np.isfinite(nodata) else str(nodata),
             "mask_flags": [flag.name for flag in flags]}
            for index, description, dtype, nodata, flags in zip(
                dataset.indexes, dataset.descriptions, dataset.dtypes,
                dataset.nodatavals, dataset.mask_flag_enums)
        ],
    }


def inspect_rasters(paths):
    if not paths:
        raise ValueError("at least one raster is required")
    with ExitStack() as stack:
        readers = [stack.enter_context(rasterio.open(path)) for path in paths]
        reports = []
        for reader in readers:
            record = metadata(reader)
            record["grid_issues"] = grid_issues(readers[0], reader)
            reports.append(record)
    return {"aligned": all(not record["grid_issues"] for record in reports),
            "reference": str(paths[0]), "rasters": reports,
            "scope": "header metadata and common-grid compatibility; not full pixel validation"}


@dataclass(frozen=True)
class RasterPatch:
    layers: dict
    valid: np.ndarray
    transform: object
    crs: object


class RasterStack:
    """Open co-registered layers once, then read windows on demand.

    Layers retain their original dtype and channel count. Masks are per-band;
    ``valid`` is their intersection across all supplied layers and bands.
    """

    def __init__(self, paths):
        if not paths:
            raise ValueError("at least one named raster layer is required")
        self.paths = dict(paths)
        self.readers = {}
        self._stack = None

    def __enter__(self):
        if self._stack is not None:
            raise ValueError("raster stack is already open")
        stack = ExitStack()
        try:
            readers = {name: stack.enter_context(rasterio.open(path)) for name, path in self.paths.items()}
            reference = next(iter(readers.values()))
            for name, reader in readers.items():
                issues = grid_issues(reference, reader)
                if issues:
                    raise ValueError(f"{name}: {'; '.join(issues)}; align rasters explicitly before reading")
        except BaseException:
            stack.close()
            raise
        self._stack = stack
        self.readers = readers
        return self

    def __exit__(self, *args):
        self._stack.close()
        self._stack = None
        self.readers = {}

    def read(self, *, row, col, height, width):
        if not self.readers:
            raise ValueError("open RasterStack in a with block before reading")
        values = (row, col, height, width)
        if any(type(value) is not int for value in values):
            raise ValueError("window offsets and dimensions must be integers")
        reference = next(iter(self.readers.values()))
        if row < 0 or col < 0 or height <= 0 or width <= 0:
            raise ValueError("window offsets must be nonnegative and dimensions positive")
        if row + height > reference.height or col + width > reference.width:
            raise ValueError("window extends beyond the common raster grid")
        window = Window(col, row, width, height)
        layers = {}
        valid = np.ones((height, width), dtype=bool)
        for name, reader in self.readers.items():
            data = reader.read(window=window, masked=True)
            # Treat nonfinite scientific samples as invalid even if the file has
            # no explicit nodata metadata. Valid numeric zero is never masked here.
            mask = np.ma.getmaskarray(data) | ~np.isfinite(data.data)
            layers[name] = np.ma.array(data.data, mask=mask, copy=False)
            valid &= ~np.any(mask, axis=0)
        return RasterPatch(layers, valid, reference.window_transform(window), reference.crs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rasters", type=Path, nargs="+", help="aligned GeoTIFFs or GDAL-supported local rasters/VRTs")
    parser.add_argument("--window", type=int, nargs=4, metavar=("ROW", "COL", "HEIGHT", "WIDTH"),
                        help="optionally read a window and report mask coverage")
    args = parser.parse_args()
    try:
        report = inspect_rasters(args.rasters)
        if args.window and report["aligned"]:
            paths = {str(index): path for index, path in enumerate(args.rasters)}
            with RasterStack(paths) as stack:
                row, col, height, width = args.window
                patch = stack.read(row=row, col=col, height=height, width=width)
            report["window"] = {
                "row": row, "col": col, "height": height, "width": width,
                "valid_pixels_all_layers": int(patch.valid.sum()),
                "valid_fraction_all_layers": float(patch.valid.mean()),
                "transform": list(patch.transform)[:6],
                "valid_pixels_per_band": {
                    str(path): (~np.ma.getmaskarray(patch.layers[str(index)])).sum(axis=(1, 2)).tolist()
                    for index, path in enumerate(args.rasters)
                },
            }
        print(json.dumps(report, indent=2, allow_nan=False))
        if not report["aligned"]:
            parser.exit(2)
    except (OSError, ValueError, RasterioError) as error:
        parser.exit(1, f"Could not inspect raster stack: {error}\n")


if __name__ == "__main__":
    main()
