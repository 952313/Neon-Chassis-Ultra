package dev.neonchassis;

import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Direction;
import net.minecraft.world.World;

public final class WireLinker {
    private WireLinker() {}

    public static boolean electronic(BlockState state) {
        return state.isOf(NeonBlocks.PC_CASE)
                || state.isOf(NeonBlocks.MONITOR)
                || state.isOf(NeonBlocks.GAMING_DESK)
                || state.isIn(NeonRegistries.APPLIANCES);
    }

    public static void link(World world, BlockPos origin) {
        if (world.isClient || !electronic(world.getBlockState(origin))) {
            return;
        }
        BlockPos nearest = null;
        int best = Integer.MAX_VALUE;
        for (BlockPos pos : BlockPos.iterate(origin.add(-8, -2, -8), origin.add(8, 2, 8))) {
            if (pos.equals(origin) || !electronic(world.getBlockState(pos))) {
                continue;
            }
            int dist = Math.abs(pos.getX() - origin.getX()) + Math.abs(pos.getY() - origin.getY()) + Math.abs(pos.getZ() - origin.getZ());
            if (dist < best && dist > 0) {
                best = dist;
                nearest = pos.toImmutable();
            }
        }
        if (nearest == null || best > 16) {
            return;
        }
        lay(world, origin, nearest);
    }

    private static void lay(World world, BlockPos from, BlockPos to) {
        BlockPos cursor = from;
        int guard = 0;
        while ((cursor.getX() != to.getX() || cursor.getZ() != to.getZ()) && guard++ < 24) {
            Direction step = cursor.getX() != to.getX()
                    ? (to.getX() > cursor.getX() ? Direction.EAST : Direction.WEST)
                    : (to.getZ() > cursor.getZ() ? Direction.SOUTH : Direction.NORTH);
            cursor = cursor.offset(step);
            BlockPos floor = cursor.down();
            BlockState here = world.getBlockState(cursor);
            if ((here.isAir() || here.isOf(Blocks.REDSTONE_WIRE)) && world.getBlockState(floor).isSolidBlock(world, floor)) {
                world.setBlockState(cursor, Blocks.REDSTONE_WIRE.getDefaultState());
            }
        }
    }
}
