package dev.neonchassis;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.inventory.Inventory;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.registry.Registries;
import net.minecraft.text.Text;

/**
 * Server-authoritative assembly rules and bench inventory operations.
 *
 * {@link #inspect(Inventory)} is also used by the client to draw live telemetry
 * from the synced bench slots, so the displayed values and the final validation
 * always share one implementation.
 */
public final class AssemblyLogic {
    public static final int BASE_DRAW = 40;
    private static final int MAIN_INVENTORY_SIZE = 36;

    private AssemblyLogic() {}

    public record Result(boolean success, Text message) {}

    /**
     * Result of evaluating the ten bench bays. {@code draw} already includes the
     * 40 W system baseline; optional parts that are absent simply add nothing.
     */
    public record Inspection(
            boolean ready,
            Text message,
            int draw,
            int supply,
            int npu,
            PartItem board,
            PartItem cpu,
            boolean hasRam,
            boolean hasGpu) {
        public String boardSocket() {
            return this.board == null ? null : this.board.socket;
        }

        public String cpuSocket() {
            return this.cpu == null ? null : this.cpu.socket;
        }

        public boolean hasIgpu() {
            return (this.cpu != null && this.cpu.hasIgpu) || (this.board != null && this.board.hasIgpu);
        }

        public boolean hasLpddr() {
            return this.board != null && this.board.hasLpddr;
        }

        public boolean integratedBoard() {
            return this.board != null && this.board.hasIntegratedCpu;
        }

        /** True when a GPU bay is empty and the iGPU is what makes the build valid. */
        public boolean runningOnIgpu() {
            return this.hasIgpu() && !this.hasGpu;
        }
    }

    private static Inspection notReady(
            String message, int draw, int supply, int npu, PartItem board, PartItem cpu, boolean hasRam, boolean hasGpu) {
        return new Inspection(false, Text.literal(message), draw, supply, npu, board, cpu, hasRam, hasGpu);
    }

    private static Inspection notReady(String message) {
        return notReady(message, BASE_DRAW, 0, 0, null, null, false, false);
    }

