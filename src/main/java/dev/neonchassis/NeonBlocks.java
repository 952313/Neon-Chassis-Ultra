package dev.neonchassis;

import net.minecraft.block.AbstractBlock;
import net.minecraft.block.Block;
import net.minecraft.block.BlockEntityProvider;
import net.minecraft.block.BlockState;
import net.minecraft.block.MapColor;
import net.minecraft.block.entity.BlockEntity;
import net.minecraft.block.enums.BedPart;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.ItemPlacementContext;
import net.minecraft.item.ItemStack;
import net.minecraft.sound.BlockSoundGroup;
import net.minecraft.state.StateManager;
import net.minecraft.state.property.EnumProperty;
import net.minecraft.state.property.Properties;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Hand;
import net.minecraft.util.ItemScatterer;
import net.minecraft.util.StringIdentifiable;
import net.minecraft.util.hit.BlockHitResult;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Direction;
import net.minecraft.world.World;
import org.jetbrains.annotations.Nullable;

public final class NeonBlocks {
    public static Block ASSEMBLY;
    public static Block GAMING_DESK;
    public static Block MONITOR;
    public static Block PC_CASE;

    private NeonBlocks() {}

    public static AbstractBlock.Settings decor(MapColor color, BlockSoundGroup sound) {
        // These blocks use non-full voxel models. Without nonOpaque(), the chunk
        // mesher treats them as full occluders and culls the top face of the block
        // beneath them, leaving a block-sized hole that shows the sky through the floor.
        return AbstractBlock.Settings.create().mapColor(color).strength(1.2f).sounds(sound).nonOpaque();
    }

    public enum Os implements StringIdentifiable {
        WIN11("win11"),
        WIN10("win10"),
        LINUX("linux"),
        MAC("mac");

        public static final EnumProperty<Os> PROPERTY = EnumProperty.of("os", Os.class);
        public final String id;

        Os(String id) {
            this.id = id;
        }

        @Override
        public String asString() {
            return id;
        }

        public Os next() {
            return values()[(ordinal() + 1) % values().length];
        }
    }

    public static final class AssemblyBenchBlock extends Block implements BlockEntityProvider {
        public AssemblyBenchBlock(Settings settings) {
            super(settings);
        }

        @Override
        public BlockEntity createBlockEntity(BlockPos pos, BlockState state) {
            return new AssemblyBenchBlockEntity(pos, state);
        }

        @Override
        public ActionResult onUse(BlockState state, World world, BlockPos pos, PlayerEntity player, Hand hand, BlockHitResult hit) {
            if (world.isClient) {
                return ActionResult.SUCCESS;
            }
            if (!(world.getBlockEntity(pos) instanceof AssemblyBenchBlockEntity bench)) {
                return ActionResult.PASS;
            }
            ItemStack storedCase = bench.getStack(PartType.CASE.ordinal());
            if (storedCase.isEmpty()) {
                ItemStack held = player.getStackInHand(hand);
                if (hand != Hand.MAIN_HAND || !AssemblyOpener.isCase(held)) {
                    player.sendMessage(net.minecraft.text.Text.translatable("message.neonchassis.bench_needs_case"), true);
                    return ActionResult.CONSUME;
                }
                // Opening a fresh project seats exactly one held case on the bench.
                // From then on the project (including its case) lives in the block entity.
                bench.setStack(PartType.CASE.ordinal(), held.copyWithCount(1));
                held.decrement(1);
                if (held.isEmpty()) {
                    player.setStackInHand(hand, ItemStack.EMPTY);
                }
                player.getInventory().markDirty();
            }
            AssemblyOpener.open(world, player, bench);
            return ActionResult.CONSUME;
        }

        @Override
        public void onStateReplaced(BlockState state, World world, BlockPos pos, BlockState newState, boolean moved) {
            if (!state.isOf(newState.getBlock()) && world.getBlockEntity(pos) instanceof AssemblyBenchBlockEntity bench) {
                if (!world.isClient) {
                    ItemScatterer.spawn(world, pos, bench);
                    bench.clear();
                }
            }
            super.onStateReplaced(state, world, pos, newState, moved);
        }
    }

    public static class GamingDeskBlock extends Block {
        public static final EnumProperty<BedPart> PART = Properties.BED_PART;
        public static final EnumProperty<Direction> FACING = Properties.HORIZONTAL_FACING;

        public GamingDeskBlock(Settings settings) {
            super(settings);
            setDefaultState(getDefaultState().with(PART, BedPart.FOOT).with(FACING, Direction.NORTH));
        }

        @Override
        protected void appendProperties(StateManager.Builder<Block, BlockState> builder) {
            builder.add(PART, FACING);
        }

        @Override
        public @Nullable BlockState getPlacementState(ItemPlacementContext ctx) {
            // 1.4.1: the desk is now a single self-contained block. Keeping the
            // legacy PART property makes existing worlds with two-part desk
            // states loadable; new placements never create a second block.
            return getDefaultState().with(FACING, ctx.getHorizontalPlayerFacing()).with(PART, BedPart.FOOT);
        }

