from pathlib import Path
from typing import Mapping


def resolve_data_dir(env: Mapping[str, str], base_dir: Path) -> Path:
    """Return the data folder: JOBTRACKER_DATA_DIR if set and non-blank, else <base_dir>/data."""
    value = env.get("JOBTRACKER_DATA_DIR", "").strip()
    return Path(value) if value else base_dir / "data"
