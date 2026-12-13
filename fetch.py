"""Fetch selected public RecBench tables from one revision, verifying publisher hashes."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
import time

REV = "8cf65de21434a480cb3a499e3c39246c9e8b744a"
ROOT = "https://huggingface.co/datasets/end-close/recbench/resolve/" + REV + "/"
MANIFEST = {
    "small": "aa003554ae4f40e10f910907c075626587f4e5a2cb68b324cd18a0819d815506",
    "medium": "19318eecf5bf39dc303bf9df8ffea6b703e47a421dfeedc00b85bf7f0c80c107",
    "large": "24699ba3432164cacbca435481f0936e0aca98686c132cd6339bcbfde765c1c3",
}
INPUTS = ["ledger", "settlement_lines", "payouts", "bank_statements"]
LABELS = [
    "truth_ledger_processor",
    "truth_payout_bank",
    "truth_line_payout",
    "labels_ledger",
    "labels_processor",
    "labels_payout",
    "labels_bank",
]


def digest(f):
    with f.open("rb") as stream:
        h = hashlib.sha256()
        for part in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(part)
    return h.hexdigest()


def ensure(src, name, sha):
    dest = src / name
    if not dest.resolve().is_relative_to(src.resolve()):
        raise ValueError(name)
    dest.parent.mkdir(exist_ok=True, parents=True)
    if dest.exists():
        if digest(dest) != sha:
            raise ValueError("Mismatch " + name)
        return dest
    url = ROOT + src.name + "/" + name
    with TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "blob"
        args = [
            "curl",
            "--silent",
            "--show-error",
            "--fail",
            "--location",
            "--proto",
            "=https",
            "--proto-redir",
            "=https",
            "--retry",
            "2",
            "--max-time",
            "300",
            "--max-filesize",
            "650000000",
            url,
            "--output",
            str(stage),
        ]
        p = subprocess.run(args, capture_output=True, timeout=980)
        if p.returncode:
            raise ValueError("Download failed (curl status %d) " % p.returncode + name)
        if digest(stage) != sha:
            raise ValueError("Hash mismatch " + name)
        stage.replace(dest)
        print(src.name, name, dest.stat().st_size, "bytes", flush=True)
        time.sleep(0.45)
        return dest


def acquire(cache, tier, tables):
    src = cache / tier
    if src.resolve().is_relative_to(Path(__file__).resolve().parent):
        raise ValueError("Choose a separate cache")
    m = json.loads(ensure(src, "manifest.json", MANIFEST[tier]).read_text())
    if m["generator_version"] != "0.1.0" or m["tier"] != tier:
        raise ValueError("Manifest version")
    jobs = []
    for table in sorted(set(tables)):
        if table not in INPUTS + LABELS:
            raise ValueError("Table")
        docs = [x for x in m["files"] if x["path"].startswith(table + "/")]
        if not docs or sum(x["rows"] for x in docs) != m["row_counts"][table]:
            raise ValueError(table)
        for x in docs:
            if not re.fullmatch(r"[a-z_]+/part-\d{4}\.parquet", x["path"]):
                raise ValueError(table)
            jobs.append((src, x["path"], x["sha256"]))
    with ThreadPoolExecutor(max_workers=2) as ex:
        files = list(ex.map(lambda job: ensure(*job), jobs))
    print(
        tier,
        len(files),
        "files verified",
        sum(p.stat().st_size for p in files),
        "bytes",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path)
    p.add_argument("tier", choices=MANIFEST)
    p.add_argument("table", nargs="+", choices=INPUTS + LABELS)
    a = p.parse_args()
    acquire(a.cache.resolve(), a.tier, a.table)
