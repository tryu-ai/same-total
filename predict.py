"""Run frozen link rules with only operational tables. Does not read labels or truth rows."""

from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import time
import duckdb
from common import (
    D,
    BUCKETS,
    INPUTS,
    check,
    digest,
    record,
    save,
    session,
    settings,
    shard,
    sqlpath,
    view,
    srcs,
)


def run(files, which, sql, folder, dst):
    with session(folder, 7) as db:
        for name, paths in files.items():
            view(db, "read_" + name, paths)
        begin = time.monotonic()
        db.execute(sql)
        meta = Counter()
        if which == "ledger":
            checks = """SELECT (SELECT count(*) FROM a) AS input_ledger,
            (SELECT count(*) FROM read_lines) AS input_lines,
            (SELECT count(*) FROM read_payouts) AS input_batches,
            (SELECT count(*) FROM good) AS verified_headers,
            (SELECT count(*) FROM repeated) AS repeated_refs,
            (SELECT count(*) FROM repeated WHERE can_recover) AS verified_repeats,
            (SELECT count(*) FROM strong WHERE rescued) AS rescued_ledger,
            (SELECT count(*) FROM weak) AS extra_ledger"""
        else:
            checks = """SELECT (SELECT count(*) FROM read_bank) AS input_statements,
               (SELECT count(*) FROM read_payouts) AS input_payouts,
               (SELECT count(*) FROM anchors) AS anchored,
               (SELECT count(*) FROM remaining) AS residuals"""
        meta.update(record(db, checks)[0])
        meta["edges"] = db.execute("SELECT count(*) FROM edges").fetchone()[0]
        tmp = dst.with_suffix(".tmp")
        db.execute(f"COPY edges TO {sqlpath(tmp)} (FORMAT PARQUET, COMPRESSION ZSTD)")
        tmp.replace(dst)
        return dict(
            meta=dict(meta),
            elapsed=round(time.monotonic() - begin, 3),
            sha256=digest(dst),
        )


def predict(src, folder, pilot, parts):
    bucket_count = parts or BUCKETS[src.name]
    paths, rows = srcs(src, INPUTS.values())
    cfg = dict(
        tier=src.name,
        parts=bucket_count,
        pilot=pilot,
        duckdb=duckdb.__version__,
        freeze=digest(D / "freeze.sha256"),
    )
    log = folder / "predictions.json"
    if log.exists():
        info = json.loads(log.read_text())
        check(
            info["config"] == cfg, "Use a fresh work folder after configuration changes"
        )
    else:
        info = dict(config=cfg, files={})

    def current(fn):
        if fn in info["files"]:
            if info["files"][fn]["sha256"] is None:
                return True
            check(
                (folder / fn).is_file()
                and digest(folder / fn) == info["files"][fn]["sha256"],
                fn,
            )
            return True
        return False

    def write(which, sub, fn, script):
        if current(fn):
            return
        res = run(sub, which, script.read_text(), folder, folder / fn)
        info["files"][fn] = res
        save(log, info)
        print(fn, res["meta"]["edges"], res["elapsed"], "s", flush=True)

    write(
        "bank",
        {k: paths[INPUTS[k]] for k in ["bank", "payouts"]},
        "bank.parquet",
        D / "bank.sql",
    )
    sql = (D / "pilot" if pilot else D) / "ledger.sql"
    names = ["ledger-%03d.parquet" % i for i in range(bucket_count)]
    needed = [i for i, k in enumerate(names) if not current(k)]
    if needed:
        inputs = {k: paths[INPUTS[k]] for k in ["ledger", "lines", "payouts"]}
        with TemporaryDirectory(dir=folder) as tmp:
            print("Partitioning by processor and entity", flush=True)
            groups = shard(inputs, Path(tmp), bucket_count, "hash(processor,entity_id)")
            for i in needed:
                if not any(groups[i].values()):
                    info["files"][names[i]] = dict(meta={}, elapsed=0, sha256=None)
                    continue
                write("ledger", groups[i], names[i], sql)
    total = Counter()
    for r in info["files"].values():
        total.update(r["meta"])
    for k, v in [
        ("ledger", "ledger"),
        ("lines", "settlement_lines"),
        ("statements", "bank_statements"),
        ("payouts", "payouts"),
        ("batches", "payouts"),
    ]:
        check(total["input_" + k] == rows[v], k)
    check(len(info["files"]) == bucket_count + 1, "Number of partitions")
    info["counts"] = dict(total)
    save(log, info)
    print(src.name, dict(total), flush=True)


if __name__ == "__main__":
    predict(*settings(__doc__))
