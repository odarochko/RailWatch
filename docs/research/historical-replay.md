# Historical replay and inspection screening

The replay applies a railway screening rule to the earthquake pair and to
individual earlier pairs. It reports where a target was measurable, where
historical controls supported a comparison, and which consecutive positions
were flagged. The same acquisition pair cannot supply its own reference band.

## Run

From Cassini's `ml/` directory after `uv sync --locked`:

```sh
export PYTHONPATH="$PWD/src"
case_root="$(realpath ../../RailWatch)"
.venv/bin/python -m railwatch.replay configs/replay/larissa.json \
  --root "$case_root" --out outputs/historical_replay/larissa
.venv/bin/python -m railwatch.replay configs/replay/sekeroba.json \
  --root "$case_root" --tables "$case_root/outputs/sekeroba_pilot" \
  --out outputs/historical_replay/sekeroba
```

With Cassini's local report checkpoint installed, the Şekeroba command can use
`--root .` from `ml/` and omit `--tables`. Its saved corrected and per-pair
measurements are already under `outputs/sekeroba_pilot/`.

The Larissa configuration uses its saved route profile and pinned LiCSAR
phase and coherence rasters. It recreates the three earlier temporal selection
variants. The catalog-screened variant uses the latest three comparably long
pairs ending on or before each target starts and excludes intervals spanning
the catalogued 14 December 2020 event. Pairs can share boundary acquisitions.

Şekeroba uses the pair-level tables produced by the
[inspector reproduction workflow](../reproduce-inspector-report.md). Run
`inspector/sekeroba_radar_corrections.py --era5` after matched radar offsets to
write the corrected pair-level range export. The replay holds out one historical
pair at a time. Each pre-earthquake target uses the other same-duration
historical pairs. The earthquake target uses all available earlier pairs, so
its band can have one additional control. This is a retrospective comparison.
Some historical pairs share acquisitions and some of the controls for a held-out
target occur after that target.

For a new case, map one CSV's date and chainage fields to one or more measurement
series in a config. A series can screen against the historical extreme or an
IQR fence, use a lower or upper threshold, require a minimum number of usable
controls, and optionally set an absolute movement floor. Both data and rule
must use the same units. For a LiCSAR profile use the `licsar_profile` adapter
with the sampling interval, baseline and coherence threshold specified.

## Outputs

- `screened_positions.csv` records the observed value, controls, threshold and
  flag for each position. A blank flag means the comparison is unresolved.
- `summary.csv` gives the eligible and flagged counts and the longest run per
  target.
- `runs.csv` gives the consecutive flagged positions and their along-track
  bounds. Gaps in eligibility break runs.
- `references.csv` records the actual controls and shared target acquisition
  dates for each individual measurement series.
- `common_coverage.csv` compares event and historical flags on positions eligible
  for both acquisitions.

## Verified results

**Larissa.** The reusable code reproduced the original summaries at
three-control support and the eligible position flags. The catalog-screened
historical targets reached a longest displacement run of **42 positions**
and a longest coherence-loss run of **336 positions**. The earthquake pairs
reached **14** and **3** respectively. These counts give the historical
variability under the original rule and sensor coverage.

**Şekeroba.** The Track 21 rule requires two of the range, azimuth and VH
indicators to flag at three or more consecutive positions. The earthquake pair
reproduced all three report segments. Across 37 eligible locations, it flagged
18 positions before the consecutive-run rule. Nine historical pairs had the
required measurements. One of those nine produced a qualifying segment at
**km 2.25–2.55**, overlapping 300 m of earthquake segment B. The documented
crossing at km 2.20 was selected in the earthquake result and was outside all
nine historical selections. The original January 2022 radar alignment failure
left one RTC-only pair ineligible for the joint rule.

The historical segment shows that the screening rule can highlight nearby track
outside an earthquake comparison. This small retrospective sample gives an
observed replay frequency. The field condition of the historical flagged segment
and inspection outcomes on adjacent sections remain unknown.