    /**
     * Evaluate the complete build without changing any bay or player inventory.
     * Missing bays are represented by empty ItemStacks, not by fake slot indexes.
     */
    public static Inspection inspect(Inventory bays) {
        PartType[] types = PartType.values();
        if (bays.size() < types.length) {
            return notReady("组装台槽位不完整");
        }

        ItemStack caseStack = bays.getStack(PartType.CASE.ordinal());
        PartItem[] parts = new PartItem[types.length];
        for (int i = 0; i < types.length; i++) {
            if (i == PartType.CASE.ordinal()) {
                continue;
            }
            ItemStack stack = bays.getStack(i);
            if (stack.isEmpty()) {
                continue;
            }
            if (!(stack.getItem() instanceof PartItem part)) {
                return notReady("槽位不匹配: " + types[i].name());
            }
            boolean compatibleRamBay = types[i] == PartType.RAM2 && part.type == PartType.RAM;
            if (part.type != types[i] && !compatibleRamBay) {
                return notReady("槽位不匹配: " + types[i].name());
            }
            parts[i] = part;
        }

        PartItem board = parts[PartType.BOARD.ordinal()];
        PartItem cpu = parts[PartType.CPU.ordinal()];
        PartItem cooler = parts[PartType.COOLER.ordinal()];
        PartItem gpu = parts[PartType.GPU.ordinal()];
        PartItem psu = parts[PartType.PSU.ordinal()];
        boolean hasRam = parts[PartType.RAM.ordinal()] != null || parts[PartType.RAM2.ordinal()] != null;
        boolean hasGpu = gpu != null;
        boolean hasStorage = parts[PartType.STORAGE.ordinal()] != null || parts[PartType.TF.ordinal()] != null;

        int draw = BASE_DRAW;
        int supply = psu == null ? 0 : psu.supply;
        int npu = 0;
        for (int i = 0; i < types.length; i++) {
            PartItem part = parts[i];
            if (part == null) {
                continue;
            }
            npu += part.npu;
            if (part.type != PartType.PSU) {
                draw += part.watts;
            }
        }

        if (!(caseStack.getItem() instanceof PcCaseItem)) {
            return notReady("缺少机箱：请先放入一个机箱", draw, supply, npu, board, cpu, hasRam, hasGpu);
        }
        if (board == null) {
            return notReady("缺少主板：请安装主板或单板机", draw, supply, npu, null, cpu, hasRam, hasGpu);
        }
        if (board.boardSlots == null) {
            return notReady("主板缺少插槽配置", draw, supply, npu, board, cpu, hasRam, hasGpu);
        }
        // Physical slot availability comes from the installed mainboard profile.
        // This also rejects stale/edited bench NBT that bypassed install().
        for (int i = 0; i < types.length; i++) {
            if (parts[i] != null && types[i] != PartType.BOARD && !board.boardSlots.supports(types[i])) {
                return notReady(denialMessage(board, types[i]), draw, supply, npu, board, cpu, hasRam, hasGpu);
            }
        }
        if (board.hasIntegratedCpu) {
            if (cpu != null) {
                return notReady(denialMessage(board, PartType.CPU), draw, supply, npu, board, cpu, hasRam, hasGpu);
            }
        } else {
            if (cpu == null) {
                return notReady("缺少处理器：请安装与主板匹配的 CPU", draw, supply, npu, board, null, hasRam, hasGpu);
            }
            if (board.socket == null || !board.socket.equals(cpu.socket)) {
                return notReady("插座不匹配", draw, supply, npu, board, cpu, hasRam, hasGpu);
            }
        }
        if (cooler == null) {
            return notReady("缺少散热器：请安装散热器", draw, supply, npu, board, cpu, hasRam, hasGpu);
        }
        if (!hasRam && !board.hasLpddr) {
            return notReady("缺少内存：请插入至少一条内存，或使用带板载 LPDDR 的主板", draw, supply, npu, board, cpu, hasRam, hasGpu);
        }

        boolean hasIgpu = (cpu != null && cpu.hasIgpu) || board.hasIgpu;
        if (!hasGpu && !hasIgpu) {
            return notReady("缺少显卡：请安装独立显卡，或使用带 iGPU 的处理器/主板", draw, supply, npu, board, cpu, hasRam, hasGpu);
        }
        if (!hasStorage) {
            String message = board.boardSlots.supports(PartType.TF)
                    ? "缺少存储：请安装 NVMe 固态硬盘或 TF 卡"
                    : "缺少存储：请安装 NVMe 固态硬盘";
            return notReady(message, draw, supply, npu, board, cpu, hasRam, hasGpu);
        }
        if (psu == null || supply <= 0) {
            return notReady("缺少电源：请安装电源", draw, supply, npu, board, cpu, hasRam, hasGpu);
        }
        if (draw * 10L > supply * 9L) {
            return notReady("电源余量不足: " + draw + "W / " + supply + "W", draw, supply, npu, board, cpu, hasRam, hasGpu);
        }
        return new Inspection(true, Text.literal(""), draw, supply, npu, board, cpu, hasRam, hasGpu);
    }

    /** Assemble from the components actually stored on the bench. */
    public static Result assemble(PlayerEntity player, Inventory bays) {
        Inspection status = inspect(bays);
        if (!status.ready()) {
            return new Result(false, status.message());
        }
        ItemStack out = createOutput(bays, status);
        consumeBays(bays);
        giveOrDrop(player, out);
        return new Result(true, Text.literal("组装完成 " + status.draw() + "W  |  NPU: " + status.npu() + " TOPS"));
    }

