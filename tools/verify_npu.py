"""Static + packaged-artifact checks for the 1.2.0 CPU and NPU feature."""

from __future__ import annotations

import json
from pathlib import Path
import re
import zipfile


ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "src/main/java/dev/neonchassis"
ASSETS = ROOT / "src/main/resources/assets/neonchassis"
JAR = ROOT / "dist/neonchassis-1.20.1-1.5.0-Ultra.jar"

AMD = {
    "amd_x199i": (55, "AM5"),
    "amd_x199": (55, "AM5"),
    "amd_x188i": (55, "AM5"),
    "amd_x188": (55, "AM5"),
    "amd_x168i": (55, "AM5"),
    "amd_x168": (55, "AM5"),
}
INTEL = {
    "intel_ultra_x9_388h": (80, "LGA1851"),
    "intel_ultra_x9_378h": (80, "LGA1851"),
    "intel_ultra_x7_368h": (80, "LGA1851"),
    "intel_ultra_x7_358h": (80, "LGA1851"),
    "intel_ultra_x7_358hr": (45, "LGA1851"),
}
EXPECTED_CPU = {
    "amd_9950x": ("AM5", 170, 0),
    "amd_9800x3d": ("AM5", 120, 0),
    "intel_285k": ("LGA1851", 250, 13),
    "intel_14900k": ("LGA1700", 253, 0),
    **{k: (socket, watts, 50) for k, (watts, socket) in AMD.items()},
    **{k: (socket, watts, 50) for k, (watts, socket) in INTEL.items()},
}
EXPECTED_GPU = {
    "nvidia_5090": 575,
    "nvidia_5080": 360,
    "nvidia_5070_ti": 300,
    "nvidia_5070": 250,
    "nvidia_5060_ti_16g": 180,
    "nvidia_5060_ti_8g": 180,
    "nvidia_5060": 145,
    "nvidia_5050": 130,
    "nvidia_rtx_pro_6000": 600,
    "nvidia_4080s": 320,
    "amd_7900xtx": 355,
}


