#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
case_root="${RAILWATCH_CASE_ROOT:-$root}"
isce_env="$(cd "${ISCE2_ENV:-$case_root/isce}" && pwd)"
export PROJ_DATA="$isce_env/share/proj"
export GDAL_DATA="$isce_env/share/gdal"
export PATH="$isce_env/bin:$PATH"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-6}"
export OPENBLAS_NUM_THREADS=1
export MPLBACKEND=Agg
app="$(python -c 'from importlib.util import find_spec; from pathlib import Path; print(Path(find_spec("isce").origin).parent / "applications" / "topsApp.py")')"
cd "${ISCE2_RUN_DIR:-$case_root/data/work/sekeroba_isce/event}"
if [ "$#" -eq 0 ]; then
    set -- --steps
fi
python -u "$app" "${ISCE2_CONFIG:-topsApp.xml}" "$@" 2>&1 | tee "topsApp_$(date +%H%M%S).log"
