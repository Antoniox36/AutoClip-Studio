"""Resolve local program resources without relying on the working directory."""

import functools
import os
import subprocess as sp
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent
WORK = BASE / "assets"
if not WORK.is_dir():
    WORK = ROOT.parents[2] / "work" if ROOT.name == "src" else ROOT.parents[1] / "work"
STATE = (
    Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "AutoClipStudio" / "Data"
    if (BASE / "runtime").exists()
    else WORK
)
STATE.mkdir(parents=True, exist_ok=True)


def worker(name):
    runtime = BASE / "runtime" / "python.exe"
    if runtime.exists():
        return runtime
    dev = WORK / name / "Scripts/python.exe"
    return dev if dev.exists() else Path(sys.executable).with_name("python.exe")


@functools.lru_cache(maxsize=2)
def codec(ff):
    try:
        run = sp.run(
            [
                ff,
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=s=320x240:d=0.1",
                "-frames:v",
                "1",
                "-c:v",
                "h264_nvenc",
                "-f",
                "null",
                "-",
            ],
            timeout=12,
            capture_output=True,
            creationflags=sp.CREATE_NO_WINDOW,
        )
        if run.returncode == 0:
            return "h264_nvenc"
    except (OSError, sp.TimeoutExpired):
        pass
    return "libx264"


def encoder(ff, quality):
    if codec(ff) == "h264_nvenc":
        return ["-c:v", "h264_nvenc", "-cq", str(quality)]
    return ["-c:v", "libx264", "-preset", "veryfast", "-crf", str(quality), "-threads", "4"]
