#!/usr/bin/env python3
"""Check a freshly extracted Piano Player archive without builder paths."""

import os
import plistlib
import subprocess
import sys
from pathlib import Path


def verify(app: Path) -> None:
    contents = app / "Contents"
    info = plistlib.loads((contents / "Info.plist").read_bytes())
    if info.get("PianoEngineRoot") != "@bundle":
        raise ValueError("app does not select its bundled engine")
    engine = contents / "Resources" / "engine"
    launcher = contents / "MacOS" / "PianoPlayer"
    if not launcher.is_file() or not os.access(launcher, os.X_OK):
        raise ValueError(f"native launcher is missing: {launcher}")
    if (engine / ".venv").exists():
        raise ValueError("archive still depends on a hidden virtual environment")
    python = engine / "python" / "bin" / "python3.12"
    if not python.is_file() or not os.access(python, os.X_OK):
        raise ValueError(f"bundled playback interpreter is missing: {python}")
    for path in engine.rglob("*"):
        if path.is_symlink():
            target = os.readlink(path)
            if os.path.isabs(target) or not path.resolve().is_relative_to(engine.resolve()):
                raise ValueError(f"engine symlink escapes the app: {path} -> {target}")
    code = (
        "import piano_player.desktop, numpy, pedalboard, rtmidi, "
        "sounddevice, soundfile, sys; "
        "print(sys.prefix); print(piano_player.desktop.__file__)"
    )
    env = {"PATH": "/usr/bin:/bin", "HOME": str(app.parent),
           "PYTHONNOUSERSITE": "1"}
    result = subprocess.run([str(python), "-c", code], cwd=engine, env=env,
                            text=True, capture_output=True, timeout=30)
    if result.returncode:
        raise ValueError(f"bundled playback imports failed:\n{result.stderr}")
    for location in result.stdout.splitlines():
        if not Path(location).resolve().is_relative_to(engine.resolve()):
            raise ValueError(f"playback imported outside the app: {location}")
    signature = subprocess.run(["codesign", "--verify", "--deep", "--strict", str(app)],
                               text=True, capture_output=True)
    if signature.returncode:
        raise ValueError(f"extracted app signature is invalid:\n{signature.stderr}")


if __name__ == "__main__":
    try:
        verify(Path(sys.argv[1]))
    except (IndexError, OSError, ValueError, subprocess.TimeoutExpired) as error:
        raise SystemExit(f"Bundle verification failed: {error}")
    print("Bundled playback engine verified")
