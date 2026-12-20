package dev.neonchassis;

import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.ItemStack;
import net.minecraft.screen.SimpleNamedScreenHandlerFactory;
import net.minecraft.text.Text;
import net.minecraft.world.World;

/** Opens the console backed by the bench's persistent inventory. */
public final class AssemblyOpener {
    private AssemblyOpener() {}

    public static void open(World world, PlayerEntity player, AssemblyBenchBlockEntity bench) {
        if (world.isClient) {
            return;
        }
        player.openHandledScreen(new SimpleNamedScreenHandlerFactory(
                (syncId, inventory, p) -> new AssemblyScreenHandler(syncId, inventory, bench),
                Text.translatable("gui.neonchassis.assembly.title")));
    }

    public static boolean isCase(ItemStack stack) {
        return !stack.isEmpty() && stack.getItem() instanceof PcCaseItem;
    }
}
