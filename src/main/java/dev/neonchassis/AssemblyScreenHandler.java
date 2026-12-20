package dev.neonchassis;

import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.entity.player.PlayerInventory;
import net.minecraft.item.ItemStack;
import net.minecraft.screen.ArrayPropertyDelegate;
import net.minecraft.screen.PropertyDelegate;
import net.minecraft.screen.ScreenHandler;

public class AssemblyScreenHandler extends ScreenHandler {
    private final PropertyDelegate caseData = new ArrayPropertyDelegate(1);

    public AssemblyScreenHandler(int syncId, PlayerInventory inventory) {
        this(syncId, inventory, -1);
    }

    public AssemblyScreenHandler(int syncId, PlayerInventory inventory, int caseSlot) {
        super(NeonRegistries.ASSEMBLY, syncId);
        this.caseData.set(0, caseSlot);
        this.addProperties(caseData);
    }

    /** Inventory slot of the case that was right-clicked to open this screen. */
    public int getCaseSlot() {
        return this.caseData.get(0);
    }

    @Override
    public ItemStack quickMove(PlayerEntity player, int slot) {
        return ItemStack.EMPTY;
    }

    @Override
    public boolean canUse(PlayerEntity player) {
        return true;
    }
}
