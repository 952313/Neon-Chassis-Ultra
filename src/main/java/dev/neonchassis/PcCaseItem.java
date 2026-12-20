package dev.neonchassis;

import java.util.List;
import net.minecraft.block.Block;
import net.minecraft.client.item.TooltipContext;
import net.minecraft.item.BlockItem;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtElement;
import net.minecraft.registry.Registries;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;
import net.minecraft.util.Identifier;
import net.minecraft.world.World;
import org.jetbrains.annotations.Nullable;

/** Placeable case item. All named cases use this same fully functional class. */
public class PcCaseItem extends BlockItem {
    private static final String[] CONFIG_KEYS = {"case", "board", "cpu", "cooler", "ram", "ram2", "gpu", "storage", "psu", "tf"};
    private final String caseId;

    public PcCaseItem(Block block, Settings settings) {
        this(block, settings, "pc_case");
    }

    public PcCaseItem(Block block, Settings settings, String caseId) {
        super(block, settings);
        this.caseId = caseId;
    }

    public String getCaseId() {
        return this.caseId;
    }

    @Override
    public String getTranslationKey() {
        return "item." + NeonRegistries.ID + "." + this.caseId;
    }

    @Override
    public void appendTooltip(ItemStack stack, @Nullable World world, List<Text> tooltip, TooltipContext context) {
        super.appendTooltip(stack, world, tooltip, context);
        NbtCompound nbt = stack.hasNbt() ? stack.getNbt() : null;
        int npu = nbt != null ? nbt.getInt("npu") : 0;
        tooltip.add(Text.translatable("tooltip.neonchassis.npu", npu).formatted(Formatting.AQUA));
        // Old builds always contained "cpu"; integrated boards such as Orange Pi
        // have no separate CPU item, so new builds also write "assembled".
        boolean hasBuild = nbt != null
                && (nbt.getBoolean("assembled") || nbt.contains("cpu", NbtElement.STRING_TYPE));
        if (!hasBuild) {
            tooltip.add(Text.translatable("tooltip.neonchassis.empty_case").formatted(Formatting.DARK_GRAY));
            return;
        }
        tooltip.add(Text.translatable("tooltip.neonchassis.configuration").formatted(Formatting.GOLD));
        for (String key : CONFIG_KEYS) {
            if (!nbt.contains(key, NbtElement.STRING_TYPE)) {
                continue;
            }
            Identifier id = new Identifier(NeonRegistries.ID, nbt.getString(key));
            if (!Registries.ITEM.containsId(id)) {
                continue;
            }
            Item item = Registries.ITEM.get(id);
            String label = switch (key) {
                case "ram2" -> "RAM 2";
                case "tf" -> "TF Card";
                case "cpu", "gpu", "psu", "ram" -> key.toUpperCase();
                default -> Character.toUpperCase(key.charAt(0)) + key.substring(1);
            };
            tooltip.add(Text.literal(label + "  ").formatted(Formatting.DARK_AQUA)
                    .append(Text.translatable(item.getTranslationKey()).formatted(Formatting.GRAY)));
        }
        if (nbt.contains("watts", NbtElement.INT_TYPE)) {
            tooltip.add(Text.translatable("tooltip.neonchassis.total_power", nbt.getInt("watts")).formatted(Formatting.DARK_GRAY));
        }
    }
}
