"""Fetch individual Grab3D CC0 metadata records without the very large index."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import urllib.error
import urllib.request


ROOT = Path(__file__).resolve().parents[1] / "others" / "research" / "model-research" / "grab3d-meta"


def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    for slug in sys.argv[1:]:
        url = f"https://grab3d.com/api/v1/models/{slug}.json"
        try:
            request = urllib.request.Request(
                url, headers={"User-Agent": "Mozilla/5.0 NeonChassisAssetResearch/1.0"}
            )
            with urllib.request.urlopen(request, timeout=45) as response:
                data = json.load(response)
            (ROOT / f"{slug}.json").write_text(
                json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            model = data.get("model", data)
            name = model.get("name", {}).get("en", "?")
            files = model.get("files", [])
            glb = [
                (f.get("variant"), f.get("bytes"), f.get("url"))
                for f in files
                if f.get("format") == "glb"
            ]
            print(f"OK {slug} | {name} | {glb}")
        except urllib.error.HTTPError as exc:
            print(f"MISS {slug} | HTTP {exc.code}")
        except Exception as exc:  # keep querying the remaining candidates
            print(f"ERR  {slug} | {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    main()
