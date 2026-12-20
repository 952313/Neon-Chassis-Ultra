package dev.neonchassis;

import net.minecraft.block.BlockState;
import net.minecraft.block.entity.BlockEntity;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.util.math.BlockPos;

public class PcCaseBlockEntity extends BlockEntity {
    public final NbtCompound data = new NbtCompound();

    public PcCaseBlockEntity(BlockPos pos, BlockState state) {
        super(NeonRegistries.PC_CASE_BE, pos, state);
    }

    @Override
    public void readNbt(NbtCompound nbt) {
        super.readNbt(nbt);
        data.copyFrom(nbt.getCompound("build"));
    }

    @Override
    protected void writeNbt(NbtCompound nbt) {
        super.writeNbt(nbt);
        nbt.put("build", data.copy());
    }
}
