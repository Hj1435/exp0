#!/usr/bin/env python3
"""Apply the Windows fcntl compatibility patch to the active upkie install.

Upkie 13.2.0 imports ``fcntl`` (a Linux-only module) from
``upkie/utils/joystick.py``.  On Windows this raises ModuleNotFoundError even
when no joystick is used.  This script replaces that import with a small
try/except fallback.  It is idempotent: running it twice is harmless.

Usage (in the Miniforge Prompt, with the upkie environment activated):

    python fix_upkie_windows.py
"""

from __future__ import annotations

import sys
import sysconfig
from pathlib import Path

PATCHED_IMPORT = '''try:
    from fcntl import ioctl
except ImportError:  # Windows has no fcntl; joystick input is Linux-only

    def ioctl(*args, **kwargs):
        raise OSError("Joystick input is only supported on Linux")
'''


def main() -> int:
    site_packages = Path(sysconfig.get_paths()["purelib"])
    target = site_packages / "upkie" / "utils" / "joystick.py"
    print(f"Python environment: {sys.prefix}")
    print(f"Target file:        {target}")

    if not target.is_file():
        print(
            "ERROR: upkie is not installed in this environment. "
            "Activate the upkie environment first.",
            file=sys.stderr,
        )
        return 1

    text = target.read_text(encoding="utf-8")
    if "Joystick input is only supported on Linux" in text:
        print("Already patched; nothing to do.")
        return 0

    old_import = "from fcntl import ioctl\n"
    if old_import not in text:
        print(
            "ERROR: expected 'from fcntl import ioctl' was not found. "
            "This upkie version may differ; inspect the file manually.",
            file=sys.stderr,
        )
        return 1

    target.write_text(text.replace(old_import, PATCHED_IMPORT, 1), encoding="utf-8")
    print("Patched successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
