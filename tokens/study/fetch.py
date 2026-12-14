"""Fetch only the pinned public inputs to a separate directory with curl."""

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOCK = json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))


def verified(path, spec):
    size = spec["bytes"]
    if not path.is_file() or path.stat().st_size != size:
        return False
    git = "git" in spec
    digest = hashlib.sha1(f"blob {size}\0".encode()) if git else hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1048576), b""):
            digest.update(block)
    return digest.hexdigest() == spec["git" if git else "sha256"]


def sources():
    hf = LOCK["harvard"]
    gh = LOCK["alibaba"]
    for revision in (hf, gh):
        if not re.fullmatch("[0-9a-f]{40}", revision):
            raise ValueError("Bad revision")
    root = f"https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/resolve/{hf}/"
    for w in LOCK["weeks"]:
        week = w["week"]
        if not re.fullmatch(r"[0-9-]{10}_[0-9-]{10}", week):
            raise ValueError("Bad week")
        yield (
            week + ".json",
            {"git": w["manifestGit"], "bytes": w["manifestSize"]},
            root + f"release/{week}/manifest.json",
        )
        yield week + ".parquet", w, root + f"viewer/traces/{week}.parquet"
        yield (
            week + ".tables.json",
            {"git": w["tableGit"], "bytes": w["tableSize"]},
            root + f"release/{week}/processed/tables.json",
        )
    for t in LOCK["traces"]:
        name = t["trace"]
        if name not in ("traceA", "traceB", "thinking", "coder"):
            raise ValueError("Unknown trace")
        yield (
            name + ".jsonl",
            t,
            f"https://media.githubusercontent.com/media/alibaba-edu/qwen-bailian-usagetraces-anon/{gh}/qwen_{name}_blksz_16.jsonl",
        )


def check(folder):
    missing = [name for name, spec, _ in sources() if not verified(folder / name, spec)]
    if missing:
        raise ValueError(f"Invalid files: {missing}")


def get(folder):
    folder.mkdir(parents=True, exist_ok=True)
    failed = []
    for name, spec, url in sources():
        path = folder / name
        if verified(path, spec):
            continue
        if path.exists() or path.is_symlink():
            raise FileExistsError(path)
        with tempfile.TemporaryDirectory(dir=folder) as td:
            part = Path(td) / "data"
            cmd = [
                "curl",
                "--disable",
                "--fail",
                "--silent",
                "--show-error",
                "--location",
                "--proto",
                "=https",
                "--proto-redir",
                "=https",
                "--retry",
                "2",
                "--connect-timeout",
                "20",
                "--max-time",
                "280",
                "--max-filesize",
                str(spec["bytes"]),
                "-o",
                str(part),
                url,
            ]
            if subprocess.run(cmd, check=False).returncode or not verified(part, spec):
                print("Failed", name, flush=True)
                failed.append(name)
                continue
            part.rename(path)
            print("Verified", name, flush=True)
    if failed:
        raise RuntimeError(f"Some downloads failed: {failed}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    get(args.folder)
    check(args.folder)
