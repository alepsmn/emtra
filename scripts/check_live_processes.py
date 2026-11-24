"""Refuse a shared-broker run while a Python EMTRA service or world is live in any checkout."""

import os
import re
import sys
from pathlib import Path


def emtra_module(argv: list[bytes]) -> bytes | None:
    if not re.fullmatch(rb"python(?:[0-9]+(?:\.[0-9]+)*)?", os.path.basename(argv[0])):
        return None
    args = iter(argv[1:])
    for arg in args:
        if arg == b"-m":
            module = next(args, b"")
            return module if module.startswith(b"services.") or module == b"sim.world" else None
        if arg in (b"-X", b"-W", b"--check-hash-based-pycs"):
            next(args, None)
        elif not arg.startswith(b"-") or arg.startswith(b"-c") or arg in (b"--", b"-"):
            break  # script, command or stdin: subsequent arguments belong to the application
    return None


def main() -> int:
    found = False
    for proc in Path("/proc").glob("[0-9]*"):
        try:
            module = emtra_module((proc / "cmdline").read_bytes().split(b"\0"))
            if module is None:
                continue
            try:
                cwd = (proc / "cwd").readlink()
            except PermissionError:
                cwd = "<permission denied>"
        except (FileNotFoundError, ProcessLookupError):
            continue  # process exited during the scan
        print(f"Live {os.fsdecode(module)}: PID {proc.name}, cwd {cwd}", file=sys.stderr)
        found = True
    return int(found)


if __name__ == "__main__":
    sys.exit(main())
