"""Frozen-input access for the Phase 16 derivation scripts.

Every input is looked up in docs/agent-runs/phase-16/frozen-raw.sha256 and its SHA-256
is checked before the first read. A file that is not in the list, or whose hash differs,
stops the script. Inputs are only read.
"""

import gzip
import hashlib
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
FREEZE = ROOT / "docs/agent-runs/phase-16/frozen-raw.sha256"
RESULTS = ROOT / "experiments/phase-16/results"
MAIN = pathlib.Path("/home/ajcreator/scholarchain")
Z95 = 1.959963984540054


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


class Frozen:
    def __init__(self):
        self.hashes = {}
        with open(FREEZE, encoding="utf-8") as f:
            for line in f:
                digest, name = line.rstrip("\n").split("  ", 1)
                self.hashes[name] = digest
        self.used = {}

    def _name(self, path):
        p = pathlib.Path(path)
        if not p.is_absolute():
            p = ROOT / p
        try:
            return str(p.relative_to(ROOT)), p
        except ValueError:
            return str(p), p

    def path(self, path):
        name, p = self._name(path)
        if name not in self.used:
            expected = self.hashes.get(name)
            if expected is None:
                raise SystemExit(f"input not in the freeze list: {name}")
            actual = sha256_file(p)
            if actual != expected:
                raise SystemExit(f"hash mismatch: {name}: {actual} != {expected}")
            self.used[name] = actual
        return p

    def json(self, path):
        with open(self.path(path), encoding="utf-8") as f:
            return json.load(f)

    def listed(self, directory, suffix):
        """Frozen files under a directory with the given suffix, sorted."""
        name, _ = self._name(directory)
        prefix = name.rstrip("/") + "/"
        found = sorted(n for n in self.hashes if n.startswith(prefix) and n.endswith(suffix))
        if not found:
            raise SystemExit(f"no frozen file under {name} with suffix {suffix}")
        return found

    def json_lines(self, directory, suffix):
        """(file name, parsed line) for every line of every matching frozen file."""
        for name in self.listed(directory, suffix):
            p = self.path(name)
            opener = gzip.open if name.endswith(".gz") else open
            with opener(p, "rt", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        yield name, json.loads(line)

    def manifest(self):
        return [{"path": n, "sha256": self.used[n]} for n in sorted(self.used)]


def wilson(k, n):
    """Wilson 95% score interval, or None when n is 0."""
    if n == 0:
        return None
    p = k / n
    z2 = Z95 * Z95
    centre = (p + z2 / (2 * n)) / (1 + z2 / n)
    half = Z95 * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / (1 + z2 / n)
    low = 0.0 if k == 0 else max(0.0, centre - half)
    high = 1.0 if k == n else min(1.0, centre + half)
    return [low, high]


def rate(k, n):
    return {"numerator": k, "denominator": n, "value": (k / n) if n else None}


def write_json(name, value):
    RESULTS.mkdir(parents=True, exist_ok=True)
    with open(RESULTS / name, "w", encoding="utf-8") as f:
        json.dump(value, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")


def write_text(name, text):
    RESULTS.mkdir(parents=True, exist_ok=True)
    with open(RESULTS / name, "w", encoding="utf-8") as f:
        f.write(text)
