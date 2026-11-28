"""Local paths for the Şekeroba case inputs and generated evidence."""
import os
from pathlib import Path

ML = Path(__file__).resolve().parents[1]
ROOT = Path(os.environ.get("RAILWATCH_CASE_ROOT", ML)).expanduser().resolve()
OUT = Path(os.environ.get("RAILWATCH_REPORT_OUTPUT", ROOT / "outputs/sekeroba_pilot")).expanduser().resolve()
MANIFESTS = Path(__file__).resolve().parent / "manifests"


def source_manifest(raw, name):
    """Use the run's input inventory when present, with the pinned manifest as fallback."""
    local = raw / name
    return local if local.is_file() else MANIFESTS / name
