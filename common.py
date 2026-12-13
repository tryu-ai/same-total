"""Shared offline safeguards and partitioning for RecBench v0.1.0."""

from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import contextmanager
import argparse
import json
import duckdb
from fetch import MANIFEST, digest

D = Path(__file__).resolve().parent
RULES = {
    "ledger": {
        1: "raw",
        2: "unique",
        4: "eager",
        8: "hold",
        16: "batch",
        32: "residual",
    },
    "bank": {1: "amount", 2: "unique", 4: "reference", 8: "anchored"},
}
INPUTS = {
    "ledger": "ledger",
    "lines": "settlement_lines",
    "payouts": "payouts",
    "bank": "bank_statements",
}
BUCKETS = {"small": 1, "medium": 16, "large": 96}


def check(condition, msg):
    if not condition:
        raise ValueError(msg)


def sha_list(path):
    for line in path.read_text().splitlines():
        h, p = line.split("  ", 1)
        check(digest(D / p) == h, "Frozen file differs " + p)


def save(path, obj):
    temp = path.with_suffix(".partial")
    temp.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n")
    temp.replace(path)


def srcs(src, tables):
    root = src / "manifest.json"
    check(digest(root) == MANIFEST[src.name], "Manifest mismatch")
    obj = json.loads(root.read_text())
    result = {}
    for name in tables:
        chosen = [x for x in obj["files"] if x["path"].startswith(name + "/")]
        check(
            chosen and sum(x["rows"] for x in chosen) == obj["row_counts"][name], name
        )
        result[name] = []
        for rec in chosen:
            item = src / rec["path"]
            check(digest(item) == rec["sha256"], "Source mismatch " + rec["path"])
            result[name].append(str(item))
    return result, obj["row_counts"]


def sqlpath(path):
    return "'" + str(path).replace("'", "''") + "'"


@contextmanager
def session(folder, gb=5):
    with TemporaryDirectory(dir=folder) as temp:
        db = duckdb.connect(
            config={
                "threads": 4,
                "memory_limit": str(gb) + "GB",
                "temp_directory": temp,
            }
        )
        try:
            db.execute(
                "SET timezone='UTC'; SET preserve_insertion_order=false; SET max_temp_directory_size='15GB'; SET enable_progress_bar=false"
            )
            yield db
        finally:
            db.close()


def record(db, sql):
    cursor = db.execute(sql)
    names = [v[0] for v in cursor.description]
    return [dict(zip(names, values)) for values in cursor.fetchall()]


def shard(source, tmp, n, formula, projection=None):
    """Partitions never enter the matching rule. Used solely to bound peak memory."""
    if n == 1 and projection is None:
        return {0: source}
    jobs = {i: {} for i in range(n)}
    with session(tmp) as db:
        tuning = ""
        if n > 32:
            # Keep the many concurrent Parquet writers small on a personal machine.
            db.execute("SET threads=2; SET partitioned_write_flush_threshold=65536")
            db.execute(f"SET partitioned_write_max_open_files={n}")
            tuning = ", ROW_GROUP_SIZE 16384"
        else:
            db.execute("SET partitioned_write_max_open_files=32")
        for k, paths in source.items():
            view = "chunk_" + k
            db.read_parquet(paths).create_view(view)
            out = tmp / k
            cols = projection[k] if projection else "*"
            db.execute(
                f"COPY (SELECT *, ({formula})%{n} AS bucket FROM (SELECT {cols} FROM {view})) TO {sqlpath(out)} (FORMAT PARQUET, PARTITION_BY(bucket), COMPRESSION ZSTD{tuning})"
            )
            parts = defaultdict(list)
            for p in sorted(out.glob("bucket=*/*.parquet")):
                parts[int(p.parent.name.split("=")[1])].append(str(p))
            for i in range(n):
                jobs[i][k] = parts[i]
    return jobs


def view(db, name, files):
    check(bool(files), "Empty required table " + name)
    db.read_parquet(files, hive_partitioning=False).create_view(name)


def settings(desc):
    parser = argparse.ArgumentParser(description=desc)
    parser.add_argument("cache", type=Path)
    parser.add_argument("tier", choices=MANIFEST)
    parser.add_argument(
        "work",
        type=Path,
        help="Separate temporary/output folder outside the repository",
    )
    parser.add_argument(
        "--pilot", action="store_true", help="Reproduce the earlier small-only rules"
    )
    parser.add_argument(
        "--parts", type=int, help="Override the number of memory partitions"
    )
    a = parser.parse_args()
    check(not a.pilot or a.tier == "small", "Pilot is for small only")
    if a.parts is not None:
        check(1 <= a.parts <= 200, "parts must be 1..200")
    sha_list(D / "freeze.sha256")
    if a.pilot:
        sha_list(D / "pilot" / "files.sha256")
    folder = a.work.resolve() / (a.tier + ("-pilot" if a.pilot else ""))
    src = a.cache.resolve() / a.tier
    check(
        not folder.is_relative_to(D)
        and not folder.is_relative_to(src)
        and not src.is_relative_to(folder),
        "Separate outputs and raw source",
    )
    folder.mkdir(exist_ok=True, parents=True)
    return src, folder, a.pilot, a.parts
