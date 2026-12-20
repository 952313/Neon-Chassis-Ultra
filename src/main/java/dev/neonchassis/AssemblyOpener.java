package dev.neonchassis;

import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.ItemStack;
import net.minecraft.screen.SimpleNamedScreenHandlerFactory;
import net.minecraft.text.Text;
import net.minecraft.util.Hand;
import net.minecraft.util.TypedActionResult;
import net.minecraft.world.World;

/** Opens the console only when the player uses the assembly bench with a case. */
public final class AssemblyOpener {
    private AssemblyOpener() {}

    public static TypedActionResult<ItemStack> open(World world, PlayerEntity player, Hand hand) {
        ItemStack held = player.getStackInHand(hand);
        if (hand != Hand.MAIN_HAND || !isCase(held)) {
            return TypedActionResult.pass(held);
        }
        if (!world.isClient) {
            int caseSlot = player.getInventory().selectedSlot;
            player.openHandledScreen(new SimpleNamedScreenHandlerFactory(
                    (syncId, inventory, p) -> new AssemblyScreenHandler(syncId, inventory, caseSlot),
                    Text.translatable("gui.neonchassis.assembly.title")));
        }
        return TypedActionResult.success(held, world.isClient());
    }

    public static boolean isCase(ItemStack stack) {
        return !stack.isEmpty() && stack.getItem() instanceof PcCaseItem;
    }
}
