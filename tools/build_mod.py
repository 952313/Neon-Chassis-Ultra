"""Compile the current mod_version, remap to intermediary, and package the release JAR.

This is the offline pipeline that matches the existing 1.x-Ultra artifacts:
  javac --release 17  ->  TinyRemapper (named -> intermediary)  ->  package_jar.py

It reads the version from gradle.properties. Local build inputs live under
.build-libs/ (ignored by Git):
  minecraft-named.jar, annotations-*.jar, remapped/*.jar   (existing project toolchain)
  compile-libs/*.jar  (Minecraft's non-native Java libraries, e.g. joml/DFU/brigadier/netty)
  remapper/*.jar      (ASM 9.x runtime needed by TinyRemapper)
  tiny-remapper.jar, mapping-io-*.jar, yarn-mappings.tiny (existing project toolchain)
"""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile


ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / ".build-libs"
BUILD = ROOT / "build"


def read_version() -> str:
    for line in (ROOT / "gradle.properties").read_text(encoding="utf-8").splitlines():
        if line.startswith("mod_version="):
            return line.split("=", 1)[1].strip()
    raise SystemExit("mod_version is missing from gradle.properties")


def find_tool(name: str) -> str:
    home = os.environ.get("JAVA_HOME")
    if home:
        candidate = Path(home) / "bin" / (name + (".exe" if os.name == "nt" else ""))
        if candidate.is_file():
            return str(candidate)
    found = shutil.which(name)
    if not found:
        raise SystemExit(f"Missing JDK tool: {name}")
    return found


def run(cmd: list[str], what: str) -> None:
    print(f"[build] {what}", flush=True)
    result = subprocess.run(cmd, cwd=ROOT)
    if result.returncode:
        raise SystemExit(f"{what} failed with exit code {result.returncode}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    version = read_version()
    named_out = BUILD / "classes" / "java" / f"main-{version}"
    named_jar = BUILD / "classes" / f"neonchassis-{version}-named.jar"
    intermediary_jar = BUILD / "classes" / f"neonchassis-{version}-intermediary.jar"

    compile_jars = [LIB / "minecraft-named.jar", LIB / "annotations-24.0.0.jar"]
    compile_jars += sorted((LIB / "remapped").glob("*.jar"))
    extra_dir = LIB / "compile-libs"
    compile_jars += sorted(extra_dir.glob("*.jar"))
    missing = [p for p in compile_jars[:2] if not p.is_file()]
    if not extra_dir.is_dir() or not any(extra_dir.glob("*.jar")):
        missing.append(extra_dir)
    if missing:
        raise SystemExit("Missing offline build inputs: " + ", ".join(map(str, missing)))

    sources = sorted((ROOT / "src/main/java").rglob("*.java"))
    if named_out.exists():
        shutil.rmtree(named_out)
    named_out.mkdir(parents=True)
    cp = os.pathsep.join(map(str, compile_jars))
    run([find_tool("javac"), "-encoding", "UTF-8", "--release", "17", "-proc:none", "-nowarn",
         "-cp", cp, "-d", str(named_out)] + [str(p) for p in sources],
        f"javac {len(sources)} sources -> {named_out.relative_to(ROOT)}")

    for stale in (named_jar, intermediary_jar):
        if stale.exists():
            stale.unlink()
    with zipfile.ZipFile(named_jar, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for cls in sorted(named_out.rglob("*.class")):
            archive.write(cls, cls.relative_to(named_out).as_posix())

    remap_runtime = [LIB / "tiny-remapper.jar"]
    remap_runtime += sorted(LIB.glob("mapping-io-*.jar"))
    remap_runtime += sorted((LIB / "remapper").glob("*.jar"))
    if len(remap_runtime) < 2 or not (LIB / "remapper").is_dir():
        raise SystemExit("Missing TinyRemapper runtime under .build-libs/remapper/")
    remap_cp = [LIB / "minecraft-named.jar"] + sorted((LIB / "remapped").glob("*.jar"))
    run([find_tool("java"), "-cp", os.pathsep.join(map(str, remap_runtime)),
         "net.fabricmc.tinyremapper.Main", str(named_jar), str(intermediary_jar),
         str(LIB / "yarn-mappings.tiny"), "named", "intermediary"]
        + [str(p) for p in remap_cp] + ["--ignoreConflicts"],
        f"TinyRemapper named -> intermediary ({version})")

    run([sys.executable, str(ROOT / "tools" / "package_jar.py")], "package_jar.py")
    print(f"[build] done: build/classes/neonchassis-{version}-intermediary.jar and dist/neonchassis-1.20.1-{version}.jar")


if __name__ == "__main__":
    main()
