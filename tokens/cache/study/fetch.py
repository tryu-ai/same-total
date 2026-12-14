"""Verify and fetch the publicly released, pinned Zstandard inputs only."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import NamedTemporaryFile
import argparse
import hashlib
import json
import re
import subprocess
import time

ROOT = Path(__file__).resolve().parent
LOCK = json.loads((ROOT / "sources.json").read_text(encoding="utf8"))
BASE = (
    "https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/resolve/"
)


def validate(name):
    week, f = name.split("/")
    assert re.fullmatch(r"[0-9-]{10}_[0-9-]{10}", week)
    assert re.fullmatch(r"[0-9-]{10}\.jsonl\.zst", f)
    assert re.fullmatch(r"[0-9a-f]{40}", LOCK["revision"])
    return BASE + LOCK["revision"] + "/release/" + week + "/traces/" + f


def verify(path, desc):
    if path.stat().st_size != desc["size"]:
        return False
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() == desc["sha256"]


def one(root, name, check=False):
    url = validate(name)
    folder = root / name
    desc = LOCK["files"][name]
    if folder.exists():
        if not verify(folder, desc):
            raise ValueError("Unexpected existing content for " + name)
        return "checked " + name
    if check:
        raise FileNotFoundError(name)
    folder.parent.mkdir(parents=True, exist_ok=True)
    for k in range(4):
        with NamedTemporaryFile(dir=folder.parent, delete=False) as t:
            tmp = Path(t.name)
        try:
            ok = subprocess.run(
                [
                    "curl",
                    "-q",
                    "--proto",
                    "=https",
                    "-fsL",
                    "--connect-timeout",
                    "16",
                    "--max-time",
                    "150",
                    "--max-filesize",
                    str(desc["size"]),
                    "-o",
                    str(tmp),
                    url,
                ]
            )
            if not ok.returncode and verify(tmp, desc):
                folder.hardlink_to(tmp)
                return "fetched " + name
        finally:
            tmp.unlink(missing_ok=True)
        time.sleep(1 << k)
    raise OSError("No verified response for " + name)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--check", action="store_true")
    p.add_argument("--workers", type=int, choices=range(1, 5), default=2)
    args = p.parse_args()
    names = sorted(LOCK["files"])
    target = args.directory.resolve()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        jobs = [pool.submit(one, target, name, args.check) for name in names]
        issues = []
        for j in jobs:
            try:
                print(j.result(), flush=True)
            except Exception as e:
                print(e, flush=True)
                issues.append(str(e))
    if issues:
        raise SystemExit(f"{len(issues)} inputs missing or invalid. Resolve and rerun.")
    print(len(names), "compressed files verified")