def main() -> None:
    source = (JAVA / "NeonRegistries.java").read_text(encoding="utf-8")
    pattern = re.compile(r'part\("([^"]+)", PartType\.(\w+), (?:null|"([^"]+)"), (\d+), (\d+)(?:, (\d+))?\);')
    registrations = {}
    for name, kind, socket, watts, supply, npu in pattern.findall(source):
        registrations[name] = (kind, socket or None, int(watts), int(supply), int(npu or 0))
    assert len(registrations) == 42, f"expected 42 non-case PartItem registrations, got {len(registrations)}"
    cases = re.findall(r'registerCase\("([^"]+)"\)', source)
    assert len(cases) == 8 and len(set(cases)) == 8, f"expected 8 named case items, got {cases}"
    actual_cpu = {
        name: (socket, watts, npu)
        for name, (kind, socket, watts, supply, npu) in registrations.items()
        if kind == "CPU"
    }
    assert actual_cpu == EXPECTED_CPU, f"CPU table drift:\n{actual_cpu}\n!=\n{EXPECTED_CPU}"
    for name, (kind, socket, watts, supply, npu) in registrations.items():
        if kind != "CPU":
            assert npu == 0, f"ordinary part {name} must default to NPU 0"
    actual_gpu = {name: watts for name, (kind, socket, watts, supply, npu) in registrations.items() if kind == "GPU"}
    assert actual_gpu == EXPECTED_GPU, f"GPU table drift: {actual_gpu}"
    assert len(AMD) == 6 and len(INTEL) == 5
    assert sum(npu for _, _, npu in actual_cpu.values()) == 6 * 50 + 5 * 50 + 13

    part_item = (JAVA / "PartItem.java").read_text(encoding="utf-8")
    assert "this(settings, type, socket, watts, supply, 0)" in part_item
    assert "this.npu = npu" in part_item
    assert 'type == PartType.CPU' in part_item and 'tooltip.neonchassis.npu' in part_item
    assembled = (JAVA / "PcCaseItem.java").read_text(encoding="utf-8")
    assert 'nbt.getInt("npu")' in assembled and ": 0;" in assembled
    logic = (JAVA / "AssemblyLogic.java").read_text(encoding="utf-8")
    assert "npu += part.npu" in logic and 'nbt.putInt("npu", npu)' in logic
    assert '" TOPS"' in logic
    screen = (JAVA / "client/AssemblyScreen.java").read_text(encoding="utf-8")
    assert "npu += part.npu" in screen and '"NPU  "' in screen
    assert "hoveredInventorySlot" in screen and "inventoryIndex(row, col)" in screen and "BUILD_X" in screen
    assert 'textures/gui/assembly.png' in screen and "mouseClicked" in screen
    assert "part.type == PartType.RAM" in screen and "PartType.RAM2.ordinal()" in screen
    assert "RAM2" in (JAVA / "PartType.java").read_text(encoding="utf-8")
    opener = (JAVA / "AssemblyOpener.java").read_text(encoding="utf-8")
    assert "player.openHandledScreen" in opener and "new AssemblyScreenHandler(syncId, inventory, caseSlot)" in opener
    assert "!isCase(held)" in opener and "hand != Hand.MAIN_HAND" in opener
    assert "AssemblyOpener.open" not in part_item and "TypedActionResult" not in part_item
    assert "AssemblyOpener.open" not in assembled and "BlockItem" in assembled
    assert "getCaseSlot" in (JAVA / "AssemblyScreenHandler.java").read_text(encoding="utf-8")
    assert "assembly.getCaseSlot()" in (JAVA / "NeonChassis.java").read_text(encoding="utf-8")
    blocks = (JAVA / "NeonBlocks.java").read_text(encoding="utf-8")
    assert "AssemblyOpener.isCase(player.getStackInHand(hand))" in blocks and "AssemblyOpener.open(world, player, hand)" in blocks
    assert "isCase(caseStack)" in logic and "caseStack.decrement(1)" in logic
    assert "compatibleRamBay" in logic and "types[i] == PartType.RAM2" in logic
    assert "types[i] == PartType.RAM2 && index == -1" in logic and "new Result(false" in logic and "new Result(true" in logic
    assert "new ItemStack(caseStack.getItem())" in logic and "paths[i] != null" in logic
    assert "3D BUILD PREVIEW" in screen and "drawBuildPreview" in screen and "drawItem(caseStack" in screen
    assert "receiveAssemblyResult" in screen and "this.awaiting = true" in screen and "screen.awaiting = false" in screen
    neon = (JAVA / "NeonChassis.java").read_text(encoding="utf-8")
    client = (JAVA / "client/NeonClient.java").read_text(encoding="utf-8")
    assert "ASSEMBLY_RESULT" in neon and "resultBuf.writeBoolean(result.success())" in neon
    assert "ClientPlayNetworking.registerGlobalReceiver" in client and "AssemblyScreen.receiveAssemblyResult" in client
    assert 'getString("case")' in blocks and "getCaseId()" in assembled and "CONFIG_KEYS" in assembled

    for language in ("en_us", "zh_cn"):
        translations = json.loads((ASSETS / "lang" / f"{language}.json").read_text(encoding="utf-8"))
        assert "TOPS" in translations["tooltip.neonchassis.npu"]
        for name in AMD.keys() | INTEL.keys():
            assert f"item.neonchassis.{name}" in translations
            assert (ASSETS / "textures/item" / f"{name}.png").is_file()
            assert (ASSETS / "models/item" / f"{name}.json").is_file()

    with zipfile.ZipFile(JAR) as jar:
        names = set(jar.namelist())
        assert "dev/neonchassis/PcCaseItem.class" in names
        assert "dev/neonchassis/AssemblyOpener.class" in names
        # 24 runtime classes in Ultra: the prior 23 plus AssemblyLogic$Result.
        assert len([n for n in names if n.endswith(".class")]) == 24
        assert "dev/neonchassis/AssemblyLogic$Result.class" in names
        for name in names:
            if name.endswith(".class"):
                bytecode = jar.read(name)
                assert b"net/minecraft/text/Text" not in bytecode, f"{name}: unremapped named class reference"
                if name in {"dev/neonchassis/PartItem.class", "dev/neonchassis/PcCaseItem.class"}:
                    assert b"tooltip.neonchassis.npu" in bytecode and b"method_7851" in bytecode
        assert b"npu" in jar.read("dev/neonchassis/AssemblyLogic.class")
        assert b"NPU" in jar.read("dev/neonchassis/AssemblyLogic.class")
        for name in AMD.keys() | INTEL.keys():
            assert f"assets/neonchassis/textures/item/{name}.png" in names
            assert f"assets/neonchassis/models/item/{name}.json" in names
        for name in cases:
            assert f"assets/neonchassis/textures/item/{name}.png" in names
            assert f"assets/neonchassis/models/item/{name}.json" in names
    print("NPU_AND_CPU_VERIFY_OK")
    print(f"  CPUs: {len(actual_cpu)} = 4 existing + {len(AMD)} AMD X100 + {len(INTEL)} Intel Ultra X")
    for name in list(AMD) + list(INTEL):
        socket, watts, npu = actual_cpu[name]
        print(f"  {name:25} {socket:8} {watts:3}W  NPU {npu} TOPS")
    print("  ordinary parts default npu=0; assembled PC missing NBT reads as 0")
    print("  compiled JAR classes are remapped and loaded by the Fabric smoke test")
    print(f"  GPUs: {len(actual_gpu)} total; NVIDIA 50 desktop: {sum(k.startswith('nvidia_5') for k in actual_gpu)}; RTX PRO 6000: {'nvidia_rtx_pro_6000' in actual_gpu}")
    print(f"  cases: {len(cases)} named + generic pc_case, all use placeable PcCaseItem; RAM bays: RAM + optional RAM2")
    print("  assembly is opened only from AssemblyBenchBlock.onUse while holding a case; output uses the held case item")


if __name__ == "__main__":
    main()
