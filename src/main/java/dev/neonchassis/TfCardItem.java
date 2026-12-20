package dev.neonchassis;

import java.util.List;
import net.minecraft.client.item.TooltipContext;
import net.minecraft.item.ItemStack;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;
import net.minecraft.world.World;
import org.jetbrains.annotations.Nullable;

/** A removable microSD/TF card; the capacity is shown and is stored on the assembled PC NBT. */
public class TfCardItem extends PartItem {
    public final int capacityGb;

    public TfCardItem(Settings settings, int capacityGb) {
        // A removable flash card is a small STORAGE-class accessory on the TF bay.
        // One watt is a gameplay estimate shared by all capacities, not a measured figure.
        super(settings, PartType.TF, null, 1, 0, 0, Features.NONE);
        this.capacityGb = capacityGb;
    }

    @Override
    public void appendTooltip(ItemStack stack, @Nullable World world, List<Text> tooltip, TooltipContext context) {
        super.appendTooltip(stack, world, tooltip, context);
        tooltip.add(Text.translatable("tooltip.neonchassis.tf_capacity", this.capacityGb).formatted(Formatting.YELLOW));
    }
}