    /** Build the configured case item for an already validated bench, without mutating the bench. */
    public static ItemStack createOutput(Inventory bays, Inspection status) {
        if (!status.ready()) {
            throw new IllegalArgumentException("cannot create output for an incomplete build");
        }
        PartType[] types = PartType.values();
        ItemStack caseStack = bays.getStack(PartType.CASE.ordinal());
        ItemStack out = new ItemStack(caseStack.getItem());
        NbtCompound nbt = new NbtCompound();
        nbt.putString("case", registriesPath(caseStack.getItem()));
        for (int i = 0; i < types.length; i++) {
            if (i == PartType.CASE.ordinal()) {
                continue;
            }
            ItemStack stack = bays.getStack(i);
            if (stack.isEmpty()) {
                continue;
            }
            nbt.putString(types[i].name().toLowerCase(Locale.ROOT), registriesPath(stack.getItem()));
        }
        nbt.putInt("watts", status.draw());
        nbt.putInt("npu", status.npu());
        // Old builds are still recognized by the presence of "cpu"; new builds can
        // legitimately omit CPU, GPU and both RAM modules, so mark completion explicitly.
        nbt.putBoolean("assembled", true);
        out.setNbt(nbt);
        return out;
    }

    /** Consume one item from every occupied bench bay, including the case. */
    public static void consumeBays(Inventory bays) {
        PartType[] types = PartType.values();
        for (int i = 0; i < types.length; i++) {
            ItemStack stack = bays.getStack(i);
            if (stack.isEmpty()) {
                continue;
            }
            stack.decrement(1);
            if (stack.isEmpty()) {
                bays.setStack(i, ItemStack.EMPTY);
            }
        }
    }

    /** Whether the stack can occupy the given bay (RAM modules are accepted in both RAM bays). */
    public static boolean acceptsBay(int bay, ItemStack stack) {
        PartType[] types = PartType.values();
        if (bay < 0 || bay >= types.length || stack.isEmpty()) {
            return false;
        }
        if (bay == PartType.CASE.ordinal()) {
            return stack.getItem() instanceof PcCaseItem;
        }
        if (!(stack.getItem() instanceof PartItem part)) {
            return false;
        }
        if (bay == PartType.RAM2.ordinal()) {
            return part.type == PartType.RAM || part.type == PartType.RAM2;
        }
        return part.type.ordinal() == bay;
    }

    /** Move exactly one component from a player inventory slot into an empty matching bay. */
    public static Result install(PlayerEntity player, Inventory bays, int bay, int playerSlot) {
        PartType[] types = PartType.values();
        if (bays.size() < types.length || bay < 0 || bay >= types.length) {
            return new Result(false, Text.literal("无效的组装台槽位"));
        }
        if (playerSlot < 0 || playerSlot >= MAIN_INVENTORY_SIZE) {
            return new Result(false, Text.literal("只能从玩家背包格放入配件"));
        }
        ItemStack source = player.getInventory().getStack(playerSlot);
        if (source.isEmpty()) {
            return new Result(false, Text.literal("该背包格是空的"));
        }
        if (!acceptsBay(bay, source)) {
            return new Result(false, Text.literal(bay == PartType.CASE.ordinal() ? "机箱槽只能放机箱" : "配件类型不匹配此槽位"));
        }
        if (!bays.getStack(bay).isEmpty()) {
            return new Result(false, Text.literal("该槽位已有配件，请先点击取回"));
        }
        if (bay == PartType.BOARD.ordinal()) {
            if (!(source.getItem() instanceof PartItem newBoard) || newBoard.boardSlots == null) {
                return new Result(false, Text.literal("主板缺少插槽配置"));
            }
            List<String> conflicts = new ArrayList<>();
            for (int i = 0; i < types.length; i++) {
                if (types[i] != PartType.BOARD && types[i] != PartType.CASE
                        && !bays.getStack(i).isEmpty() && !newBoard.boardSlots.supports(types[i])) {
                    conflicts.add(slotLabel(types[i]));
                }
            }
            if (!conflicts.isEmpty()) {
                return new Result(false, Text.literal("请先取回不兼容配件：" + String.join("/", conflicts)));
            }
        } else if (bay != PartType.CASE.ordinal()) {
            ItemStack boardStack = bays.getStack(PartType.BOARD.ordinal());
            if (boardStack.isEmpty()) {
                return new Result(false, Text.literal("请先安装主板，再安装其他配件"));
            }
            if (!(boardStack.getItem() instanceof PartItem board) || board.boardSlots == null) {
                return new Result(false, Text.literal("主板缺少插槽配置"));
            }
            if (!board.boardSlots.supports(types[bay])) {
                return new Result(false, Text.literal(denialMessage(board, types[bay])));
            }
        }

        ItemStack placed = source.copyWithCount(1);
        source.decrement(1);
        if (source.isEmpty()) {
            player.getInventory().setStack(playerSlot, ItemStack.EMPTY);
        }
        bays.setStack(bay, placed);
        player.getInventory().markDirty();
        return new Result(true, Text.literal("已放入：" + placed.getName().getString()));
    }