        @Override
        public void onPlaced(World world, BlockPos pos, BlockState state, @Nullable LivingEntity placer, ItemStack stack) {
            super.onPlaced(world, pos, state, placer, stack);
        }

        @Override
        public void onBreak(World world, BlockPos pos, BlockState state, PlayerEntity player) {
            BlockPos other = other(pos, state);
            BlockState otherState = world.getBlockState(other);
            // Only remove the leftover HEAD half of a pre-1.4.1 two-block desk.
            // Two new independent FOOT desks placed next to each other are safe.
            if (otherState.isOf(this) && otherState.get(PART) == BedPart.HEAD) {
                world.setBlockState(other, net.minecraft.block.Blocks.AIR.getDefaultState(), Block.NOTIFY_ALL | Block.SKIP_DROPS);
            }
            super.onBreak(world, pos, state, player);
        }

        private static BlockPos other(BlockPos pos, BlockState state) {
            Direction side = state.get(FACING).rotateYClockwise();
            return state.get(PART) == BedPart.FOOT ? pos.offset(side) : pos.offset(side.getOpposite());
        }
    }

    public static class MonitorBlock extends Block {
        public MonitorBlock(Settings settings) {
            super(settings);
            setDefaultState(getDefaultState().with(Os.PROPERTY, Os.WIN11).with(Properties.HORIZONTAL_FACING, Direction.NORTH));
        }

        @Override
        protected void appendProperties(StateManager.Builder<Block, BlockState> builder) {
            builder.add(Os.PROPERTY, Properties.HORIZONTAL_FACING);
        }

        @Override
        public @Nullable BlockState getPlacementState(ItemPlacementContext ctx) {
            return getDefaultState().with(Properties.HORIZONTAL_FACING, ctx.getHorizontalPlayerFacing().getOpposite());
        }

        @Override
        public ActionResult onUse(BlockState state, World world, BlockPos pos, PlayerEntity player, Hand hand, BlockHitResult hit) {
            if (player.getStackInHand(hand).getItem() instanceof OsModifierItem) {
                if (!world.isClient) {
                    world.setBlockState(pos, state.with(Os.PROPERTY, state.get(Os.PROPERTY).next()), Block.NOTIFY_ALL);
                }
                return ActionResult.SUCCESS;
            }
            return ActionResult.PASS;
        }
    }

    public static class PcCaseBlock extends Block implements net.minecraft.block.BlockEntityProvider {
        public PcCaseBlock(Settings settings) {
            super(settings);
            setDefaultState(getDefaultState().with(Properties.HORIZONTAL_FACING, Direction.NORTH));
        }

        @Override
        protected void appendProperties(StateManager.Builder<Block, BlockState> builder) {
            builder.add(Properties.HORIZONTAL_FACING);
        }

        @Override
        public @Nullable BlockState getPlacementState(ItemPlacementContext ctx) {
            return getDefaultState().with(Properties.HORIZONTAL_FACING, ctx.getHorizontalPlayerFacing().getOpposite());
        }

        @Override
        public net.minecraft.block.entity.BlockEntity createBlockEntity(BlockPos pos, BlockState state) {
            return new PcCaseBlockEntity(pos, state);
        }

        @Override
        public void onPlaced(World world, BlockPos pos, BlockState state, @Nullable LivingEntity placer, ItemStack stack) {
            super.onPlaced(world, pos, state, placer, stack);
            if (world.getBlockEntity(pos) instanceof PcCaseBlockEntity be) {
                if (stack.hasNbt()) {
                    be.data.copyFrom(stack.getNbt());
                }
                if (!be.data.contains("case", net.minecraft.nbt.NbtElement.STRING_TYPE) && stack.getItem() instanceof PcCaseItem pcCase) {
                    be.data.putString("case", pcCase.getCaseId());
                }
                be.markDirty();
            }
        }

        @Override
        public void onStateReplaced(BlockState state, World world, BlockPos pos, BlockState newState, boolean moved) {
            if (!state.isOf(newState.getBlock()) && world.getBlockEntity(pos) instanceof PcCaseBlockEntity be && !be.data.isEmpty()) {
                ItemStack stack = NeonRegistries.createCaseStack(be.data.getString("case"));
                stack.setNbt(be.data.copy());
                net.minecraft.block.Block.dropStack(world, pos, stack);
            }
            super.onStateReplaced(state, world, pos, newState, moved);
        }

        @Override
        public ItemStack getPickStack(net.minecraft.world.BlockView world, BlockPos pos, BlockState state) {
            ItemStack stack = super.getPickStack(world, pos, state);
            if (world.getBlockEntity(pos) instanceof PcCaseBlockEntity be && !be.data.isEmpty()) {
                stack = NeonRegistries.createCaseStack(be.data.getString("case"));
                stack.setNbt(be.data.copy());
            }
            return stack;
        }
    }
}
