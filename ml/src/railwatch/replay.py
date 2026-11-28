"""Replay historical satellite measurements along a railway and compare event flags."""
import argparse
from datetime import date
import json
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio

from .coverage import sample_raster, validate_grid


def dates(pair):
    start, end = (date.fromisoformat(s) for s in str(pair).split("_"))
    if start >= end:
        raise ValueError(f"Invalid acquisition interval {pair!r}")
    return start, end


def interval(start, end):
    return f"{start.isoformat()}_{end.isoformat()}"


def canonical(pair):
    return interval(*dates(pair))


def duration(pair):
    start, end = dates(pair)
    return (end - start).days


def read_csv_series(spec, table_dir):
    data = pd.read_csv(table_dir / spec["file"])
    source = spec["pair"]
    pair_values = (data[source] if isinstance(source, str)
                   else data[source[0]].astype(str) + "_" + data[source[1]].astype(str))
    data = data.assign(pair_id=pair_values)
    entries = []
    for series in spec["series"]:
        subset = data
        for column, allowed in series.get("where", {}).items():
            subset = subset[subset[column].isin(allowed if isinstance(allowed, list) else [allowed])]
        samples = subset[["pair_id", spec["position"], series.get("value", spec.get("value", "value"))]].copy()
        samples.columns = ["pair", "chainage_m", "value"]
        if "origin_m" in spec:
            samples["chainage_m"] += spec["origin_m"]
        entries.append((series, samples))
    return entries


def read_licsar_series(spec, root):
    route = pd.read_csv(root / spec["route"])
    step = float(spec["spacing_m"])
    count = float(spec["baseline_m"]) / step
    if not count.is_integer() or not np.allclose(np.diff(route.m), step):
        raise ValueError("The LiCSAR profile must use regular spacing and an exact baseline step count")
    xy = route[["lon", "lat"]].to_numpy()
    baseline_steps = int(count)
    folder = root / spec["directory"]
    wavelength_m = 299792458 / float(spec["frequency_hz"])
    phase_to_cm = -wavelength_m * 100 / (4 * np.pi)
    frames = {}
    for pair in spec["pairs"]:
        first, second = dates(pair)
        stem = f"{first:%Y%m%d}_{second:%Y%m%d}.geo."
        with (rasterio.open(folder / (stem + "unw.tif")) as phase,
              rasterio.open(folder / (stem + "cc.tif")) as coh):
            validate_grid(phase, coh)
            if phase.crs.to_epsg() != 4326 or coh.dtypes[0] != "uint8":
                raise ValueError(f"Unexpected LiCSAR grid or coherence encoding for {pair}")
            values = sample_raster(phase, xy)
            quality = sample_raster(coh, xy) / 255
        quality[quality == 0] = np.nan
        values[(values == 0) | ~np.isfinite(quality) | (quality < spec["coherence_min"])] = np.nan
        frames[pair] = {
            "phase_difference": pd.Series(values * phase_to_cm).diff(baseline_steps),
            "coherence": quality,
        }
    entries = []
    for series in spec["series"]:
        start = baseline_steps if series["quantity"] == "phase_difference" else 0
        parts = [pd.DataFrame({"pair": pair, "chainage_m": route.m.iloc[start:],
                              "value": values[series["quantity"]][start:]})
                 for pair, values in frames.items()]
        entries.append((series, pd.concat(parts, ignore_index=True)))
    return entries


def load_series(config, root, table_dir):
    datasets = {}
    for spec in config["inputs"]:
        if spec["kind"] == "csv":
            series = read_csv_series(spec, table_dir)
        elif spec["kind"] == "licsar_profile":
            series = read_licsar_series(spec, root)
        else:
            raise ValueError(f"Unknown replay input {spec['kind']!r}")
        for definition, sample in series:
            name = definition["id"]
            if name in datasets or sample.empty:
                raise ValueError(f"Duplicate or empty replay series {name}")
            sample["pair"] = sample.pair.map(canonical)
            sample.loc[~np.isfinite(sample.value), "value"] = np.nan
            measurements = sample.pivot(index="chainage_m", columns="pair", values="value").sort_index()
            if not np.isfinite(measurements.index).all():
                raise ValueError(f"Invalid chainage in {name}")
            datasets[name] = definition, measurements
    return datasets


def contains_excluded_day(pair, excluded):
    start, end = dates(pair)
    return any(start <= day <= end for day in excluded)


