"""Cache hourly ERA5 pressure profiles for the matched Şekeroba radar pairs."""
import csv
import datetime as dt
import json
from pathlib import Path

import icechunk
import numpy as np
import xarray as xr

from case_paths import OUT, ROOT, source_manifest
RAW = ROOT / "data/raw/sekeroba_pilot"
CACHE = ROOT / "data/work/sekeroba_radar_controls/corrections"


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    scene_hours = {}
    for filename in ("asf_radar_control_scenes.geojson", "asf_radar_extended_scenes.geojson"):
        for feature in json.loads(source_manifest(RAW, filename).read_text())["features"]:
            p = feature["properties"]
            start, stop = (dt.datetime.fromisoformat(p[key]) for key in ("startTime", "stopTime"))
            hour = start + (stop - start) / 2 + dt.timedelta(minutes=30)
            scene_hours[str(p["pilot_track"]), str(start.date())] = hour.replace(
                minute=0, second=0, microsecond=0, tzinfo=None)
    measurements = OUT / "radar_14_21_matched_measurements.csv"
    with measurements.open() as f:
        hours = sorted({scene_hours[row["track"], date]
                        for row in csv.DictReader(f) if row["pair"] in ("event", "control")
                        for date in row["dates"].split("_")})
    storage = icechunk.s3_storage(bucket="earthmover-icechunk-era5", prefix="icechunkV2",
                                  region="us-east-1", anonymous=True)
    session = icechunk.Repository.open(storage).readonly_session("main")
    ds = xr.open_zarr(session.store, group="pressure/temporal", consolidated=False, chunks=None)
    latitude = ds.latitude.where((ds.latitude >= 37) & (ds.latitude <= 37.5), drop=True)
    longitude = ds.longitude.where((ds.longitude >= 36.5) & (ds.longitude <= 37), drop=True)
    pending = [hour for hour in hours if not (CACHE / f"era5_{hour:%Y%m%dT%H}.npz").exists()]
    if not pending:
        return
    subset = ds[["q", "t", "z"]].sel(valid_time=pending, latitude=latitude, longitude=longitude).load()
    vertical = next(name for name in subset.z.dims if name not in ("valid_time", "latitude", "longitude"))
    for hour in pending:
        slab = subset.sel(valid_time=hour)
        profile = {k: slab[k].transpose(vertical, "latitude", "longitude").values for k in ("q","t","z")}
        if not all(np.isfinite(value).all() for value in profile.values()):
            raise ValueError(f"Incomplete ERA5 data at {hour}")
        np.savez_compressed(CACHE / f"era5_{hour:%Y%m%dT%H}.npz", **profile,
                            level=slab[vertical].values, latitude=latitude.values, longitude=longitude.values)
    print(f"Cached {len(pending)} pressure profiles for the radar acquisitions")


if __name__ == "__main__":
    main()
