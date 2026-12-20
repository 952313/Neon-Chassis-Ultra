package dev.neonchassis;

import java.util.List;
import net.minecraft.client.item.TooltipContext;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;
import net.minecraft.world.World;
import org.jetbrains.annotations.Nullable;

public class PartItem extends Item {
    public final PartType type;
    public final String socket;
    public final int watts;
    public final int supply;
    /** Integrated NPU accelerator rating in TOPS; ordinary parts use zero. */
    public final int npu;

    public PartItem(Settings settings, PartType type, String socket, int watts, int supply) {
        this(settings, type, socket, watts, supply, 0);
    }

    public PartItem(Settings settings, PartType type, String socket, int watts, int supply, int npu) {
        super(settings);
        this.type = type;
        this.socket = socket;
        this.watts = watts;
        this.supply = supply;
        this.npu = npu;
    }

    @Override
    public void appendTooltip(ItemStack stack, @Nullable World world, List<Text> tooltip, TooltipContext context) {
        super.appendTooltip(stack, world, tooltip, context);
        if (type == PartType.CPU) {
            tooltip.add(Text.translatable("tooltip.neonchassis.npu", npu).formatted(Formatting.AQUA));
        }
    }
}
