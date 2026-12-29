"""Run a Blender shot in its own Python.

`bpy` (Blender as a module) is locked to one Python version, a different one
from the rest of this project. `uv` gives each shot an isolated, cached
environment, so neither side constrains the other and nobody installs Blender.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import subprocess
from pathlib import Path

from ..project import Project

log = logging.getLogger(__name__)

BPY, PYTHON = "5.3.1", "3.13"
_KIT = Path(__file__).parent


def render_shot(project: Project, name: str, draft: bool = False, still: int | None = None) -> Path:
    """Render `blender/<name>.py` to PNG frames and return their folder.

    Frames land in a folder named after everything that affects them, so an
    interrupted render resumes and an edited shot never mixes with old frames.
    """
    source = project.root / "blender" / f"{name}.py"
    if not source.exists():
        raise FileNotFoundError(f"no Blender shot at {source}")
    recipe = source.read_bytes() + (_KIT / "kit.py").read_bytes() + BPY.encode() + bytes([draft])
    key = hashlib.sha256(recipe).hexdigest()[:10]
    shot = project.build / "blender" / name
    folder = shot / (f"still-{key}" if still is not None else key)
    folder.mkdir(parents=True, exist_ok=True)

    command = ["uv", "run", "--no-project", "--python", PYTHON, "--with", f"bpy=={BPY}"]
    command += ["python", str(source)]
    env = os.environ | {
        "PYTHONPATH": str(_KIT),
        "KIT_OUT": str(folder),
        "KIT_DRAFT": "1" if draft else "",
        "KIT_STILL": "" if still is None else str(still),
    }
    env.pop("VIRTUAL_ENV", None)
    with subprocess.Popen(
        command, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
    ) as process:
        tail: list[str] = []
        for line in process.stdout:
            tail = [*tail[-25:], line]
            if line.startswith("kit:"):
                log.info("%s %s", name, line[4:].strip())
    if process.returncode:
        raise RuntimeError(f"Blender shot '{name}' failed:\n{''.join(tail)}")

    if still is None:
        spec = json.loads((folder / "shot.json").read_text())
        (shot / "latest.json").write_text(json.dumps({"folder": folder.name, **spec}))
    return folder
