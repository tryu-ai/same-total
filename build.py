"""Build one self-contained local page, or check the published copy."""

import argparse
import base64
import hashlib
import json
from pathlib import Path
from study import load_totals

ROOT = Path(__file__).resolve().parent


def read(file):
    return (ROOT / file).read_text(encoding="utf-8")


def make():
    files = ["example-a.csv", "example-b.csv", "counts.csv"]
    payload = {"data": load_totals(), "csv": [read(f) for f in files]}
    js = (
        read("core.js")
        + "\n;(()=>{\nconst inputs="
        + json.dumps(payload, separators=(",", ":"))
        + ";\n"
        + read("app.js")
        + "\n})();"
    )
    if "</script" in js.lower():
        raise ValueError("embedded end tag")
    code = base64.b64encode(hashlib.sha256(js.encode()).digest()).decode()
    return (
        read("page.html")
        .replace("::STYLE::", read("style.css"))
        .replace("::HASH::", code)
        .replace("::JS::", js)
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    html = make()
    if p.parse_args().check:
        if read("index.html") != html:
            p.exit(1, "Page is stale\n")
        print("Self-contained page matches.")
    else:
        (ROOT / "index.html").write_text(html, encoding="utf-8", newline="\n")
