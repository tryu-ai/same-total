"""Reduce two authorized, comma-delimited, UTF-8 exports to paired local aliases.

Run as a separate offline step. File order is retained, aliases are stable only
within this pair. Aliases are not anonymization. Outputs still contain amounts.
"""

import argparse
import csv
from pathlib import Path
import re
from tempfile import TemporaryDirectory

COLS = ("automatic_payout_id", "balance_transaction_id", "currency", "net")
IDENT = re.compile("[a-zA-Z0-9][a-zA-Z0-9_-]{0,95}")
CUR = re.compile("[A-Za-z]{3}")
AMOUNT = re.compile("-?[0-9]{1,18}(?:[.][0-9]{1,8})?")
MAX_ROWS = 100_000


class FormatError(Exception):
    pass


def export(path, out, side, maps):
    if not path.is_file() or path.stat().st_size > 128 * 1024**2:
        raise FormatError(f"{side} file type or size")
    with (
        path.open(encoding="utf-8-sig", newline="") as stream,
        out.open("x", encoding="utf-8", newline="") as dest,
    ):
        reader = csv.reader(stream, strict=True)
        writer = csv.writer(dest, lineterminator="\n")
        header = next(reader, [])
        if (
            not header
            or not set(COLS).issubset(header)
            or len(header) != len(set(header))
            or "" in header
        ):
            raise FormatError(f"{side} missing or repeated headers")
        pos = [header.index(c) for c in COLS]
        writer.writerow(COLS)
        count = 0
        for count, row in enumerate(reader, 1):
            if count > MAX_ROWS or len(row) != len(header):
                raise FormatError(f"{side} record {count} malformed or over limit")
            record = [row[i] for i in pos]
            if not all(
                rx.fullmatch(v) for rx, v in zip((IDENT, IDENT, CUR, AMOUNT), record)
            ):
                raise FormatError(f"{side} record {count} unsupported")
            for j, prefix in enumerate(("P", "T")):
                record[j] = maps[j].setdefault(
                    record[j], prefix + str(len(maps[j]) + 1)
                )
            writer.writerow(record)
        if not count:
            raise FormatError(f"{side} empty")


def project(a, b, destination):
    if destination.exists() or destination.is_symlink():
        raise FormatError("Choose a new folder")
    maps = ({}, {})
    with TemporaryDirectory(dir=destination.parent) as temp:
        for path, side in [(a, "A"), (b, "B")]:
            out = Path(temp) / (side + ".csv")
            export(path, out, side, maps)
        destination.mkdir(mode=0o700)
        for name in ["A.csv", "B.csv"]:
            with (destination / name).open("xb") as dest:
                dest.write((Path(temp) / name).read_bytes())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("a", "b", "new_folder"):
        p.add_argument(k, type=Path)
    args = p.parse_args()
    try:
        project(args.a, args.b, args.new_folder)
    except FormatError as e:
        p.exit(2, str(e) + "\n")
    except (csv.Error, UnicodeError, OSError):
        p.exit(2, "Read or write failed. Check UTF-8 CSV and folder permissions.\n")
    print("Created A.csv and B.csv. Keep both local.")
