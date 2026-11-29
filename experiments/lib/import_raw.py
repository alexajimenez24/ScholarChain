"""Copy finished run folders from target/experiments/<id>/<run>/ into
experiments/<id>/raw/<run>/ as NEW files only, with SHA256SUMS. Failed runs are imported
too. An already imported run is verified, never rewritten. Run it AFTER the last
experiment run (new files under experiments/ make the tree dirty).

Usage: python3 -I -B experiments/lib/import_raw.py [--root <repository root>]"""

import hashlib
import os
import shutil
import sys


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def files_of(folder):
    return sorted(os.path.relpath(os.path.join(d, f), folder) for d, _, fs in os.walk(folder) for f in fs)


def import_all(root):
    source = os.path.join(root, "target", "experiments")
    results = []
    for ident in sorted(os.listdir(source)) if os.path.isdir(source) else []:
        if not os.path.isdir(os.path.join(root, "experiments", ident)):
            results.append((ident, "-", "SKIPPED: no experiments/%s folder" % ident))
            continue
        for run in sorted(os.listdir(os.path.join(source, ident))):
            src = os.path.join(source, ident, run)
            dst = os.path.join(root, "experiments", ident, "raw", run)
            names = files_of(src)
            if os.path.exists(dst):
                same = all(os.path.isfile(os.path.join(dst, n)) and digest(os.path.join(dst, n)) == digest(os.path.join(src, n)) for n in names)
                results.append((ident, run, "ALREADY-IMPORTED" if same else "CONFLICT: raw differs from target; nothing changed"))
                continue
            os.makedirs(dst)
            sums = []
            for n in names:
                to = os.path.join(dst, n)
                os.makedirs(os.path.dirname(to), exist_ok=True)
                with open(os.path.join(src, n), "rb") as a, open(to, "xb") as b:
                    shutil.copyfileobj(a, b)
                sums.append("%s  %s\n" % (digest(to), n))
            with open(os.path.join(dst, "SHA256SUMS"), "x", encoding="utf-8") as h:
                h.writelines(sums)
            results.append((ident, run, "IMPORTED %d files" % len(names)))
    return results


if __name__ == "__main__":
    here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    rows = import_all(sys.argv[2] if len(sys.argv) == 3 and sys.argv[1] == "--root" else here)
    for r in rows:
        print("%s %s %s" % r)
    sys.exit(1 if any(r[2].startswith("CONFLICT") for r in rows) else 0)
