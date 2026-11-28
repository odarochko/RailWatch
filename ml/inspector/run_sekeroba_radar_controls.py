"""Run the matched ISCE2 radar-offset pairs on Tracks 14 and 21."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from fetch_sekeroba_slc import RAW
from prepare_sekeroba_isce import prepare_config, prepare_dem, WORK

from case_paths import ROOT, source_manifest
WORK_R = ROOT / "data/work/sekeroba_radar_controls"
RUNNER = Path(__file__).with_name("run_sekeroba_isce.sh")
EVENTS = {14: ("2023-01-28", "2023-02-09"),
          21: ("2023-01-29", "2023-02-10")}
SWATHS = {14: 3, 21: 2}
ROI = {14: (37.20, 37.43, 36.72, 36.85), 21: (37.02, 37.32, 36.72, 36.85)}


def pairs(track):
    a, b = EVENTS[track]
    days = [date.fromisoformat(a) - timedelta(days=i * 12) for i in (3, 2, 1, 0)]
    days.append(date.fromisoformat(b))
    return [(str(p), str(q)) for p, q in zip(days, days[1:])]


def scene_input(record):
    archive = RAW / "slc" / record["fileName"]
    subset = RAW / "slc_vv" / f"{archive.stem}.SAFE"
    return archive if archive.is_file() else subset


def work_dir(track, a, b):
    if track == 14 and (a, b) == EVENTS[14]:
        return WORK / "event"
    return WORK_R / f"{track:03d}" / f"{a}_{b}"


def done(folder, *, coherence_only=False):
    if coherence_only:
        return (folder / "PICKLE/mergebursts").is_file()
    suffixes = ("filt_dense_offsets", "dense_offsets_cov", "dense_offsets_snr")
    return all((folder / "merged" / f"{key}.bil.geo.vrt").is_file() for key in suffixes)


def run(track, a, b, inputs, dem, *, coherence_only=False):
    folder = work_dir(track, a, b)
    if done(folder, coherence_only=coherence_only):
        return
    config = prepare_config(True, run=folder, scenes=inputs, swath=SWATHS[track],
                            roi=ROI[track], dem=dem)
    env = dict(os.environ, ISCE2_RUN_DIR=str(folder), ISCE2_CONFIG=config.name, OMP_NUM_THREADS="5")
    print(f"Starting Track {track} {a} to {b}", flush=True)
    with (folder / "run.log").open("w") as output:
        args = ["--end=mergebursts"] if coherence_only else []
        result = subprocess.run(["bash", str(RUNNER), *args], stdout=output, stderr=subprocess.STDOUT, env=env)
    if result.returncode or not done(folder, coherence_only=coherence_only):
        raise RuntimeError(f"Track {track} {a} to {b} failed; see {folder / 'run.log'}")
    print(f"Finished Track {track} {a} to {b}", flush=True)


def main():
    coherence_replacement = "--coherence-replacement" in sys.argv
    extended = "--extended" in sys.argv or coherence_replacement
    source = "asf_radar_extended_scenes.geojson" if extended else "asf_radar_control_scenes.geojson"
    inventory = json.loads(source_manifest(RAW, source).read_text())
    planned = json.loads(source_manifest(RAW, "asf_radar_extended_pairs.json").read_text()) if extended else None
    lookup = {(f["properties"]["pilot_track"], f["properties"]["startTime"][:10]): f["properties"]
              for f in inventory["features"]}
    descending_dem = WORK / "dem/sekeroba_track21.wgs84"
    if not descending_dem.is_file():
        prepare_dem(bounds=(36.35, 36.77, 37.92, 37.70), name=descending_dem.name)
    dem = {14: WORK / "dem/sekeroba.wgs84", 21: descending_dem}
    if coherence_replacement:
        start, end = "2022-10-25", "2022-11-06"
        inputs = [scene_input(lookup[21, day]) for day in (start, end)]
        run(21, start, end, inputs, dem[21], coherence_only=True)
        return
    selected = {track: (planned[str(track)] if extended else pairs(track)) for track in EVENTS}
    pending = {(track, a, b): [scene_input(lookup[track, d]) for d in (a, b)]
               for track in EVENTS for a, b in selected[track] if not done(work_dir(track, a, b))}
    errors = []
    active = set()
    missing_limit = time.monotonic() + (3000 if extended else 1500)
    with ThreadPoolExecutor(max_workers=4 if extended else 3) as pool:
        while pending or active:
            for future in tuple(active):
                if not future.done():
                    continue
                active.remove(future)
                try:
                    future.result()
                except RuntimeError as e:
                    errors.append(str(e))
                    print(str(e), flush=True)
            pilot_running = extended and not all(done(work_dir(t, a, b)) for t in EVENTS for a, b in pairs(t))
            capacity = (2 if pilot_running else 4) if extended else 3
            for (track, a, b), files in list(pending.items()):
                if len(active) >= capacity:
                    break
                if all(p.exists() for p in files):
                    del pending[track, a, b]
                    active.add(pool.submit(run, track, a, b, files, dem[track]))
            if pending and time.monotonic() > missing_limit and not active:
                raise RuntimeError(f"Some ASF inputs did not arrive: {list(pending)}")
            if pending or active:
                time.sleep(5)
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
