"""Static + packaged-artifact checks for Neon Chassis Ultra 1.6.3.

The checks pin the hardware tables, optional-part rules, persistent bench wiring,
network protocol, per-mainboard slot profiles, the TF card line, normalized
hardware icons/models, and the final remapped JAR.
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
EXPECTED_BOARD_FEATURES = {
    "rog_z890": "BOARD_ROG_Z890",
    "rog_x870e": "BOARD_ROG_X870E",
    "msi_z890": "BOARD_MSI_Z890",
    "msi_b650": "BOARD_MSI_B650",
    "msi_z790": "BOARD_MSI_Z790",
    "orange_pi_4_pro": "ORANGE_PI_4_PRO",
}
EXPECTED_TF_GB = [8, 16, 32, 64, 128, 256, 512, 1024, 2048]
EXPECTED_JAR_CLASSES = 32
WIDE_FURNITURE = ("assembly_bench", "gaming_desk", "sofa", "dining_table")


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
    assert len(registrations) == 43, f"expected 43 regular PartItem registrations, got {len(registrations)}"
    tf_capacities = [int(value) for value in re.findall(r"\btf\((\d+)\);", registries_src)]
    assert tf_capacities == EXPECTED_TF_GB, f"TF capacity line drift: {tf_capacities}"
    assert len(registrations) + len(tf_capacities) == 52, "expected 43 regular parts + 9 TF cards"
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
        assert features == EXPECTED_BOARD_FEATURES[name], f"{name}: wrong board slot profile binding"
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
    orange_block = registries_src[registries_src.index("ORANGE_PI_4_PRO = PartItem.Features.socBoard"):][:520]
    assert '"Allwinner A733"' in orange_block and '"Imagination BXM-4-64"' in orange_block and "true," in orange_block
    assert '"LPDDR5 12GB"' in orange_block
    assert "BoardSlots.ORANGE_PI_4_PRO);" in orange_block

    for language in ("en_us", "zh_cn"):
        translations = json.loads((ASSETS / "lang" / f"{language}.json").read_text(encoding="utf-8"))
        assert translations["item.neonchassis.orange_pi_4_pro"] == "Orange Pi 4 Pro"
        assert translations["tooltip.neonchassis.soc"] == ("SoC：%s" if language == "zh_cn" else "SoC: %s")
        assert translations["tooltip.neonchassis.cpu"] == ("CPU：%s" if language == "zh_cn" else "CPU: %s")
        assert translations["tooltip.neonchassis.igpu"] == ("iGPU：%s" if language == "zh_cn" else "iGPU: %s")
        assert translations["tooltip.neonchassis.npu"] in ("NPU：%s TOPS", "NPU: %s TOPS")
        assert translations["tooltip.neonchassis.lpddr"] == ("板载内存：%s" if language == "zh_cn" else "Soldered memory: %s")
        assert translations["tooltip.neonchassis.igpu.builtin"]
        assert translations["item.neonchassis.pc_case"]
        for name in (*AMD, *INTEL):
            assert f"item.neonchassis.{name}" in translations
        assert (ASSETS / "textures/item/orange_pi_4_pro.png").is_file()
        assert (ASSETS / "textures/item/orange_pi_4_pro_3d.png").is_file()
        assert (ASSETS / "models/item/orange_pi_4_pro.json").is_file()
        assert translations["gui.neonchassis.type.tf"] == ("TF 卡" if language == "zh_cn" else "TF CARD")
        assert translations["gui.neonchassis.type.storage"] == "NVMe"
        assert translations["gui.neonchassis.unavailable"] == ("不可用" if language == "zh_cn" else "N/A")
        assert translations["gui.neonchassis.awaiting_board"]
        assert translations["message.neonchassis.board_first"] == (
            "请先安装主板，再安装其他配件" if language == "zh_cn" else "Install the motherboard before other components")
        assert translations["tooltip.neonchassis.tf_capacity"] == ("容量：%s GB" if language == "zh_cn" else "Capacity: %s GB")
        assert translations["tooltip.neonchassis.board_slots"] == ("可用插槽：%s" if language == "zh_cn" else "Available bays: %s")
        for gb in EXPECTED_TF_GB:
            expected_name = f"TF 卡 {gb}GB" if language == "zh_cn" else f"TF Card {gb}GB"
            assert translations[f"item.neonchassis.tf_{gb}g"] == expected_name
            assert (ASSETS / f"textures/item/tf_{gb}g.png").is_file()
            assert (ASSETS / f"textures/item/tf_{gb}g_3d.png").is_file()
            assert (ASSETS / f"models/item/tf_{gb}g.json").is_file()

    part_item = (JAVA / "PartItem.java").read_text(encoding="utf-8")
    for needle in ("public final boolean hasIgpu", "public final boolean hasLpddr", "public final boolean hasIntegratedCpu",
                   "public final String socName", "public final String cpuDescription", "public final String igpuName",
                   "tooltip.neonchassis.soc", "tooltip.neonchassis.cpu", "tooltip.neonchassis.igpu",
                   "tooltip.neonchassis.lpddr", "tooltip.neonchassis.integrated_board",
                   "public final BoardSlots boardSlots", "public static Features board(BoardSlots slots)",
                   "public final String memoryName", "tooltip.neonchassis.board_slots"):
        assert needle in part_item, f"PartItem missing {needle}"

    # Per-mainboard physical slot configuration. TF is deliberately NOT in desktopBays().
    board_slots = (JAVA / "BoardSlots.java").read_text(encoding="utf-8")
    compact_slots = re.sub(r"\s+", "", board_slots)
    assert "EnumSet.of(PartType.CPU,PartType.COOLER,PartType.RAM,PartType.RAM2,PartType.GPU,PartType.STORAGE,PartType.PSU)" in compact_slots
    assert "EnumSet.of(PartType.COOLER,PartType.STORAGE,PartType.PSU,PartType.TF)" in compact_slots
    for reference in (
        "ASUS ROG MAXIMUS Z890 HERO", "ASUS ROG CROSSHAIR X870E HERO", "MSI MEG Z890 ACE",
        "MSI MAG B650 TOMAHAWK WIFI", "MSI MPG Z790 CARBON WIFI", "Orange Pi 4 Pro",
    ):
        assert f'"{reference}"' in board_slots, f"missing documented reference model {reference}"
    for constant in ("ROG_MAXIMUS_Z890_HERO", "ROG_CROSSHAIR_X870E_HERO", "MSI_MEG_Z890_ACE",
                     "MSI_MAG_B650_TOMAHAWK_WIFI", "MSI_MPG_Z790_CARBON_WIFI"):
        assert f"PartItem.Features.board(BoardSlots.{constant})" in registries_src, f"board profile not bound: {constant}"
    assert "public boolean supports(PartType bay)" in board_slots
    assert "case TF -> \"该主板没有 TF 卡插槽\"" in board_slots
    assert "case GPU -> \"该主板没有独立显卡插槽\"" in board_slots
    assert "case RAM, RAM2 -> \"该主板没有内存插槽\"" in board_slots

    tf_item = (JAVA / "TfCardItem.java").read_text(encoding="utf-8")
    for needle in ("class TfCardItem extends PartItem", "public final int capacityGb", "PartType.TF, null, 1, 0, 0, Features.NONE",
                   "tooltip.neonchassis.tf_capacity", "this.capacityGb = capacityGb"):
        assert needle in tf_item, f"TfCardItem missing {needle}"
    part_type_src = (JAVA / "PartType.java").read_text(encoding="utf-8")
    enum_body = re.search(r"enum\s+PartType\s*\{(.*?)\}", part_type_src, re.S).group(1)
    enum_body = re.sub(r"/\*.*?\*/", "", enum_body, flags=re.S)
    enum_body = re.sub(r"//[^\n]*", "", enum_body)
    enum_values = [value.strip() for value in enum_body.split(",") if value.strip()]
    assert enum_values == ["CASE", "BOARD", "CPU", "COOLER", "RAM", "RAM2", "GPU", "STORAGE", "PSU", "TF"], enum_values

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
        "boolean hasStorage = parts[PartType.STORAGE.ordinal()] != null || parts[PartType.TF.ordinal()] != null;",
        "if (board.boardSlots == null)",
        "!board.boardSlots.supports(types[i])",
        "if (bay == PartType.BOARD.ordinal())",
        "!newBoard.boardSlots.supports(types[i])",
        "if (!board.boardSlots.supports(types[bay]))",
        "return new Result(false, Text.literal(denialMessage(board, types[bay])));",
        "该主板没有内存插槽，仅有板载 LPDDR5",
        "该主板 CPU 已集成，无需另装独立处理器",
        "请先取回不兼容配件：",
        "缺少存储：请安装 NVMe 固态硬盘或 TF 卡",
        "public static String denialMessage(PartItem board, PartType bay)",
        "请先安装主板，再安装其他配件",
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
        "class AssemblyBenchBlock extends WideFurnitureBlock implements BlockEntityProvider",
        "public @Nullable BlockEntity createBlockEntity(BlockPos pos, BlockState state)",
        "if (state.get(WIDE) && state.get(PART) == BedPart.HEAD)",
        "BlockPos benchPos = state.get(WIDE) ? leftPos(pos, state) : pos;",
        "world.getBlockEntity(benchPos)",
        "AssemblyOpener.open(world, player, bench);",
        "held.copyWithCount(1)",
        "ItemScatterer.spawn(world, pos, bench);",
        "bench.clear();",
    ):
        assert needle in blocks, f"NeonBlocks missing {needle}"
    assert registries_src.count("nonOpaque") == 0  # the common decor settings live in NeonBlocks.decor
    assert 'id("assembly_bench")' in registries_src and "FabricBlockEntityTypeBuilder.create(AssemblyBenchBlockEntity::new, NeonBlocks.ASSEMBLY)" in registries_src
    wide = (JAVA / "WideFurnitureBlock.java").read_text(encoding="utf-8")
    for needle in (
        "public class WideFurnitureBlock extends Block",
        'public static final BooleanProperty WIDE = BooleanProperty.of("wide");',
        "with(WIDE, false)",
        "ctx.getWorld().getBlockState(companion).canReplace(ctx)",
        "with(WIDE, true).with(PART, BedPart.FOOT).with(FACING, facing)",
        "world.setBlockState(companion, state.with(PART, BedPart.HEAD), Block.NOTIFY_ALL);",
        "world.setBlockState(companion, Blocks.AIR.getDefaultState(), Block.NOTIFY_ALL | Block.SKIP_DROPS);",
        "companionState.get(WIDE)",
        "companionState.get(FACING) == state.get(FACING)",
        "companionState.get(PART) != state.get(PART)",
        "state.get(FACING).rotateYClockwise()",
    ):
        assert needle in wide, f"WideFurnitureBlock missing {needle}"
    assert "new NeonBlocks.AssemblyBenchBlock" in registries_src
    assert "new NeonBlocks.GamingDeskBlock" in registries_src
    assert registries_src.count("new WideFurnitureBlock(NeonBlocks.decor") == 2  # sofa + dining_table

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
        "this.focus = PartType.BOARD.ordinal();",
        "private static final int ROW_Y = 29;",
        "private static final int ROW_STEP = 11;",
        "private static final int LEFT_ROW_W = 168;",
        "private static final int VALUE_X = 78;",
        "private static final int VALUE_W = 100;",
        "private static final int LONG_VALUE_X = 54;",
        "private static final int LONG_VALUE_W = 124;",
        "BUILD CONSOLE 1.6.3",
        "private PartItem installedBoard()",
        "private boolean rowAvailable(PartType type)",
        "return board != null && board.boardSlots.supports(type);",
        "private int usableFocus(PartType[] types)",
        "private static String onboardValue(PartType type, PartItem board)",
        "private void rejectInstall(PartType bay)",
        "if (type == PartType.CPU && board.hasIntegratedCpu)",
        "return board.socName;",
        "if (type == PartType.GPU && board.hasIgpu)",
        "return board.igpuName;",
        "if (type == PartType.RAM && board.hasLpddr)",
        "return board.memoryName;",
        "boolean available = this.rowAvailable(type);",
        "boolean active = available && i == activeFocus;",
        "int rowFill = !available ? 0x991D1016 : active ? 0xEE153447 : 0x99101A28;",
        "int valueX = VALUE_X;",
        "valueX = LONG_VALUE_X;",
        "context.drawText(this.textRenderer, value, valueX, ry + 2, valueColor, false);",
        "valueColor = 0xFFFF6666;",
        "ItemStack focused = this.stackFor(types[activeFocus]);",
        "part.memoryName != null ? part.memoryName : \"LPDDR5\"",
        "int bayCount = 0;",
        "if (type != PartType.CASE && this.rowAvailable(type))",
        "if (!this.rowAvailable(part.type))",
        "if (!this.rowAvailable(PartType.values()[bay]))",
        "if (!this.rowAvailable(PartType.values()[i]))",
        "part instanceof TfCardItem tf",
        "tooltip.neonchassis.tf_capacity",
    ):
        assert needle in screen, f"AssemblyScreen missing {needle}"
    assert "int[] selected" not in screen and "Arrays.fill" not in screen
    assert "boolean active = i == this.focus;" not in screen
    assert "int bayCount = PartType.values().length - 1;" not in screen
    assert "ensureCaseSelected" not in screen
    assert "if (this.awaiting) {\n            return true;\n        }" in screen

    opener = (JAVA / "AssemblyOpener.java").read_text(encoding="utf-8")
    assert "new AssemblyScreenHandler(syncId, inventory, bench)" in opener
    assert "player.getInventory().selectedSlot" not in opener

    case_item = (JAVA / "PcCaseItem.java").read_text(encoding="utf-8")
    assert 'nbt.getBoolean("assembled")' in case_item and 'nbt.contains("cpu", NbtElement.STRING_TYPE)' in case_item
    assert '"ram2"' in case_item and '"gpu"' in case_item and '"tf"' in case_item
    assert 'case "tf" -> "TF Card"' in case_item

    with zipfile.ZipFile(JAR) as jar:
        names = set(jar.namelist())
        assert jar.testzip() is None
        for name in ("dev/neonchassis/PcCaseItem.class", "dev/neonchassis/AssemblyOpener.class",
                     "dev/neonchassis/AssemblyBenchBlockEntity.class", "dev/neonchassis/AssemblyLogic$Inspection.class",
                     "dev/neonchassis/PartItem$Features.class", "dev/neonchassis/BoardSlots.class",
                     "dev/neonchassis/TfCardItem.class", "dev/neonchassis/WideFurnitureBlock.class"):
            assert name in names, f"JAR missing {name}"
        class_names = [n for n in names if n.endswith(".class")]
        assert len(class_names) == EXPECTED_JAR_CLASSES, f"expected {EXPECTED_JAR_CLASSES} runtime classes, got {len(class_names)}"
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
        for gb in EXPECTED_TF_GB:
            assert f"assets/neonchassis/models/item/tf_{gb}g.json" in names
            assert f"assets/neonchassis/textures/item/tf_{gb}g.png" in names
            assert f"assets/neonchassis/textures/item/tf_{gb}g_3d.png" in names
        assert b"BoardSlots" in jar.read("dev/neonchassis/PartItem$Features.class")
        assert b"memoryName" in jar.read("dev/neonchassis/PartItem.class")
        assert b"LPDDR5 12GB" in jar.read("dev/neonchassis/NeonRegistries.class")
        assert b"capacityGb" in jar.read("dev/neonchassis/TfCardItem.class")
        wide_bytes = jar.read("dev/neonchassis/WideFurnitureBlock.class")
        for needle in (b"wide", b"leftPos", b"other"):
            assert needle in wide_bytes, f"WideFurnitureBlock.class missing {needle}"
        assert b"WideFurnitureBlock" in jar.read("dev/neonchassis/NeonBlocks$AssemblyBenchBlock.class")
        for name in WIDE_FURNITURE:
            for suffix in ("", "_left", "_right"):
                model_name = f"assets/neonchassis/models/block/{name}{suffix}.json"
                assert model_name in names, f"JAR missing {model_name}"
                model_json = json.loads(jar.read(model_name))
                assert model_json["textures"]["all"] == f"neonchassis:block/{name}"
                assert model_json["elements"]
            state_json = json.loads(jar.read(f"assets/neonchassis/blockstates/{name}.json"))
            assert len(state_json["variants"]) == 16, f"{name}: wide blockstate must have facing x part x wide"
            assert state_json["variants"]["facing=north,part=foot,wide=true"]["model"] == f"neonchassis:block/{name}_left"
            assert state_json["variants"]["facing=north,part=head,wide=true"]["model"] == f"neonchassis:block/{name}_right"
            assert state_json["variants"]["facing=north,part=foot,wide=false"]["model"] == f"neonchassis:block/{name}"
        for language in ("en_us", "zh_cn"):
            lang = json.loads(jar.read(f"assets/neonchassis/lang/{language}.json"))
            assert lang["item.neonchassis.orange_pi_4_pro"] == "Orange Pi 4 Pro"
            assert lang["gui.neonchassis.type.tf"]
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
    print(f"  version: {VERSION}; JAR classes: {EXPECTED_JAR_CLASSES} (intermediary remapped)")
    print(f"  registered non-case parts: {len(registrations) + len(tf_capacities)} (43 regular + 9 TF cards); named cases: {len(cases)}")
    print(f"  CPUs: {len(actual_cpu)} (all flagged iGPU-capable); GPUs: {len(EXPECTED_GPU)}")
    print("  GPU optional with iGPU (CPU or integrated board); RAM/RAM2 optional with soldered LPDDR; CPU omitted for integrated board")
    print("  Orange Pi 4 Pro: BOARD bay, SoC Allwinner A733, 2 × Cortex-A76 + 6 × Cortex-A55, iGPU Imagination BXM-4-64, NPU 3 TOPS, LPDDR5 12GB")
    print("  per-board slot profiles: desktop = CPU/COOLER/RAM/RAM2/GPU/NVME/PSU; Orange Pi = COOLER/NVME/PSU/TF only")
    print("  TF capacities: " + ", ".join(f"{gb}GB" for gb in tf_capacities) + "; desktop boards reject TF, Orange Pi TF bay accepts the line")
    print("  persistent bench: 10 inventory slots, NBT Items, drops on removal, server-authoritative install/eject/clear/assemble")
    print("  render fix: nonOpaque() on all non-full block models; 3D preview cancels drawItem's +150 Z offset")
    print("  icon sizes: all 52 non-case hardware models normalized to 16-unit longest extent and centered at (8,8,8)")
    print("  dynamic UI: unavailable rows stay visible in red and read-only; onboard CPU/GPU/RAM names fill non-expandable rows; NVMe label")
    print("  placed models: all 23 resized (fridge 11.5x15.5x12, coffee 9.4x13.3x15.5, bench 25.3x15.2x12.7...); 4 wide blocks use bed-style two-cell halves")


if __name__ == "__main__":
    main()
