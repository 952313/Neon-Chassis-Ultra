"""Small urllib downloader used for documenting/reproducing model downloads."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import ssl
import urllib.request


def fetch(
    url: str, output: Path, timeout: int = 90, referer: str | None = None, insecure: bool = False
) -> None:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 Chrome/131.0 Safari/537.36"
            ),
            "Accept": "*/*",
            **({"Referer": referer} if referer else {}),
        },
    )
    context = ssl._create_unverified_context() if insecure else None
    with urllib.request.urlopen(request, timeout=timeout, context=context) as response:
        data = response.read()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(data)
    print(
        f"{output} | {len(data)} bytes | sha256={hashlib.sha256(data).hexdigest()} | {url}"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("output", type=Path)
    parser.add_argument("--referer")
    parser.add_argument("--insecure", action="store_true")
    args = parser.parse_args()
    fetch(args.url, args.output, referer=args.referer, insecure=args.insecure)


if __name__ == "__main__":
    main()
