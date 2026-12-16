"""Generate two self-contained editions. Run with Python 3.10+."""
import argparse
from base64 import b64encode
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
PROJECT = "https://github.com/tryu-ai/same-total/"
SITE = "https://tryu-ai.github.io/same-total/tokens/assign/"
SOURCE = PROJECT + "blob/main/tokens/assign/"
BASE = "https://github.com/FinOps-Open-Cost-and-Usage-Spec/FOCUS_Spec/blob/"
SHA = "09d09ab07fbbb098eea09452222154c5d14eb407"
SPEC = BASE + SHA + "/specification/"
ARTICLE = "https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/tree/"
OTEL = "https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/"


def read(filename):
    return (ROOT / filename).read_text(encoding="utf-8").strip()


def inline(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")


def generate(zh):
    suffix = "zh/" if zh else ""
    ui = read("src/page.html").replace("@@workshop@@", read("src/workshop.html"))
    ui = re.sub(r"\{\{([^{}|]+)\|([^{}|]+)\}\}", lambda m: m.group(2 if zh else 1).strip(), ui)
    assert "{{" not in ui
    trace = json.loads(read("study/trace.json"))
    samples = {name: read("samples/" + file + ".csv") for name, file in [
        ("bill", "bill"), ("teams", "teams"), ("detail", "detail"),
        ("mixedBill", "mixed-bill"), ("mixedTeams", "mixed-teams")
    ]}
    script = "\n".join([
        read("src/ledger.js"), read("src/export.js"),
        "const replay = " + inline(trace) + ";",
        "const samples = " + inline(samples) + ";", read("src/ui.js"),
    ])
    assert "</script" not in script.lower()
    labels = (["只知总量", "+ 未命中输入", "+ 缓存读取", "+ 输出"] if zh
              else ["Total only", "+ Uncached", "+ Reads", "+ Output"])
    main = trace["prices_uro"][0]
    bars = "".join(
        f'<div class="metric"><span>{s}</span><span></span><b>{float(x):.2f}%</b></div>'
        for s, x in zip(labels, main["moved_pct"].values(), strict=True)
    )
    rows = "".join('<tr><th scope="row">' + x[5:10] + "</th>" + "".join(
        f"<td>{float(y):.2f}%</td>" for y in row) + "</tr>"
        for x, row in zip(trace["by_week"], main["weekly_pct"], strict=True))
    links = {
        "lang": "zh-Hans" if zh else "en", "csp": "sha256-" + b64encode(sha256(
            script.encode()).digest()).decode(), "url": SITE + suffix, "site": SITE,
        "other": "../index.html" if zh else "zh/index.html",
        "back": "https://tryu-ai.github.io/same-total/#" + ("zh" if zh else "en"),
        "switch": "https://tryu-ai.github.io/same-total/tokens/" + suffix,
        "source": SOURCE, "cover": "preview-zh.png" if zh else "preview.png",
        "csv": SPEC + "data/ai_model_billing/cached_tokens_via_csp_marketplace.csv",
        "principal": SPEC + "appendix/requester_attribution.md",
        "hf": ARTICLE + "f65ece8f88f53e3d4e86766b565b8bc3f79344b1",
        "repo": SOURCE + ("README.zh.md" if zh else "README.md"),
        "otel": OTEL + "gen-ai-token-metrics.md",
        "prices": "".join(f'<option value="{i}">{" / ".join(map(str, r["weights"]))}</option>'
                          for i, r in enumerate(trace["prices_uro"])),
        "rows": rows, "bars": bars, "css": read("src/site.css"), "script": script,
        "bill": escape(samples["bill"]), "teams": escape(samples["teams"]),
    }
    result = re.sub(r"@@([a-z]+)@@", lambda m: links[m.group(1)], ui)
    assert "@@" not in result
    return result + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for zn, dest in [(False, ROOT / "index.html"), (True, ROOT / "zh/index.html")]:
        value = generate(zn).encode()
        if args.check:
            if dest.read_bytes() != value:
                raise SystemExit("Rebuild the two pages")
        else:
            dest.parent.mkdir(exist_ok=True)
            dest.write_bytes(value)
        print(dest.relative_to(ROOT), len(value))