def reference_pairs(target, history, scenario, is_event):
    excluded = [date.fromisoformat(day) for day in scenario.get("exclude_dates", [])]
    if contains_excluded_day(target, excluded):
        return []
    forced = scenario.get("event_controls", {}).get(target) if is_event else None
    eligible = [p for p in sorted(history) if p != target
                and duration(p) == duration(target) and not contains_excluded_day(p, excluded)]
    if forced is not None:
        if len(set(forced)) != len(forced) or not set(forced) <= set(eligible):
            raise ValueError(f"Invalid fixed controls for {target}")
        return forced
    mode = scenario["mode"]
    if mode == "leave_one_out":
        return [p for p in eligible if not is_event or dates(p)[1] <= dates(target)[0]]
    if mode == "rolling":
        start, end = dates(target)
        if scenario.get("allow_overlap", False):
            eligible = [p for p in eligible if dates(p)[1] < end]
        else:
            eligible = [p for p in eligible if dates(p)[1] <= start]
        limit = scenario["max_controls"]
        if limit < 1:
            raise ValueError("max_controls must be positive")
        return eligible[-limit:]
    raise ValueError(f"Unknown replay mode {mode!r}")


def compare(target, controls, config):
    values = target.abs() if config.get("absolute") else target
    previous = controls.abs() if config.get("absolute") else controls
    counts = previous.count(axis=1)
    side = config["side"]
    if side not in ("upper", "lower"):
        raise ValueError(f"Unknown screening side {side!r}")
    upper = side == "upper"
    rule = config["rule"]
    if rule == "extreme":
        limit = previous.max(axis=1) if upper else previous.min(axis=1)
    elif rule == "iqr":
        q1, q3 = (previous.quantile(q, axis=1) for q in (.25, .75))
        margin = config.get("iqr_multiplier", 1.5) * (q3 - q1)
        limit = q3 + margin if upper else q1 - margin
    else:
        raise ValueError(f"Unknown screening rule {rule!r}")
    if "limit_min" in config or "limit_max" in config:
        limit = limit.clip(lower=config.get("limit_min"), upper=config.get("limit_max"))
    eligible = values.notna() & counts.ge(config["min_controls"])
    excess = values - limit if upper else limit - values
    flagged = eligible & excess.gt(config.get("tolerance", 0))
    if "min_value" in config:
        flagged &= values.ge(config["min_value"])
    return pd.DataFrame({
        "value": target, "rule_value": values, "usable_controls": counts,
        "limit": limit.where(counts.ge(config["min_controls"])),
        "excess": excess.where(eligible), "eligible": eligible,
        "flagged": flagged.astype("boolean").where(eligible),
    })


def run_lengths(points, step):
    points = np.asarray(sorted(points), dtype=float)
    if not len(points):
        return []
    return np.split(points, np.flatnonzero(~np.isclose(np.diff(points), step, rtol=0, atol=1e-6)) + 1)


def summarize(points, definition, metadata, step):
    selected = points.index[points.flagged.fillna(False)]
    spans = run_lengths(selected, step)
    before, after = definition.get("footprint_m", (0, 0))
    minimum = definition.get("min_consecutive")
    runs = [
        dict(metadata, start_m=span[0], end_m=span[-1], positions=len(span),
             span_m=span[-1] - span[0], footprint_start_m=span[0]-before,
             footprint_end_m=span[-1]+after, meets_run_rule=None if minimum is None else len(span) >= minimum)
        for span in spans
    ]
    eligible = int(points.eligible.sum())
    summary = dict(metadata, positions=len(points), measured=int(points.value.notna().sum()),
                   eligible=eligible, flagged=len(selected),
                   flag_fraction=len(selected)/eligible if eligible else np.nan,
                   longest_run_positions=max((len(s) for s in spans), default=0),
                   qualifying_runs=sum(bool(r["meets_run_rule"]) for r in runs) if minimum is not None else None)
    return summary, runs


def joint_comparison(points, members, threshold):
    flags = points[points.series.isin(members)].pivot(index="chainage_m", columns="series", values="flagged")
    votes = flags.fillna(False).sum(axis=1)
    available = flags.notna().sum(axis=1)
    enough_votes = votes.ge(threshold)
    could_reach_threshold = (votes + len(members) - available).ge(threshold)
    eligible = available.ge(threshold) & (enough_votes | ~could_reach_threshold)
    return pd.DataFrame({"value": votes.where(eligible), "eligible": eligible,
                         "flagged": votes.ge(threshold).astype("boolean").where(eligible)})


