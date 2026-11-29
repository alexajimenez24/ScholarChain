"""Writes each manifest's entrypointSha256 and config-sha256 argument from the files on
disk. Run after any edit of a run.sh or config.json, BEFORE the commit; never after the
human has signed a manifest (the signature would no longer match).

Usage: python3 -I -B experiments/lib/pin.py [--check]"""

import glob
import hashlib
import json
import os
import sys


def sha(path):
    with open(path, "rb") as h:
        return hashlib.sha256(h.read()).hexdigest()


def pinned(folder):
    with open(os.path.join(folder, "manifest.json"), encoding="utf-8") as h:
        manifest = json.load(h)
    want = dict(manifest, entrypointSha256=sha(os.path.join(folder, manifest["entrypoint"])),
                args=["config-sha256=" + sha(os.path.join(folder, "config.json"))])
    return manifest, want


if __name__ == "__main__":
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    stale = []
    for path in sorted(glob.glob(os.path.join(base, "*", "manifest.json"))):
        have, want = pinned(os.path.dirname(path))
        if have != want:
            stale.append(os.path.relpath(path, base))
            if "--check" not in sys.argv:
                with open(path, "w", encoding="utf-8") as h:
                    json.dump(want, h, indent=2)
                    h.write("\n")
    print(("stale: " if "--check" in sys.argv else "pinned: ") + (", ".join(stale) or "none"))
    sys.exit(1 if stale and "--check" in sys.argv else 0)
