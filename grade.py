"""Offline scoring of frozen predictions. Never writes to the operational tables."""

from pathlib import Path
from tempfile import TemporaryDirectory
from collections import Counter, defaultdict
import json
from common import (
    check,
    digest,
    settings,
    record,
    save,
    session,
    shard,
    srcs,
    view,
    BUCKETS,
    D,
    RULES,
)

COLS = {
    "ledger": {
        "obs": ("ledger", "txn_id AS aid"),
        "truth": ("truth_ledger_processor", "txn_id AS aid,line_id AS bid"),
        "tag": (
            "labels_ledger",
            "txn_id AS aid,match_type AS category,is_matchable AS eligible",
        ),
    },
    "bank": {
        "obs": ("payouts", "payout_id AS aid"),
        "truth": ("truth_payout_bank", "payout_id AS aid,stmt_line_id AS bid"),
        "tag": (
            "labels_payout",
            "payout_id AS aid,level AS category,is_matchable AS eligible",
        ),
    },
}
TOTAL = "ALL"


def scalar(db, q):
    return db.execute(q).fetchone()[0]


def grade_part(files, task, folder):
    with session(folder) as db:
        for k, v in files.items():
            view(db, "v_" + k, v)
        for name in ["obs", "tag"]:
            check(
                scalar(db, f"SELECT count(*)=count(DISTINCT aid) FROM v_{name}"), name
            )
        for name in ["truth", "pred"]:
            check(
                scalar(db, f"SELECT count(*)=count(DISTINCT bid) FROM v_{name}")
                if name == "truth"
                else scalar(
                    db, f"SELECT count(*)=count(DISTINCT (aid,bid)) FROM v_{name}"
                ),
                name,
            )
        check(
            scalar(db, "SELECT count(*) FROM v_obs ANTI JOIN v_tag USING(aid)") == 0,
            "labels missing",
        )
        check(
            scalar(db, "SELECT count(*) FROM v_pred ANTI JOIN v_obs USING(aid)") == 0,
            "prediction outside scope",
        )
        db.execute(
            "CREATE TEMP TABLE cases AS SELECT * FROM v_obs JOIN v_tag USING(aid)"
        )
        db.execute(
            "CREATE TEMP TABLE hits AS SELECT * FROM v_truth SEMI JOIN v_obs USING(aid)"
        )
        labels = scalar(db, "SELECT count(*) FROM cases")
        predicted = scalar(db, "SELECT count(*) FROM v_pred")
        included = scalar(db, "SELECT count(*) FROM hits")
        omissions = scalar(db, "SELECT count(*) FROM v_truth") - included
        check(task == "bank" or omissions == 0, "missing ledger")
        extras = scalar(db, "SELECT count(*) FROM v_tag") - labels
        check(task == "bank" or not extras, "extra ledger")
        flags = list(RULES[task])
        methods = RULES[task]
        summ = []
        for bit in flags:
            summ.extend(
                [
                    f"count_if((mask & {bit})>0) AS p{bit}",
                    f"count_if((mask & {bit})>0 AND matched) AS h{bit}",
                ]
            )
        db.execute(
            """
          CREATE TEMP TABLE evaluated AS
          WITH joined AS (
              SELECT coalesce(x.aid,y.aid) AS aid,coalesce(x.mask,0) AS mask, y.bid IS NOT NULL AS matched
              FROM v_pred x FULL JOIN hits y USING(aid,bid)
          ), grouped AS (
              SELECT aid,count_if(matched) AS truth_n,"""
            + ",".join(summ)
            + """ FROM joined GROUP BY aid
          )
          SELECT * FROM cases LEFT JOIN grouped USING(aid)
        """
        )
        check(scalar(db, "SELECT count(*) FROM evaluated") == labels, "missing cases")
        check(
            scalar(
                db,
                "SELECT count(*) FROM evaluated WHERE eligible AND coalesce(truth_n,0)=0",
            )
            == 0,
            "matchable without truth",
        )
        check(
            scalar(
                db,
                "SELECT count(*) FROM evaluated WHERE category IS NULL OR eligible IS NULL",
            )
            == 0,
            "missing category",
        )
        rows = []
        for bit in flags:
            rows += record(
                db,
                f"""
            WITH per_case AS (
             SELECT category,eligible,coalesce(truth_n,0) nt,coalesce(p{bit},0) np,coalesce(h{bit},0) nh,
               IF(eligible,coalesce(h{bit},0),0) supported
             FROM evaluated
            )
            SELECT '{methods[bit]}' AS method,category,eligible,
             count(*) AS n,sum(nt) AS published_links,sum(if(eligible,nt,0)) AS eligible_links,
             sum(np) AS proposed_links,sum(np-nh) AS false_links,sum(np-supported) AS unsupported_links,
             sum(supported) AS supported_links,
             count_if(np>0) AS covered,
             count_if(np>0 AND np=nt AND np=supported) AS complete,
             count_if(np>0 AND np<nt AND np=supported) AS incomplete,
             count_if(np>supported) AS wrong_groups,
             count_if(np=0) AS held,
             count_if(np=0 AND NOT eligible) AS held_unmatchable,
             count_if(np=0 AND eligible) AS held_matchable
            FROM per_case GROUP BY category,eligible""",
            )
        details = dict(
            cases=labels,
            predicted_distinct_edges=predicted,
            observed_truth=included,
            omitted_truth=omissions,
            omitted_labels=extras,
        )
        return rows, details


