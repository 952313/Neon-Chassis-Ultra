"""Extract named/remapped Loom jars from the original project snapshot.

The user's disabled project archive is the original zip snapshot, not a mod.
Only its build caches are read; compiled runtime artifacts never come from it.
"""

from __future__ import annotations

from pathlib import Path
import shutil
import sys
import zipfile


WORK = Path(__file__).resolve().parents[1]
ARCHIVE = Path(r"C:\Users\19901\AppData\Roaming\.minecraft\mods\neonchassis-1.20.1.jar.disabled")
TARGET = WORK / ".build-libs"


def main() -> None:
    if not ARCHIVE.is_file() or ARCHIVE.stat().st_size < 30_000_000:
        raise SystemExit("Original project snapshot is not available")
    if TARGET.exists():
        shutil.rmtree(TARGET)
    remapped = TARGET / "remapped"
    remapped.mkdir(parents=True)
    with zipfile.ZipFile(ARCHIVE) as z:
        # Validate the snapshot before trusting cached jars.
        names = set(z.namelist())
        for required in ("mod/src/main/java/dev/neonchassis/PartItem.java", "mod/build/libs/neonchassis-1.0.1.jar"):
            assert required in names
        mc = next(
            n
            for n in names
            if "/loom-cache/minecraftMaven/" in n
            and n.endswith(".jar")
            and "minecraft-merged-" in n
            and not n.endswith("-sources.jar")
        )
        (TARGET / "minecraft-named.jar").write_bytes(z.read(mc))
        count = 0
        total = 0
        for name in z.namelist():
            if "/loom-cache/remapped_mods/" not in name or not name.endswith(".jar"):
                continue
            # Runtime jars are small; avoid extracting duplicate sources.
            if name.endswith("-sources.jar"):
                continue
            base = Path(name).name
            data = z.read(name)
            (remapped / base).write_bytes(data)
            count += 1
            total += len(data)
        print(f"EXTRACTED remapped_jars={count} bytes={total} minecraft={mc}")
        # Check for a JetBrains annotations jar among the project Gradle cache.
        annotations = [n for n in names if "/caches/modules-2/files-2.1/org.jetbrains/annotations/" in n and n.endswith(".jar")]
        for name in annotations:
            (remapped / Path(name).name).write_bytes(z.read(name))
            print("ANNOTATIONS", Path(name).name)


if __name__ == "__main__":
    main()
