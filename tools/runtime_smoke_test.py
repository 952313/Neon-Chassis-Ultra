"""Launch an isolated client with only Fabric API + Neon Chassis, capture logs, stop.

No user mods, saves or configs are copied. The test game directory is inside
this workspace; assets/libraries/runtime are read from the installed game.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time


WORK = Path(__file__).resolve().parents[1]
MC = Path(r"C:\Users\19901\AppData\Roaming\.minecraft")
VERSION_DIR = MC / "versions" / "1.20.1-Fabric"
JAVA = MC / "runtime" / "java-runtime-gamma" / "bin" / "java.exe"
TEST = WORK / "runtime-test"


def prepare() -> None:
    mods = TEST / "mods"
    if TEST.exists():
        shutil.rmtree(TEST)
    mods.mkdir(parents=True)
    shutil.copy2(WORK / "dist" / "neonchassis-1.20.1-1.5.0-Ultra.jar", mods / "neonchassis-1.20.1-1.5.0-Ultra.jar")
    api = next((MC / "mods").glob("fabric-api-0.92.12+1.20.1.jar"))
    shutil.copy2(api, mods / api.name)
    # The workspace sandbox denies Java's jar-output helper the delete/replace
    # operations it needs during first-run remapping. Reuse the installed
    # game's already-remapped vanilla cache (same Loader/MC version) read-only.
    cache = MC / ".fabric" / "remappedJars" / "minecraft-1.20.1-0.20.1" / "client-intermediary.jar"
    if cache.is_file():
        cached_target = TEST / ".fabric" / "remappedJars" / "minecraft-1.20.1-0.20.1" / "client-intermediary.jar"
        cached_target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(cache, cached_target)
    # The original version JSON includes all inherited libraries and Fabric.
    version = json.loads((VERSION_DIR / "1.20.1-Fabric.json").read_text(encoding="utf-8"))

    def allowed(library: dict) -> bool:
        rules = library.get("rules")
        if not rules:
            return True
        result = not any(rule.get("action") == "allow" for rule in rules)
        for rule in rules:
            os_rule = rule.get("os", {})
            if os_rule.get("name") in (None, "windows") and os_rule.get("arch") in (None, "x86_64", "amd64"):
                result = rule.get("action") == "allow"
        return result

    cp: list[str] = []
    missing: list[str] = []
    for lib in version["libraries"]:
        if not allowed(lib):
            continue
        artifact = lib.get("downloads", {}).get("artifact")
        if not artifact:
            # Fabric/intermediary entries in this HMCL-generated profile only
            # carry Maven coordinates; resolve the standard libraries layout.
            coordinate = lib.get("name", "")
            if not coordinate:
                continue
            ext = "jar"
            if "@" in coordinate:
                coordinate, ext = coordinate.rsplit("@", 1)
            parts = coordinate.split(":")
            if len(parts) < 3:
                missing.append(str(lib))
                continue
            group, name, ver = parts[:3]
            classifier = ("-" + parts[3]) if len(parts) > 3 else ""
            path = MC / "libraries" / Path(*group.split(".")) / name / ver / f"{name}-{ver}{classifier}.{ext}"
            if path.exists():
                cp.append(str(path))
            else:
                missing.append(str(path))
            continue
        path = MC / "libraries" / artifact["path"]
        if path.exists():
            cp.append(str(path))
        else:
            missing.append(str(path))
    version_jar = VERSION_DIR / "1.20.1-Fabric.jar"
    cp.append(str(version_jar))
    if missing:
        raise SystemExit("Missing libraries:\n" + "\n".join(missing))
    natives = VERSION_DIR / "natives-windows-x86_64"
    assert natives.is_dir()
    cmd = [
        str(JAVA), "-Xms512M", "-Xmx2G", "-XX:+UseG1GC",
        f"-Djava.library.path={natives}",
        f"-Djna.tmpdir={TEST / 'tmp'}",
        f"-Dorg.lwjgl.system.SharedLibraryExtractPath={TEST / 'tmp'}",
        f"-Dio.netty.native.workdir={TEST / 'tmp'}",
        "-Dminecraft.launcher.brand=dsh-smoke-test",
        "-Dminecraft.launcher.version=1.0",
        "-Dneonchassis.verifyCreative=true",
        f"-Dlog4j.configurationFile={VERSION_DIR / 'log4j2.xml'}",
        "-cp", os.pathsep.join(cp), version["mainClass"],
        "--username", "AssetSmokeTest", "--version", "1.20.1-Fabric",
        "--gameDir", str(TEST), "--assetsDir", str(MC / "assets"),
        "--assetIndex", version["assetIndex"]["id"],
        "--uuid", "00000000000000000000000000000001", "--accessToken", "0",
        "--clientId", "0", "--xuid", "0", "--userType", "legacy",
        "--versionType", "release", "--width", "640", "--height", "360",
    ]
    (TEST / "tmp").mkdir(exist_ok=True)
    (TEST / "command.json").write_text(json.dumps(cmd, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"TEST_DIR={TEST} libraries={len(cp)} java={JAVA}", flush=True)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--timeout", type=int, default=240)
    args = parser.parse_args()
    prepare()
    if args.prepare_only:
        return
    cmd = json.loads((TEST / "command.json").read_text(encoding="utf-8"))
    log_path = TEST / "console.log"
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 7  # request a minimized game window
    with log_path.open("wb") as log:
        proc = subprocess.Popen(cmd, cwd=TEST, stdout=log, stderr=subprocess.STDOUT, startupinfo=startup)
        print(f"LAUNCHED_PID={proc.pid}", flush=True)
        success = False
        started = time.monotonic()
        try:
            while time.monotonic() - started < args.timeout:
                time.sleep(1)
                text = log_path.read_text(encoding="utf-8", errors="replace")
                if "Sound engine started" in text or "Created: 1024x512x4 minecraft:textures/atlas/blocks.png-atlas" in text:
                    success = True
                    # allow subsequent model/reload diagnostics to flush
                    time.sleep(8)
                    break
                if 'Uncaught exception in thread "main"' in text or "A crash report has been written" in text:
                    time.sleep(1)
                    break
                if proc.poll() is not None:
                    break
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    proc.kill()
        elapsed = round(time.monotonic() - started, 1)
        text = log_path.read_text(encoding="utf-8", errors="replace")
        markers = {
            "fabric_loaded": "Loading Minecraft 1.20.1 with Fabric Loader" in text,
            "mod_list_has_neonchassis": "neonchassis 1.5.0-Ultra" in text,
            "sound_engine_started": "Sound engine started" in text,
            "crashed": "Minecraft Crash Report" in text or "A crash report has been written" in text,
            "missing_model": any(x in text for x in ("Missing model", "Missing textures in model", "Unable to load model", "Exception loading model", "Could not load model")),
            "resource_reload_failed": "Resource reload failed" in text or "Failed to reload resources" in text,
        }
        print(f"SUCCESS={success} elapsed={elapsed}s exit={proc.poll()} log_bytes={log_path.stat().st_size}", flush=True)
        print(json.dumps(markers, ensure_ascii=False), flush=True)
        print("--- relevant log lines ---", flush=True)
        for line in text.splitlines():
            low = line.lower()
            if any(key in low for key in ("neonchassis", "error loading", "unable to load model", "exception loading model", "missing model", "resource reload failed", "caused by:", "failed to load", "sound engine started", "created: 1024x512x4 minecraft:textures/atlas/blocks")):
                print(line[:500], flush=True)
        if not success or markers["crashed"] or markers["missing_model"] or markers["resource_reload_failed"]:
            print("--- tail of log ---", flush=True)
            print("\n".join(text.splitlines()[-35:]), flush=True)
            raise SystemExit(1)


if __name__ == "__main__":
    main()
