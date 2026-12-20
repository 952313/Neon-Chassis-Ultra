package dev.neonchassis;

import net.minecraft.block.BlockState;
import net.minecraft.block.entity.BlockEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.inventory.Inventories;
import net.minecraft.inventory.Inventory;
import net.minecraft.item.ItemStack;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtElement;
import net.minecraft.nbt.NbtList;
import net.minecraft.util.collection.DefaultedList;
import net.minecraft.util.math.BlockPos;

/**
 * Persistent work-in-progress storage for one assembly bench.
 *
 * The bay order is exactly {@link PartType}'s ordinal order. Each bay holds one
 * component; closing the screen never returns or drops these stacks. They are
 * saved with the block entity, can be retrieved by clicking a bay, and are
 * dropped if the bench itself is broken.
 */
public class AssemblyBenchBlockEntity extends BlockEntity implements Inventory {
    public static final int SIZE = PartType.values().length;
    private final DefaultedList<ItemStack> items = DefaultedList.ofSize(SIZE, ItemStack.EMPTY);

    public AssemblyBenchBlockEntity(BlockPos pos, BlockState state) {
        super(NeonRegistries.ASSEMBLY_BENCH_BE, pos, state);
    }

    @Override
    public int size() {
        return this.items.size();
    }

    @Override
    public boolean isEmpty() {
        for (ItemStack stack : this.items) {
            if (!stack.isEmpty()) {
                return false;
            }
        }
        return true;
    }

    @Override
    public ItemStack getStack(int slot) {
        if (slot < 0 || slot >= this.items.size()) {
            return ItemStack.EMPTY;
        }
        return this.items.get(slot);
    }

    @Override
    public ItemStack removeStack(int slot, int amount) {
        if (slot < 0 || slot >= this.items.size() || amount <= 0) {
            return ItemStack.EMPTY;
        }
        ItemStack result = Inventories.splitStack(this.items, slot, amount);
        if (!result.isEmpty()) {
            this.markDirty();
        }
        return result;
    }

    @Override
    public ItemStack removeStack(int slot) {
        if (slot < 0 || slot >= this.items.size()) {
            return ItemStack.EMPTY;
        }
        ItemStack result = Inventories.removeStack(this.items, slot);
        if (!result.isEmpty()) {
            this.markDirty();
        }
        return result;
    }

    @Override
    public void setStack(int slot, ItemStack stack) {
        if (slot < 0 || slot >= this.items.size()) {
            return;
        }
        if (stack.getCount() > this.getMaxCountPerStack()) {
            stack.setCount(this.getMaxCountPerStack());
        }
        this.items.set(slot, stack);
        this.markDirty();
    }

    @Override
    public void clear() {
        this.items.clear();
        this.markDirty();
    }

    @Override
    public boolean canPlayerUse(PlayerEntity player) {
        return this.world != null
                && this.world.getBlockEntity(this.pos) == this
                && Inventory.canPlayerUse(this, player);
    }

    @Override
    public void readNbt(NbtCompound nbt) {
        super.readNbt(nbt);
        this.items.clear();
        NbtList list = nbt.getList("Items", NbtElement.COMPOUND_TYPE);
        for (int i = 0; i < list.size(); i++) {
            NbtCompound entry = list.getCompound(i);
            int slot = entry.getByte("Slot") & 0xFF;
            if (slot < this.items.size()) {
                this.items.set(slot, ItemStack.fromNbt(entry));
            }
        }
    }

    @Override
    protected void writeNbt(NbtCompound nbt) {
        super.writeNbt(nbt);
        NbtList list = new NbtList();
        for (int i = 0; i < this.items.size(); i++) {
            ItemStack stack = this.items.get(i);
            if (stack.isEmpty()) {
                continue;
            }
            NbtCompound entry = new NbtCompound();
            entry.putByte("Slot", (byte) i);
            stack.writeNbt(entry);
            list.add(entry);
        }
        nbt.put("Items", list);
    }
}
