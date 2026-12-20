"""Build the distributable JAR from javac output and current resources.

The original 1.0.1 binary supplies the manifest and baseline structure; all compiled classes are
replaced with the locally compiled classes for the current mod_version. Resources come from
src/main/resources and fabric.mod.json is taken from the current source tree.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import zipfile


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "build" / "libs" / "neonchassis-1.0.1.jar"
RESOURCES = ROOT / "src" / "main" / "resources"
DIST = ROOT / "dist"


def read_version() -> str:
    for line in (ROOT / "gradle.properties").read_text(encoding="utf-8").splitlines():
        if line.startswith("mod_version="):
            return line.split("=", 1)[1].strip()
    raise SystemExit("mod_version is missing from gradle.properties")


VERSION = read_version()
CLASSES_JAR = ROOT / "build" / "classes" / f"neonchassis-{VERSION}-intermediary.jar"
OUTPUT = DIST / f"neonchassis-1.20.1-{VERSION}.jar"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    if not BASE.is_file():
        raise SystemExit(f"Missing original built JAR: {BASE}")
    DIST.mkdir(parents=True, exist_ok=True)
    if OUTPUT.exists():
        OUTPUT.unlink()  # our own previous dist output; source JARs are never touched
    with zipfile.ZipFile(BASE, "r") as source:
        metadata = json.loads((RESOURCES / "fabric.mod.json").read_text(encoding="utf-8"))
        assert metadata["id"] == "neonchassis" and metadata["name"] == "Neon Chassis Ultra"
        metadata["version"] = VERSION
        metadata_bytes = (json.dumps(metadata, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        manifest = source.read("META-INF/MANIFEST.MF")
        source_infos = source.infolist()
        with zipfile.ZipFile(CLASSES_JAR) as compiled_zip:
            compiled_files = {
                name: compiled_zip.read(name)
                for name in compiled_zip.namelist()
                if name.endswith(".class")
            }
        original_class_names = {info.filename for info in source_infos if info.filename.endswith(".class")}
        assert original_class_names <= set(compiled_files), "compiled output misses original classes"
        with zipfile.ZipFile(OUTPUT, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as target:
            # Manifest first, as recommended for executable JARs.
            target.writestr("META-INF/MANIFEST.MF", manifest)
            for info in source_infos:
                name = info.filename
                if name == "META-INF/MANIFEST.MF" or name.endswith("/"):
                    continue
                if name.startswith("assets/neonchassis/") or name == "fabric.mod.json":
                    continue
                if name.endswith(".class"):
                    target.writestr(name, compiled_files[name])
                else:
                    target.writestr(name, source.read(name))
            for name in sorted(set(compiled_files) - original_class_names):
                target.writestr(name, compiled_files[name])
            target.writestr("fabric.mod.json", metadata_bytes)
            target.writestr("LICENSE", (ROOT / "LICENSE").read_bytes())
            for path in sorted((RESOURCES / "assets" / "neonchassis").rglob("*")):
                if path.is_file():
                    name = path.relative_to(RESOURCES).as_posix()
                    target.writestr(name, path.read_bytes())
    with zipfile.ZipFile(OUTPUT, "r") as result:
        assert result.testzip() is None
        compiled_after = {name: sha(result.read(name)) for name in result.namelist() if name.endswith(".class")}
        compiled_expected = {name: sha(data) for name, data in compiled_files.items()}
        assert compiled_after == compiled_expected and len(compiled_after) == len(compiled_files)
        embedded = json.loads(result.read("fabric.mod.json"))
        assert embedded["version"] == VERSION
        source_files = {
            p.relative_to(RESOURCES).as_posix(): p
            for p in (RESOURCES / "assets" / "neonchassis").rglob("*")
            if p.is_file()
        }
        jar_assets = {n: result.getinfo(n) for n in result.namelist() if n.startswith("assets/neonchassis/")}
        assert set(jar_assets) == set(source_files), f"asset key mismatch: {set(jar_assets) ^ set(source_files)}"
        for name, path in source_files.items():
            assert sha(result.read(name)) == sha(path.read_bytes()), f"asset hash mismatch: {name}"
        extras = [n for n in result.namelist() if n.startswith("assets/neonchassis/") and not n.endswith((".json", ".png", ".txt"))]
        assert not extras, f"unexpected model formats in runtime JAR: {extras}"
        types = {}
        for name in jar_assets:
            ext = Path(name).suffix.lower()
            types[ext] = types.get(ext, 0) + 1
        print(f"PACKAGED {OUTPUT}")
        print(f"  size: {OUTPUT.stat().st_size} bytes")
        print(f"  sha256: {sha(OUTPUT.read_bytes())}")
        print(f"  entries: {len(result.namelist())}; freshly compiled classes: {len(compiled_after)}")
        print(f"  embedded version: {embedded['version']}; mod id: {embedded['id']}")
        print(f"  resource file types: {types}")
        print(f"  replaced resource files verified against source: {len(source_files)}")


if __name__ == "__main__":
    main()
