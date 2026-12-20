package dev.neonchassis;

import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.text.Text;

public final class AssemblyLogic {
    private AssemblyLogic() {}

    public record Result(boolean success, Text message) {}

    public static Result assemble(PlayerEntity player, int[] slots, int caseSlot) {
        PartType[] types = PartType.values();
        if (slots.length != types.length) {
            return new Result(false, Text.literal("槽位数量不对"));
        }
        if (caseSlot < 0 || caseSlot >= player.getInventory().size()) {
            return new Result(false, Text.literal("请手持机箱打开装机界面"));
        }
        ItemStack caseStack = player.getInventory().getStack(caseSlot);
        if (!isCase(caseStack)) {
            return new Result(false, Text.literal("手持的机箱已不在主手槽位"));
        }

        PartItem[] chosen = new PartItem[types.length];
        String[] paths = new String[types.length];
        boolean[] used = new boolean[player.getInventory().size()];
        used[caseSlot] = true;
        paths[PartType.CASE.ordinal()] = RegistriesPath(caseStack.getItem());

        int draw = 40;
        int supply = 0;
        int npu = 0;
        String boardSocket = null;
        String cpuSocket = null;

        for (int i = 0; i < slots.length; i++) {
            if (i == PartType.CASE.ordinal()) {
                // The held case occupies the CASE bay automatically.
                if (slots[i] != -1 && slots[i] != caseSlot) {
                    return new Result(false, Text.literal("机箱槽位必须使用手持的机箱"));
                }
                continue;
            }
            int index = slots[i];
            // RAM2 is an optional expansion bay. A single RAM module in the
            // first bay is a valid, complete build.
            if (types[i] == PartType.RAM2 && index == -1) {
                continue;
            }
            if (index < 0 || index >= player.getInventory().size() || used[index]) {
                return new Result(false, Text.literal("请为每个槽选择不同的物品"));
            }
            ItemStack stack = player.getInventory().getStack(index);
            boolean compatibleRamBay = types[i] == PartType.RAM2 && stack.getItem() instanceof PartItem ram && ram.type == PartType.RAM;
            if (!(stack.getItem() instanceof PartItem part) || (part.type != types[i] && !compatibleRamBay)) {
                return new Result(false, Text.literal("槽位不匹配: " + types[i].name()));
            }
            used[index] = true;
            chosen[i] = part;
            paths[i] = RegistriesPath(part);
            npu += part.npu;
            if (part.type == PartType.PSU) {
                supply = part.supply;
            } else if (part.type != PartType.CASE) {
                draw += part.watts;
            }
            if (part.type == PartType.BOARD) {
                boardSocket = part.socket;
            }
            if (part.type == PartType.CPU) {
                cpuSocket = part.socket;
            }
        }
        if (boardSocket == null || !boardSocket.equals(cpuSocket)) {
            return new Result(false, Text.literal("插座不匹配"));
        }
        if (supply <= 0 || draw > supply * 0.9) {
            return new Result(false, Text.literal("电源余量不足: " + draw + "W / " + supply + "W"));
        }

        ItemStack out = new ItemStack(caseStack.getItem());
        NbtCompound nbt = new NbtCompound();
        for (int i = 0; i < chosen.length; i++) {
            if (paths[i] != null) {
                nbt.putString(types[i].name().toLowerCase(), paths[i]);
            }
        }
        nbt.putInt("watts", draw);
        nbt.putInt("npu", npu);
        out.setNbt(nbt);

        for (int i = 0; i < chosen.length; i++) {
            if (i != PartType.CASE.ordinal() && chosen[i] != null) {
                player.getInventory().getStack(slots[i]).decrement(1);
            }
        }
        caseStack.decrement(1);
        if (!player.giveItemStack(out)) {
            player.dropItem(out, false);
        }
        return new Result(true, Text.literal("组装完成 " + draw + "W  |  NPU: " + npu + " TOPS"));
    }

    private static boolean isCase(ItemStack stack) {
        if (stack.isEmpty()) {
            return false;
        }
        return stack.getItem() instanceof PcCaseItem;
    }

    private static String RegistriesPath(Item item) {
        return net.minecraft.registry.Registries.ITEM.getId(item).getPath();
    }
}
