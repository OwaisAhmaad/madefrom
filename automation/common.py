"""Shared helpers: paths, config, logging, subprocess, media probing."""
from __future__ import annotations

import json
import logging
import shutil
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"
LOG_DIR = ROOT / "logs"


def load_config(name: str) -> dict[str, Any]:
    with open(CONFIG_DIR / f"{name}.json", encoding="utf-8") as f:
        return json.load(f)


def get_logger(name: str = "madefrom") -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    LOG_DIR.mkdir(exist_ok=True)
    fmt = logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s")
    fh = logging.FileHandler(LOG_DIR / "madefrom.log", encoding="utf-8")
    fh.setFormatter(fmt)
    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    logger.addHandler(fh)
    logger.addHandler(sh)
    return logger


class ToolMissing(RuntimeError):
    pass


def require_tool(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise ToolMissing(
            f"'{name}' was not found on PATH. Run scripts/setup_windows.ps1 or see docs/SETUP_WINDOWS.md."
        )
    return path


def run(cmd: list[str], log: logging.Logger | None = None, cwd: Path | None = None) -> subprocess.CompletedProcess:
    """Run a command, raise with stderr tail on failure (never silently skip)."""
    log = log or get_logger()
    log.debug("run: %s", " ".join(map(str, cmd)))
    proc = subprocess.run([str(c) for c in cmd], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", cwd=str(cwd) if cwd else None)
    if proc.returncode != 0:
        tail = "\n".join(proc.stderr.strip().splitlines()[-15:])
        raise RuntimeError(f"Command failed ({proc.returncode}): {cmd[0]}\n{tail}")
    return proc


def probe(path: str | Path) -> dict[str, Any]:
    require_tool("ffprobe")
    out = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format",
               "-show_streams", str(path)]).stdout
    return json.loads(out)


def duration(path: str | Path) -> float:
    return float(probe(path)["format"]["duration"])


def rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT)).replace("\\", "/")
    except ValueError:
        return str(path)


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def ass_color(h: str, alpha: int = 0) -> str:
    r, g, b = hex_to_rgb(h)
    return f"&H{alpha:02X}{b:02X}{g:02X}{r:02X}"


def brand_font(size: int, weight: int = 800):
    """Montserrat variable font at a given weight (100-900)."""
    from PIL import ImageFont
    font = ImageFont.truetype(str(ROOT / "assets/fonts/Montserrat-Variable.ttf"), size)
    try:
        font.set_variation_by_axes([weight])
    except Exception:  # FreeType built without variation support
        pass
    return font