def validate(c, totals):
    check(c["n"] == totals["cases"], "cases")
    check(c["published_links"] == totals["observed_truth"], "truth")
    check(c["covered"] + c["held"] == c["n"], "partition")
    check(
        c["complete"] + c["incomplete"] + c["wrong_groups"] == c["covered"], "predicted"
    )
    check(c["supported_links"] + c["unsupported_links"] == c["proposed_links"], "pairs")
    check(c["false_links"] <= c["unsupported_links"], "errors")
    check(c["held"] == c["held_unmatchable"] + c["held_matchable"], "queue")


def report(task, paths, metadata, folder, n):
    tables = COLS[task]
    source = {k: paths[table] for k, (table, _) in tables.items()}
    projection = {k: v for k, (_, v) in tables.items()}
    source["pred"] = [
        str(folder / path)
        for path, item in sorted(metadata["files"].items())
        if path.startswith(task) and item["sha256"]
    ]
    projection["pred"] = "aid,bid,mask"
    aggregated = defaultdict(Counter)
    totals = Counter()
    with TemporaryDirectory(dir=folder) as tmp:
        jobs = shard(source, Path(tmp), n, "hash(aid)", projection)
        for index in range(n):
            rows, counts = grade_part(jobs[index], task, folder)
            totals.update(counts)
            for row in rows:
                method, category, eligible = (
                    row.pop("method"),
                    row.pop("category"),
                    row.pop("eligible"),
                )
                aggregated[method, category, eligible].update(row)
                aggregated[method, TOTAL, True].update(row)
            if (index + 1) % 8 == 0:
                print("Scored", task, index + 1, "/", n, flush=True)
    per_method = {}
    by_class = []
    for (m, c, e), values in sorted(aggregated.items()):
        if c == TOTAL:
            validate(values, totals)
            per_method[m] = dict(values)
            print(
                m,
                values["proposed_links"],
                values["unsupported_links"],
                values["covered"],
                values["complete"],
                values["incomplete"],
                values["wrong_groups"],
                values["held"],
                flush=True,
            )
        else:
            by_class.append(dict(method=m, category=c, eligible=e, **values))
    return dict(totals=dict(totals), methods=per_method, by_class=by_class)


def grade(src, folder, pilot, parts):
    metadata = json.loads((folder / "predictions.json").read_text())
    cfg = metadata["config"]
    check(
        cfg["tier"] == src.name
        and cfg["pilot"] == pilot
        and cfg["freeze"] == digest(D / "freeze.sha256"),
        "prediction configuration",
    )
    check(
        "counts" in metadata and len(metadata["files"]) == 1 + cfg["parts"],
        "incomplete run",
    )
    for name, v in metadata["files"].items():
        p = folder / name
        check(
            p.resolve().is_relative_to(folder)
            and (not v["sha256"] or digest(p) == v["sha256"]),
            name,
        )
    tables = [x[0] for k in COLS.values() for x in k.values()]
    paths, rows = srcs(src, tables)
    res = {"tier": src.name, "pilot": pilot, "predictions": metadata["counts"]}
    print(
        "Method, proposed edges, unsupported, proposed groups, fully correct, partial, wrong, held"
    )
    for task in ["bank", "ledger"]:
        n = 1 if task == "bank" else parts or BUCKETS[src.name]
        print(task, flush=True)
        xs = report(task, paths, metadata, folder, n)
        totals = xs["totals"]
        check(rows[COLS[task]["obs"][0]] == totals["cases"], "all cases")
        check(
            rows[COLS[task]["truth"][0]]
            == totals["observed_truth"] + totals["omitted_truth"],
            "all truth",
        )
        res[task] = xs
    check(
        sum(res[k]["totals"]["predicted_distinct_edges"] for k in COLS)
        == res["predictions"]["edges"],
        "all proposals",
    )
    save(folder / "report.json", res)


if __name__ == "__main__":
    grade(*settings(__doc__))
