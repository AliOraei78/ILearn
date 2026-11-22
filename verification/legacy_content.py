import os
import sys
from pathlib import Path

LEGACY_CONTENT = Path(os.environ.get("ILEARN_LEGACY_CURRICULUM", Path(__file__).resolve().parents[1] / "artifacts/curriculum-legacy"))
LEGACY_AUTHORING = LEGACY_CONTENT / "authoring"


def use_legacy_authoring():
    if not LEGACY_AUTHORING.is_dir():
        raise FileNotFoundError(f"Restore the legacy curriculum authoring archive at {LEGACY_AUTHORING}")
    path = str(LEGACY_AUTHORING.resolve())
    if path not in sys.path:
        sys.path.insert(0, path)