    /** Return one bay's component to the player, dropping it nearby if the inventory is full. */
    public static Result eject(PlayerEntity player, Inventory bays, int bay) {
        PartType[] types = PartType.values();
        if (bays.size() < types.length || bay < 0 || bay >= types.length) {
            return new Result(false, Text.literal("无效的组装台槽位"));
        }
        ItemStack stored = bays.getStack(bay);
        if (stored.isEmpty()) {
            return new Result(false, Text.literal("该槽位是空的"));
        }
        String label = stored.getName().getString();
        ItemStack returned = stored.copy();
        bays.setStack(bay, ItemStack.EMPTY);
        boolean dropped = giveOrDrop(player, returned);
        return new Result(true, Text.literal((dropped ? "已掉落在脚边：" : "已取回：") + label));
    }

    /** Clear every bay, returning all components to the player (or dropping overflow). */
    public static Result clear(PlayerEntity player, Inventory bays) {
        int returned = 0;
        boolean dropped = false;
        for (int i = 0; i < bays.size(); i++) {
            ItemStack stored = bays.getStack(i);
            if (stored.isEmpty()) {
                continue;
            }
            ItemStack taken = stored.copy();
            bays.setStack(i, ItemStack.EMPTY);
            dropped |= giveOrDrop(player, taken);
            returned++;
        }
        if (returned == 0) {
            return new Result(true, Text.literal("组装台已经是空的"));
        }
        return new Result(true, Text.literal(dropped ? "已清空，背包放不下的配件掉在脚边" : "已清空，全部配件已取回"));
    }

    /**
     * Insert as much as possible into the player's inventory and drop the rest.
     * Returns true if anything had to be dropped.
     */
    private static boolean giveOrDrop(PlayerEntity player, ItemStack stack) {
        player.getInventory().insertStack(stack);
        if (!stack.isEmpty()) {
            player.dropItem(stack, false);
            return true;
        }
        return false;
    }

    /** Shared server/client explanation for a bay the installed board does not physically have. */
    public static String denialMessage(PartItem board, PartType bay) {
        if ((bay == PartType.RAM || bay == PartType.RAM2) && board.hasLpddr) {
            return "该主板没有内存插槽，仅有板载 LPDDR5";
        }
        if (bay == PartType.CPU && board.hasIntegratedCpu) {
            return "该主板 CPU 已集成，无需另装独立处理器";
        }
        return board.boardSlots != null ? board.boardSlots.denialFor(bay) : "该主板缺少插槽配置";
    }

    private static String slotLabel(PartType type) {
        return switch (type) {
            case CASE -> "机箱";
            case BOARD -> "主板";
            case CPU -> "处理器";
            case COOLER -> "散热";
            case RAM -> "内存 1";
            case RAM2 -> "内存 2";
            case GPU -> "显卡";
            case STORAGE -> "NVMe 存储";
            case PSU -> "电源";
            case TF -> "TF 卡";
        };
    }

    private static String registriesPath(Item item) {
        return Registries.ITEM.getId(item).getPath();
    }
}
