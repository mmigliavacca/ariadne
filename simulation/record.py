"""What has to be written down to repeat a run."""

import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np


def run_record(run_id):
    git = ["git", "-C", str(Path(__file__).parent)]
    return {"run_id": run_id, "started": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "commit": subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip(),
            "uncommitted_changes": bool(subprocess.check_output([*git, "status", "--porcelain"], text=True)),
            "python": platform.python_version(), "numpy": np.__version__}
