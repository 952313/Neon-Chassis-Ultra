package dev.neonchassis;

import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.block.enums.BedPart;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.ItemPlacementContext;
import net.minecraft.item.ItemStack;
import net.minecraft.state.StateManager;
import net.minecraft.state.property.BooleanProperty;
import net.minecraft.state.property.EnumProperty;
import net.minecraft.state.property.Properties;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Direction;
import net.minecraft.world.World;
import org.jetbrains.annotations.Nullable;

/**
 * Bed-style two-block-wide furniture.
 *
 * New placements set WIDE=true and occupy the clicked cell (PART=FOOT, the
 * left half) plus the adjacent cell to the player's right (PART=HEAD, right
 * half). Both blockstates rotate their half model with FACING.
 *
 * Worlds from 1.6.2 and earlier have no WIDE property. BooleanProperty's
 * default is false, so those saved FOOT blocks become a scaled single-block
 * fallback and are never mistaken for half of a pair. Break and replace again
 * to get the new two-block version.
 */
public class WideFurnitureBlock extends Block {
    public static final BooleanProperty WIDE = BooleanProperty.of("wide");
    public static final EnumProperty<BedPart> PART = Properties.BED_PART;
    public static final EnumProperty<Direction> FACING = Properties.HORIZONTAL_FACING;

    public WideFurnitureBlock(Settings settings) {
        super(settings);
        setDefaultState(getDefaultState()
                .with(WIDE, false)
                .with(PART, BedPart.FOOT)
                .with(FACING, Direction.NORTH));
    }

    @Override
    protected void appendProperties(StateManager.Builder<Block, BlockState> builder) {
        builder.add(WIDE, PART, FACING);
    }

    @Override
    public @Nullable BlockState getPlacementState(ItemPlacementContext ctx) {
        Direction facing = ctx.getHorizontalPlayerFacing();
        BlockPos pos = ctx.getBlockPos();
        BlockPos companion = pos.offset(facing.rotateYClockwise());
        // Do not consume the item if the adjacent cell is occupied or outside
        // world limits: returning null cancels vanilla placement cleanly.
        if (!ctx.getWorld().getBlockState(companion).canReplace(ctx)) {
            return null;
        }
        return getDefaultState().with(WIDE, true).with(PART, BedPart.FOOT).with(FACING, facing);
    }

    @Override
    public void onPlaced(World world, BlockPos pos, BlockState state, @Nullable LivingEntity placer, ItemStack stack) {
        super.onPlaced(world, pos, state, placer, stack);
        if (!world.isClient && state.get(WIDE) && state.get(PART) == BedPart.FOOT) {
            BlockPos companion = other(pos, state);
            world.setBlockState(companion, state.with(PART, BedPart.HEAD), Block.NOTIFY_ALL);
        }
    }

    @Override
    public void onBreak(World world, BlockPos pos, BlockState state, PlayerEntity player) {
        if (!world.isClient && state.get(WIDE)) {
            BlockPos companion = other(pos, state);
            BlockState companionState = world.getBlockState(companion);
            if (companionState.isOf(this)
                    && companionState.get(WIDE)
                    && companionState.get(FACING) == state.get(FACING)
                    && companionState.get(PART) != state.get(PART)) {
                world.setBlockState(companion, Blocks.AIR.getDefaultState(), Block.NOTIFY_ALL | Block.SKIP_DROPS);
            }
        }
        super.onBreak(world, pos, state, player);
    }

    /** Position of the matching half; only meaningful for WIDE=true states. */
    public static BlockPos other(BlockPos pos, BlockState state) {
        Direction side = state.get(FACING).rotateYClockwise();
        return state.get(PART) == BedPart.FOOT ? pos.offset(side) : pos.offset(side.getOpposite());
    }

    public static BlockPos leftPos(BlockPos pos, BlockState state) {
        return state.get(PART) == BedPart.FOOT ? pos : other(pos, state);
    }
}
