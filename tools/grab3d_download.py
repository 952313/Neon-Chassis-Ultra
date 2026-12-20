"""Download thumbnails or full GLBs for selected Grab3D CC0 records."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import sys
import time
import urllib.request


WORK = Path(__file__).resolve().parents[1]
RESEARCH = WORK / "others" / "research" / "model-research"
META = RESEARCH / "grab3d-meta"


def download(url: str, destination: Path) -> str:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and destination.stat().st_size > 0:
        return f"SKIP {destination.name} ({destination.stat().st_size} bytes)"
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36",
            "Accept": "*/*",
        },
    )
    with urllib.request.urlopen(request, timeout=240) as response:
        expected = response.headers.get("Content-Length")
        chunks = []
        total = 0
        while True:
            chunk = response.read(65536)
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
        data = b"".join(chunks)
    if expected is not None and total != int(expected):
        raise IOError(f"incomplete read {total}/{expected}")
    destination.write_bytes(data)
    return f"SAVED {destination.name} ({len(data)} bytes)"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=["thumbs", "models"])
    parser.add_argument("slugs", nargs="+")
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    jobs = []
    for slug in args.slugs:
        record = META / f"{slug}.json"
        if not record.exists():
            print(f"MISSING_META {slug}", file=sys.stderr)
            continue
        import json

        data = json.loads(record.read_text(encoding="utf-8"))
        assert data["license"] == "CC0-1.0", f"{slug}: unexpected license {data['license']}"
        if args.kind == "thumbs":
            jobs.append((slug, data["media"]["thumbnail"], RESEARCH / "grab3d-previews" / f"{slug}.webp"))
        else:
            files = [
                item
                for item in data["files"]
                if item["format"] == "glb" and item["variant"] == "full"
            ]
            jobs.append((slug, files[0]["url"], RESEARCH / "grab3d-models" / f"{slug}.glb"))
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(download, url, path): slug for slug, url, path in jobs}
        for future in as_completed(futures):
            slug = futures[future]
            try:
                print(future.result(), flush=True)
            except Exception as exc:
                print(f"FAILED {slug}: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
