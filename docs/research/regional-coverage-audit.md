# Railway measurement coverage audit

The audit counts a comparison as covered when the **same product or radar view**
has a valid measurement at both endpoints. A union counts comparisons that
pass in at least one member. Product thresholds, sampling distances and the
assessment footprint come from the case configuration.

## Run the audit

Run from the Cassini `ml/` directory after `uv sync --locked`. The commands below
use the original RailWatch checkout as the data root.

```sh
export PYTHONPATH="$PWD/src"
case_root="$(realpath ../../RailWatch)"
for case in turkiye-trunk kaikoura turkiye-syria-footprint; do
  .venv/bin/python -m railwatch.coverage "configs/coverage/$case.json" \
    --root "$case_root" --out "outputs/regional_coverage/$case"
done
```

The first two configurations use archived endpoint CSVs. The regional one takes
the saved OpenStreetMap linework and the [published shaking footprint](https://oleksastepaniuk.github.io/RailWatch/data/sekeroba/shaking.geojson).
The input paths are relative to the data root. When the two checkouts have
different names, edit the footprint path in the regional configuration. The
Track 14 products in these examples come from the original BogSignal cache.
Point its ISCE paths at your local copy of the published grids if needed.

For a new case, supply archived endpoint CSVs or a railway vector layer and an
assessment polygon. Use a projected CRS with metre units for line sampling and
nearest-point distances. The input readers handle mapped scalar and vector
rasters, ISCE grids with range and fit rasters, numerical point products, and
nearest valid pixels in a WGS84 raster. The configuration can require companion
quality thresholds, mask encoded zeros, and combine completed comparisons.

The outputs are `coverage_summary.csv`, `positions.csv` with one Boolean per
product and the geographic endpoint coordinates, and `field_site_coverage.csv`
when documented sites are supplied.

## Regional replay

The two archived configurations reproduced all 36 earlier summary rows,
the per-position availability masks for those 36 products, and 153 documented-site
coverage rows. The archived Türkiye trunk still has 9 of 2,603 LiCSAR
comparisons at coherence 0.30. Kaikōura has 1 of 1,120, and the independent UCSD
Sentinel-1 product returns 348 with a 100 m endpoint search radius.

The regional configuration sampled **13,160 positions** across the mapped
Türkiye and Syria footprint at MMI VI or greater. It merges connected rail,
clips to the report's footprint, and advances every 100 m where a full 500 m
comparison fits within a connected part. Junction breaks, short fragments,
and footprint edges reduce the count relative to total mapped track length.
Parallel mapped tracks can contribute separate comparisons.

| Product | Both endpoints usable | Coverage |
|---|---:|---:|
| LiCSAR phase, coherence at least 0.30 | 4,865 | 37.0% |
| Published Sentinel-1 range, either Track 14 or 21 | 10,719 | 81.5% |
| Published Sentinel-1 azimuth, either Track 14 or 21 | 10,542 | 80.1% |
| Published Sentinel-2 horizontal tracking, either product | 8,617 | 65.5% |
| Published Sentinel-1 range or Sentinel-2 tracking | 11,499 | 87.4% |

The range and azimuth rows use endpoint fit limits of 0.50 m and 3.0 m,
respectively. Adding Track 21 recovers 3,381 range comparisons beyond Track 14.
Optical tracking adds 780 more beyond the two radar range views. The tested
range and optical products leave 1,661 positions uncovered. The ALOS-2
split-band field is counted separately as numerical coverage because its
supplied grid has no per-pixel quality mask.

The regional LiCSAR percentage uses a much broader network than the original
trunk experiment. It measures coverage across that network and does not change
the earlier trunk result. The audit measures data availability under each
product's quality rules. Historical anomaly screening and field inspection
outcomes are separate inputs for prioritizing damage.