def common_coverage(points):
    rows = []
    source = points.dropna(subset=["flagged"])
    for (scenario, series, days), group in source.groupby(["scenario", "series", "days"], sort=False):
        historical = group[group.cohort.eq("pre_earthquake")]
        for event, event_rows in group[group.cohort.eq("earthquake")].groupby("target"):
            event_flags = event_rows.set_index("chainage_m").flagged
            for prior, prior_rows in historical.groupby("target"):
                common = pd.concat([event_flags.rename("event"), prior_rows.set_index("chainage_m").flagged
                                    .rename("prior")], axis=1, join="inner")
                rows.append(dict(scenario=scenario, series=series, days=days, event=event,
                                 historical_target=prior, common_positions=len(common),
                                 event_flags=int(common.event.sum()), historical_flags=int(common.prior.sum())))
    return pd.DataFrame(rows)


def replay(config, datasets):
    events = set(config["events"])
    step = config.get("spacing_m", 100)
    summaries, runs, details, references = [], [], [], []
    for scenario in config["scenarios"]:
        for series, (definition, matrix) in datasets.items():
            event_pairs = set(matrix.columns) & events
            history = set(matrix.columns) - events
            if scenario["mode"] == "leave_one_out" and event_pairs:
                cutoff = min(dates(pair)[0] for pair in event_pairs)
                history = {pair for pair in history if dates(pair)[1] <= cutoff}
            for target in sorted(history | event_pairs):
                event = target in events
                controls = reference_pairs(target, history, scenario, event)
                if len(controls) < definition["min_controls"]:
                    continue
                cohort = "earthquake" if event else "pre_earthquake"
                meta = dict(scenario=scenario["id"], series=series, target=target, days=duration(target), cohort=cohort)
                row = compare(matrix[target], matrix[controls], definition)
                summary, patches = summarize(row, definition, meta, step)
                summaries.append(summary)
                runs.extend(patches)
                details.append(row.rename_axis("chainage_m").reset_index().assign(**meta, controls=",".join(controls)))
                acquisitions = set(target.split("_"))
                used = {d for p in controls for d in p.split("_")}
                references.append(dict(meta, controls=",".join(controls),
                                       shared_target_dates=",".join(sorted(acquisitions & used))))
    if not details:
        raise ValueError("No target pair has enough matched historical controls")
    points = pd.concat(details, ignore_index=True)
    for definition in config.get("joint_rules", []):
        members = definition["members"]
        threshold = definition["min_flags"]
        if len(set(members)) != len(members) or not set(members) <= set(datasets) or not 1 <= threshold <= len(members):
            raise ValueError(f"Invalid joint screening rule {definition['id']}")
        keys = ["scenario", "target", "days", "cohort"]
        groups = points[points.series.isin(members)].groupby(keys, sort=False)
        for key, group in groups:
            row = joint_comparison(group, members, threshold)
            meta = dict(zip(keys, key, strict=True), series=definition["id"])
            summary, patches = summarize(row, definition, meta, step)
            summaries.append(summary)
            runs.extend(patches)
            details.append(row.reset_index().assign(**meta, controls=""))
    screened = pd.concat(details, ignore_index=True)
    return {
        "screened_positions": screened,
        "summary": pd.DataFrame(summaries),
        "runs": pd.DataFrame(runs),
        "references": pd.DataFrame(references),
        "common_coverage": common_coverage(screened),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--root", type=Path, required=True, help="case root containing original inputs")
    parser.add_argument("--tables", type=Path, help="directory containing precomputed measurement CSVs")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    tables = args.tables or args.root / "outputs/sekeroba_pilot"
    results = replay(config, load_series(config, args.root, tables))
    args.out.mkdir(parents=True, exist_ok=True)
    for name, data in results.items():
        data.to_csv(args.out / f"{name}.csv", index=False)
    print(results["summary"].groupby(["scenario", "series", "cohort"]).agg(
        pairs=("target", "size"), eligible=("eligible", "sum"), flagged=("flagged", "sum"),
        longest_run=("longest_run_positions", "max")).to_string())


if __name__ == "__main__":
    main()
