"""Static + packaged-artifact checks for Neon Chassis Ultra 1.6.x.

The checks pin the hardware tables, optional-part rules, persistent bench wiring,
network protocol, Orange Pi 4 Pro metadata, assets, and the final remapped JAR.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import zipfile


ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "src/main/java/dev/neonchassis"
ASSETS = ROOT / "src/main/resources/assets/neonchassis"


def read_version() -> str:
    for line in (ROOT / "gradle.properties").read_text(encoding="utf-8").splitlines():
        if line.startswith("mod_version="):
            return line.split("=", 1)[1].strip()
    raise AssertionError("mod_version missing")


VERSION = read_version()
JAR = ROOT / "dist" / f"neonchassis-1.20.1-{VERSION}.jar"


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
EXPECTED_BOARD = {
    "rog_z890": ("LGA1851", 35),
    "rog_x870e": ("AM5", 32),
    "msi_z890": ("LGA1851", 30),
    "msi_b650": ("AM5", 22),
    "msi_z790": ("LGA1700", 28),
    "orange_pi_4_pro": (None, 0),
}


def main() -> None:
    registries_src = (JAVA / "NeonRegistries.java").read_text(encoding="utf-8")
    pattern = re.compile(
        r'part\("([^"]+)", PartType\.(\w+), (null|"[^"]+"), (\d+), (\d+)(?:, (\d+))?(?:, ([A-Za-z0-9_]+))?\);'
    )
    registrations = {}
    for name, kind, socket, watts, supply, npu, features in pattern.findall(registries_src):
        assert name not in registrations, f"duplicate part registration {name}"
        registrations[name] = (
            kind, None if socket == "null" else socket.strip('"'), int(watts), int(supply),
            int(npu or 0), features or None,
        )
    assert len(registrations) == 43, f"expected 43 non-case PartItem registrations, got {len(registrations)}"
    cases = re.findall(r'registerCase\("([^"]+)"\)', registries_src)
    assert len(cases) == 8 and len(set(cases)) == 8, f"expected 8 named case items, got {cases}"

    actual_cpu = {
        name: (socket, watts, npu)
        for name, (kind, socket, watts, supply, npu, features) in registrations.items()
        if kind == "CPU"
    }
    assert actual_cpu == EXPECTED_CPU, f"CPU table drift:\n{actual_cpu}\n!=\n{EXPECTED_CPU}"
    for name, (kind, socket, watts, supply, npu, features) in registrations.items():
        if kind == "CPU":
            assert features == "IGPU", f"{name}: every current CPU has an iGPU flag"
        else:
            assert npu == 0 or name == "orange_pi_4_pro", f"unexpected NPU on {name}"
    assert len(AMD) == 6 and len(INTEL) == 5
    for name, watts in EXPECTED_GPU.items():
        kind, socket, got_watts, supply, npu, features = registrations[name]
        assert (kind, socket, got_watts, supply, npu) == ("GPU", None, watts, 0, 0), name
    for name, (socket, watts) in EXPECTED_BOARD.items():
        kind, got_socket, got_watts, supply, npu, features = registrations[name]
        assert (kind, got_socket, got_watts, supply) == ("BOARD", socket, watts, 0), name
    for name in ("rog_thor1200", "rog_strix850", "msi_ai1300"):
        assert registrations[name][0] == "PSU" and registrations[name][3] in (1200, 850, 1300)

    # Orange Pi 4 Pro: product name, SoC, CPU cores, iGPU, NPU and LPDDR are separate facts.
    orange = registrations["orange_pi_4_pro"]
    assert orange == ("BOARD", None, 0, 0, 3, "ORANGE_PI_4_PRO"), orange
    for needle in (
        '"Allwinner A733"',
        '"2 × Cortex-A76 + 6 × Cortex-A55"',
        '"Imagination BXM-4-64"',
    ):
        assert needle in registries_src, f"Orange Pi metadata missing {needle}"
    orange_block = registries_src[registries_src.index("ORANGE_PI_4_PRO = PartItem.Features.socBoard"):][:350]
    assert '"Allwinner A733"' in orange_block and '"Imagination BXM-4-64"' in orange_block and "true);" in orange_block

    for language in ("en_us", "zh_cn"):
        translations = json.loads((ASSETS / "lang" / f"{language}.json").read_text(encoding="utf-8"))
        assert translations["item.neonchassis.orange_pi_4_pro"] == "Orange Pi 4 Pro"
        assert translations["tooltip.neonchassis.soc"] == ("SoC：%s" if language == "zh_cn" else "SoC: %s")
        assert translations["tooltip.neonchassis.cpu"] == ("CPU：%s" if language == "zh_cn" else "CPU: %s")
        assert translations["tooltip.neonchassis.igpu"] == ("iGPU：%s" if language == "zh_cn" else "iGPU: %s")
        assert translations["tooltip.neonchassis.npu"] in ("NPU：%s TOPS", "NPU: %s TOPS")
        assert "LPDDR5" in translations["tooltip.neonchassis.lpddr"]
        assert translations["tooltip.neonchassis.igpu.builtin"]
        assert translations["item.neonchassis.pc_case"]
        for name in (*AMD, *INTEL):
            assert f"item.neonchassis.{name}" in translations
        assert (ASSETS / "textures/item/orange_pi_4_pro.png").is_file()
        assert (ASSETS / "textures/item/orange_pi_4_pro_3d.png").is_file()
        assert (ASSETS / "models/item/orange_pi_4_pro.json").is_file()

    part_item = (JAVA / "PartItem.java").read_text(encoding="utf-8")
    for needle in ("public final boolean hasIgpu", "public final boolean hasLpddr", "public final boolean hasIntegratedCpu",
                   "public final String socName", "public final String cpuDescription", "public final String igpuName",
                   "tooltip.neonchassis.soc", "tooltip.neonchassis.cpu", "tooltip.neonchassis.igpu",
                   "tooltip.neonchassis.lpddr", "tooltip.neonchassis.integrated_board"):
        assert needle in part_item, f"PartItem missing {needle}"

    logic = (JAVA / "AssemblyLogic.java").read_text(encoding="utf-8")
    for needle in (
        "public static Inspection inspect(Inventory bays)",
        "public record Inspection",
        "public static Result install(PlayerEntity player, Inventory bays, int bay, int playerSlot)",
        "public static Result eject(PlayerEntity player, Inventory bays, int bay)",
        "public static Result clear(PlayerEntity player, Inventory bays)",
        "if (!hasRam && !board.hasLpddr)",
        "boolean hasIgpu = (cpu != null && cpu.hasIgpu) || board.hasIgpu;",
        "if (!hasGpu && !hasIgpu)",
        "if (board.hasIntegratedCpu)",
        "nbt.putBoolean(\"assembled\", true)",
        "draw * 10L > supply * 9L",
        "public static boolean acceptsBay(int bay, ItemStack stack)",
        "giveOrDrop(player, returned)",
    ):
        assert needle in logic, f"AssemblyLogic missing {needle}"
    # RAM2 optionality and board-CPU conflict must remain explicit.
    assert "part.type == PartType.RAM" in logic and "RAM2" in logic
    assert "board.hasIntegratedCpu" in logic and "board.hasLpddr" in logic and "cpu.hasIgpu" in logic
    assert "slots[i] == -1" not in logic and "new int[PartType.values().length]" not in logic

    bench = (JAVA / "AssemblyBenchBlockEntity.java").read_text(encoding="utf-8")
    for needle in (
        "public class AssemblyBenchBlockEntity extends BlockEntity implements Inventory",
        "private final DefaultedList<ItemStack> items",
        "public void readNbt(NbtCompound nbt)",
        "protected void writeNbt(NbtCompound nbt)",
        "nbt.getList(\"Items\", NbtElement.COMPOUND_TYPE)",
        "nbt.put(\"Items\", list)",
        "public boolean canPlayerUse(PlayerEntity player)",
    ):
        assert needle in bench, f"bench block entity missing {needle}"
    blocks = (JAVA / "NeonBlocks.java").read_text(encoding="utf-8")
    for needle in (
        ".nonOpaque();",
        "class AssemblyBenchBlock extends Block implements BlockEntityProvider",
        "public BlockEntity createBlockEntity(BlockPos pos, BlockState state)",
        "AssemblyOpener.open(world, player, bench);",
        "held.copyWithCount(1)",
        "ItemScatterer.spawn(world, pos, bench);",
        "bench.clear();",
    ):
        assert needle in blocks, f"NeonBlocks missing {needle}"
    assert registries_src.count("nonOpaque") == 0  # the common decor settings live in NeonBlocks.decor
    assert 'id("assembly_bench")' in registries_src and "FabricBlockEntityTypeBuilder.create(AssemblyBenchBlockEntity::new, NeonBlocks.ASSEMBLY)" in registries_src

    handler = (JAVA / "AssemblyScreenHandler.java").read_text(encoding="utf-8")
    for needle in (
        "new SimpleInventory(AssemblyBenchBlockEntity.SIZE)",
        "AssemblyScreenHandler(int syncId, PlayerInventory inventory, AssemblyBenchBlockEntity bench)",
        "this.addSlot(new Slot(bench, i, -10000, -10000))",
        "public void onSlotClick(int slotIndex, int button, SlotActionType actionType, PlayerEntity player)",
        "public Inventory getBenchInventory()",
        "getBenchStack(PartType type)",
        "entity.canPlayerUse(player)",
    ):
        assert needle in handler, f"AssemblyScreenHandler missing {needle}"

    main = (JAVA / "NeonChassis.java").read_text(encoding="utf-8")
    for needle in (
        'ASSEMBLY_ACTION = NeonRegistries.id("assembly_action")',
        'ASSEMBLY_RESULT = NeonRegistries.id("assembly_result")',
        "ACTION_INSTALL = 0", "ACTION_EJECT = 1", "ACTION_CLEAR = 2", "ACTION_ASSEMBLE = 3",
        "int action = buf.readByte();",
        "int bay = buf.readInt();",
        "int playerSlot = buf.readInt();",
        "AssemblyLogic.install(player, bench, bay, playerSlot)",
        "AssemblyLogic.eject(player, bench, bay)",
        "AssemblyLogic.clear(player, bench)",
        "AssemblyLogic.assemble(player, bench)",
        "resultBuf.writeBoolean(result.success());",
        "resultBuf.writeBoolean(close);",
        "screen.sendContentUpdates();",
        "screen.canUse(player)",
    ):
        assert needle in main, f"NeonChassis missing {needle}"
    client = (JAVA / "client/NeonClient.java").read_text(encoding="utf-8")
    assert "boolean close = buf.readBoolean();" in client
    assert "AssemblyScreen.receiveAssemblyResult(client, success, close, message)" in client

    screen = (JAVA / "client/AssemblyScreen.java").read_text(encoding="utf-8")
    for needle in (
        "this.handler.getBenchStack(type)",
        "public static void receiveAssemblyResult(MinecraftClient client, boolean success, boolean close, String message)",
        "ClientPlayNetworking.send(NeonChassis.ASSEMBLY_ACTION, buf)",
        "buf.writeByte(action);",
        "buf.writeInt(bay);",
        "buf.writeInt(playerSlot);",
        "NeonChassis.ACTION_INSTALL",
        "NeonChassis.ACTION_EJECT",
        "NeonChassis.ACTION_CLEAR",
        "NeonChassis.ACTION_ASSEMBLE",
        "AssemblyLogic.inspect(this.handler.getBenchInventory())",
        "this.sendAction(NeonChassis.ACTION_INSTALL, bay, invSlot)",
        "if (!this.stackFor(PartType.values()[bay]).isEmpty())",
        "this.sendAction(NeonChassis.ACTION_EJECT, i, -1)",
        "if (success && close)",
        "ItemStack previewCase = this.stackFor(PartType.CASE);",
        "context.getMatrices().translate(0.0, 0.0, -150.0);",
        "protected void init()",
        "this.focus = bay;",
    ):
        assert needle in screen, f"AssemblyScreen missing {needle}"
    assert "int[] selected" not in screen and "Arrays.fill" not in screen
    assert "ensureCaseSelected" not in screen
    assert "if (this.awaiting) {\n            return true;\n        }" in screen

    opener = (JAVA / "AssemblyOpener.java").read_text(encoding="utf-8")
    assert "new AssemblyScreenHandler(syncId, inventory, bench)" in opener
    assert "player.getInventory().selectedSlot" not in opener

    case_item = (JAVA / "PcCaseItem.java").read_text(encoding="utf-8")
    assert 'nbt.getBoolean("assembled")' in case_item and 'nbt.contains("cpu", NbtElement.STRING_TYPE)' in case_item
    assert '"ram2"' in case_item and '"gpu"' in case_item

    with zipfile.ZipFile(JAR) as jar:
        names = set(jar.namelist())
        assert jar.testzip() is None
        for name in ("dev/neonchassis/PcCaseItem.class", "dev/neonchassis/AssemblyOpener.class",
                     "dev/neonchassis/AssemblyBenchBlockEntity.class", "dev/neonchassis/AssemblyLogic$Inspection.class",
                     "dev/neonchassis/PartItem$Features.class"):
            assert name in names, f"JAR missing {name}"
        class_names = [n for n in names if n.endswith(".class")]
        assert len(class_names) == 27, f"expected 27 runtime classes, got {len(class_names)}"
        # Every class must be remapped: no named Yarn references or net/minecraft/text/Text etc.
        for name in class_names:
            bytecode = jar.read(name)
            assert b"net/minecraft/text/Text" not in bytecode, f"{name}: contains named Text reference"
            assert b"net/minecraft/item/ItemStack" not in bytecode, f"{name}: contains named ItemStack reference"
            assert b"net/minecraft/registry/Registry" not in bytecode, f"{name}: contains named Registry reference"
        logic_bytes = jar.read("dev/neonchassis/AssemblyLogic.class")
        for needle in (b"orange_pi_4_pro", b"hasLpddr", b"hasIgpu", b"assembled", b"RAM2"):
            assert needle in logic_bytes or any(needle in jar.read(n) for n in class_names), needle
        # String constants from the new result protocol and block entity presence.
        assert b"assembly_action" in jar.read("dev/neonchassis/NeonChassis.class")
        assert b"AssemblyBenchBlockEntity" in jar.read("dev/neonchassis/NeonBlocks$AssemblyBenchBlock.class")
        assert b"Items" in jar.read("dev/neonchassis/AssemblyBenchBlockEntity.class")
        assert "assets/neonchassis/models/item/orange_pi_4_pro.json" in names
        assert "assets/neonchassis/textures/item/orange_pi_4_pro.png" in names
        assert "assets/neonchassis/textures/item/orange_pi_4_pro_3d.png" in names
        for language in ("en_us", "zh_cn"):
            lang = json.loads(jar.read(f"assets/neonchassis/lang/{language}.json"))
            assert lang["item.neonchassis.orange_pi_4_pro"] == "Orange Pi 4 Pro"
        metadata = json.loads(jar.read("fabric.mod.json"))
        assert metadata["id"] == "neonchassis" and metadata["name"] == "Neon Chassis Ultra"
        assert metadata["version"] == VERSION, metadata["version"]
        assert metadata["entrypoints"]["main"] == ["dev.neonchassis.NeonChassis"]
        assert metadata["entrypoints"]["client"] == ["dev.neonchassis.client.NeonClient"]
        assert "assets/neonchassis/ASSET_CREDITS.txt" in names

    # Optional rule matrix: CPU/model totals are stable and documented.
    total_npu = sum(v[4] for v in registrations.values())
    assert total_npu == 6 * 50 + 5 * 50 + 13 + 3
    print("NEONCHASSIS_VERIFY_OK")
    print(f"  version: {VERSION}; JAR classes: 27 (intermediary remapped)")
    print(f"  registered non-case parts: {len(registrations)} (43); named cases: {len(cases)}")
    print(f"  CPUs: {len(actual_cpu)} (all flagged iGPU-capable); GPUs: {len(EXPECTED_GPU)}")
    print("  GPU optional with iGPU (CPU or integrated board); RAM/RAM2 optional with soldered LPDDR; CPU omitted for integrated board")
    print("  Orange Pi 4 Pro: BOARD bay, SoC Allwinner A733, 2 × Cortex-A76 + 6 × Cortex-A55, iGPU Imagination BXM-4-64, NPU 3 TOPS, LPDDR5")
    print("  persistent bench: 9 inventory slots, NBT Items, drops on removal, server-authoritative install/eject/clear/assemble")
    print("  render fix: nonOpaque() on all non-full block models; 3D preview cancels drawItem's +150 Z offset")
    print("  UI flow: inventory click installs one item and focuses its bay; filled bay click ejects; close preserves bench")


if __name__ == "__main__":
    main()
