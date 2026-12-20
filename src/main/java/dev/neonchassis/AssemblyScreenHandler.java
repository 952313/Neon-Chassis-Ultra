package dev.neonchassis;

import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.entity.player.PlayerInventory;
import net.minecraft.inventory.Inventory;
import net.minecraft.inventory.SimpleInventory;
import net.minecraft.item.ItemStack;
import net.minecraft.screen.ScreenHandler;
import net.minecraft.screen.slot.Slot;
import net.minecraft.screen.slot.SlotActionType;

/**
 * View into one bench inventory. Only the nine bench bays are tracked as
 * slots so the client receives their ItemStacks from vanilla container sync;
 * the player inventory grid stays the usual client-side player inventory.
 * Vanilla slot actions are disabled because moves are validated server-side
 * by AssemblyLogic.
 */
public class AssemblyScreenHandler extends ScreenHandler {
    private final Inventory bench;

    /** Client-side constructor used by HandledScreens; the SimpleInventory is filled by slot sync. */
    public AssemblyScreenHandler(int syncId, PlayerInventory inventory) {
        this(syncId, inventory, new SimpleInventory(AssemblyBenchBlockEntity.SIZE));
    }

    /** Server-side constructor backed directly by the persistent block entity. */
    public AssemblyScreenHandler(int syncId, PlayerInventory inventory, AssemblyBenchBlockEntity bench) {
        this(syncId, inventory, (Inventory) bench);
    }

    private AssemblyScreenHandler(int syncId, PlayerInventory inventory, Inventory bench) {
        super(NeonRegistries.ASSEMBLY, syncId);
        checkSize(bench, AssemblyBenchBlockEntity.SIZE);
        this.bench = bench;
        // The console draws its own custom bay cells. These slots exist for vanilla
        // inventory sync only and are deliberately placed outside the viewport.
        for (int i = 0; i < AssemblyBenchBlockEntity.SIZE; i++) {
            this.addSlot(new Slot(bench, i, -10000, -10000));
        }
    }

    public Inventory getBenchInventory() {
        return this.bench;
    }

    public ItemStack getBenchStack(PartType type) {
        return this.bench.getStack(type.ordinal());
    }

    @Override
    public ItemStack quickMove(PlayerEntity player, int slot) {
        return ItemStack.EMPTY;
    }

    @Override
    public void onSlotClick(int slotIndex, int button, SlotActionType actionType, PlayerEntity player) {
        // All bay/player inventory moves go through AssemblyLogic. There are no
        // vanilla click/drop/quick-move paths that could bypass validation.
    }

    @Override
    public boolean canUse(PlayerEntity player) {
        if (this.bench instanceof AssemblyBenchBlockEntity entity) {
            return !entity.isRemoved() && entity.canPlayerUse(player);
        }
        return true; // client-side synced copy
    }
}
