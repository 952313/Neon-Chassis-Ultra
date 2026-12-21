package dev.neonchassis;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.function.BiFunction;
import net.fabricmc.fabric.api.object.builder.v1.block.entity.FabricBlockEntityTypeBuilder;
import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.MapColor;
import net.minecraft.block.entity.BlockEntityType;
import net.minecraft.entity.LivingEntity;
import net.minecraft.item.BlockItem;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.registry.tag.TagKey;
import net.minecraft.sound.BlockSoundGroup;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.World;
import org.jetbrains.annotations.Nullable;

public final class NeonRegistries {
    public static final String ID = "neonchassis";
    public static final TagKey<Block> APPLIANCES = TagKey.of(RegistryKeys.BLOCK, id("appliances"));
    public static final Map<String, Block> DECOR = new LinkedHashMap<>();
    public static final Map<String, PcCaseItem> CASES = new LinkedHashMap<>();
    public static final Map<String, PartItem> PARTS = new LinkedHashMap<>();
    public static Item OS_MODIFIER;
    public static BlockEntityType<PcCaseBlockEntity> PC_CASE_BE;
    public static BlockEntityType<AssemblyBenchBlockEntity> ASSEMBLY_BENCH_BE;
    public static net.minecraft.screen.ScreenHandlerType<AssemblyScreenHandler> ASSEMBLY;
    private static final PartItem.Features IGPU = PartItem.Features.igpu();
    /** Product name is Orange Pi 4 Pro; A733 is the SoC model, not the item name. */
    private static final PartItem.Features ORANGE_PI_4_PRO = PartItem.Features.socBoard(
            "Allwinner A733",
            "2 × Cortex-A76 + 6 × Cortex-A55",
            "Imagination BXM-4-64",
            true,
            "LPDDR5 12GB",
            BoardSlots.ORANGE_PI_4_PRO);
    private static final PartItem.Features BOARD_ROG_Z890 = PartItem.Features.board(BoardSlots.ROG_MAXIMUS_Z890_HERO);
    private static final PartItem.Features BOARD_ROG_X870E = PartItem.Features.board(BoardSlots.ROG_CROSSHAIR_X870E_HERO);
    private static final PartItem.Features BOARD_MSI_Z890 = PartItem.Features.board(BoardSlots.MSI_MEG_Z890_ACE);
    private static final PartItem.Features BOARD_MSI_B650 = PartItem.Features.board(BoardSlots.MSI_MAG_B650_TOMAHAWK_WIFI);
    private static final PartItem.Features BOARD_MSI_Z790 = PartItem.Features.board(BoardSlots.MSI_MPG_Z790_CARBON_WIFI);

    private NeonRegistries() {}

    public static Identifier id(String path) {
        return new Identifier(ID, path);
    }

    public static ItemStack createCaseStack(String caseId) {
        PcCaseItem item = CASES.get(caseId);
        if (item == null) {
            item = (PcCaseItem) Registries.ITEM.get(id("pc_case"));
        }
        return new ItemStack(item);
    }

    public static void register() {
        NeonBlocks.ASSEMBLY = registerBlock("assembly_bench", new NeonBlocks.AssemblyBenchBlock(NeonBlocks.decor(MapColor.BLACK, BlockSoundGroup.METAL)));
        NeonBlocks.GAMING_DESK = registerBlock("gaming_desk", new NeonBlocks.GamingDeskBlock(NeonBlocks.decor(MapColor.BLACK, BlockSoundGroup.WOOD)) {
            @Override
            public void onPlaced(World world, BlockPos pos, BlockState state, @Nullable LivingEntity placer, ItemStack stack) {
                super.onPlaced(world, pos, state, placer, stack);
                WireLinker.link(world, pos);
            }
        });
        NeonBlocks.MONITOR = registerBlock("monitor", new NeonBlocks.MonitorBlock(NeonBlocks.decor(MapColor.BLACK, BlockSoundGroup.METAL)) {
            @Override
            public void onPlaced(World world, BlockPos pos, BlockState state, @Nullable LivingEntity placer, ItemStack stack) {
                super.onPlaced(world, pos, state, placer, stack);
                WireLinker.link(world, pos);
            }
        });
        NeonBlocks.PC_CASE = registerBlock("pc_case", new NeonBlocks.PcCaseBlock(NeonBlocks.decor(MapColor.BLACK, BlockSoundGroup.METAL)) {
            @Override
            public void onPlaced(World world, BlockPos pos, BlockState state, @Nullable LivingEntity placer, ItemStack stack) {
                super.onPlaced(world, pos, state, placer, stack);
                WireLinker.link(world, pos);
            }
        }, PcCaseItem::new);
        PC_CASE_BE = Registry.register(Registries.BLOCK_ENTITY_TYPE, id("pc_case"),
                FabricBlockEntityTypeBuilder.create(PcCaseBlockEntity::new, NeonBlocks.PC_CASE).build());
        ASSEMBLY_BENCH_BE = Registry.register(Registries.BLOCK_ENTITY_TYPE, id("assembly_bench"),
                FabricBlockEntityTypeBuilder.create(AssemblyBenchBlockEntity::new, NeonBlocks.ASSEMBLY).build());
        registerCase("rog_hyperion");
        registerCase("rog_helios");
        registerCase("rog_mesh");
        registerCase("corsair_4000d");
        registerCase("lian_li_o11d");
        registerCase("fractal_north");
        registerCase("nzxt_h5_flow");
        registerCase("cooler_master_nr200p");

        DECOR.put("sofa", registerBlock("sofa",
                new WideFurnitureBlock(NeonBlocks.decor(MapColor.TERRACOTTA_RED, BlockSoundGroup.WOOD))));
        decor("bed", MapColor.WHITE_GRAY, false);
        decor("bookshelf", MapColor.OAK_TAN, false);
        decor("floor_lamp", MapColor.GOLD, true);
        decor("plant", MapColor.DARK_GREEN, false);
        decor("rug", MapColor.RED, false);
        decor("chair", MapColor.OAK_TAN, false);
        DECOR.put("dining_table", registerBlock("dining_table",
                new WideFurnitureBlock(NeonBlocks.decor(MapColor.SPRUCE_BROWN, BlockSoundGroup.WOOD))));
        decor("wardrobe", MapColor.BROWN, false);
        decor("wall_clock", MapColor.WHITE_GRAY, false);
        decor("fridge", MapColor.LIGHT_BLUE, true);
        decor("tv", MapColor.BLACK, true);
        decor("microwave", MapColor.IRON_GRAY, true);
        decor("washer", MapColor.WHITE_GRAY, true);
        decor("coffee_machine", MapColor.BROWN, true);
        decor("air_conditioner", MapColor.LIGHT_GRAY, true);
        decor("keyboard", MapColor.BLACK, true);
        decor("mouse", MapColor.BLACK, true);
        decor("headset", MapColor.PURPLE, true);

        // Slot availability is explicit per mainboard (researched official specs: docs/BOARD_SLOTS.md).
        part("rog_z890", PartType.BOARD, "LGA1851", 35, 0, 0, BOARD_ROG_Z890);
        part("rog_x870e", PartType.BOARD, "AM5", 32, 0, 0, BOARD_ROG_X870E);
        part("msi_z890", PartType.BOARD, "LGA1851", 30, 0, 0, BOARD_MSI_Z890);
        part("msi_b650", PartType.BOARD, "AM5", 22, 0, 0, BOARD_MSI_B650);
        part("msi_z790", PartType.BOARD, "LGA1700", 28, 0, 0, BOARD_MSI_Z790);
        // The single-board computer uses the BOARD bay, but its SoC already integrates
        // the CPU, iGPU and LPDDR5, so those desktop parts become optional (or CPU nil).
        part("orange_pi_4_pro", PartType.BOARD, null, 0, 0, 3, ORANGE_PI_4_PRO);
        part("amd_9950x", PartType.CPU, "AM5", 170, 0, 0, IGPU);
        part("amd_9800x3d", PartType.CPU, "AM5", 120, 0, 0, IGPU);
        part("intel_285k", PartType.CPU, "LGA1851", 250, 0, 13, IGPU);
        part("intel_14900k", PartType.CPU, "LGA1700", 253, 0, 0, IGPU);

        // Embedded AI / mobile AI PC processors added in 1.2.0. Their NPU
        // rating is the official NPU Peak TOPS (INT8) figure. Sockets are
        // platform-family gameplay assignments so they fit the existing rigs.
        part("amd_x199i", PartType.CPU, "AM5", 55, 0, 50, IGPU);
        part("amd_x199", PartType.CPU, "AM5", 55, 0, 50, IGPU);
        part("amd_x188i", PartType.CPU, "AM5", 55, 0, 50, IGPU);
        part("amd_x188", PartType.CPU, "AM5", 55, 0, 50, IGPU);
        part("amd_x168i", PartType.CPU, "AM5", 55, 0, 50, IGPU);
        part("amd_x168", PartType.CPU, "AM5", 55, 0, 50, IGPU);
        part("intel_ultra_x9_388h", PartType.CPU, "LGA1851", 80, 0, 50, IGPU);
        part("intel_ultra_x9_378h", PartType.CPU, "LGA1851", 80, 0, 50, IGPU);
        part("intel_ultra_x7_368h", PartType.CPU, "LGA1851", 80, 0, 50, IGPU);
        part("intel_ultra_x7_358h", PartType.CPU, "LGA1851", 80, 0, 50, IGPU);
        part("intel_ultra_x7_358hr", PartType.CPU, "LGA1851", 45, 0, 50, IGPU);
        part("nvidia_5090", PartType.GPU, null, 575, 0);
        part("nvidia_5080", PartType.GPU, null, 360, 0);
        part("nvidia_5070_ti", PartType.GPU, null, 300, 0);
        part("nvidia_5070", PartType.GPU, null, 250, 0);
        part("nvidia_5060_ti_16g", PartType.GPU, null, 180, 0);
        part("nvidia_5060_ti_8g", PartType.GPU, null, 180, 0);
        part("nvidia_5060", PartType.GPU, null, 145, 0);
        part("nvidia_5050", PartType.GPU, null, 130, 0);
        part("nvidia_rtx_pro_6000", PartType.GPU, null, 600, 0);
        part("nvidia_4080s", PartType.GPU, null, 320, 0);
        part("amd_7900xtx", PartType.GPU, null, 355, 0);
        part("ddr5_6000", PartType.RAM, null, 12, 0);
        part("ddr5_7200", PartType.RAM, null, 16, 0);
        part("ddr5_5600", PartType.RAM, null, 10, 0);
        part("rog_ryujin", PartType.COOLER, null, 18, 0);
        part("rog_lc280", PartType.COOLER, null, 14, 0);
        part("rog_fans", PartType.COOLER, null, 8, 0);
        part("rog_thor1200", PartType.PSU, null, 0, 1200);
        part("rog_strix850", PartType.PSU, null, 0, 850);
        part("msi_ai1300", PartType.PSU, null, 0, 1300);
        part("nvme_4t", PartType.STORAGE, null, 8, 0);
        part("nvme_2t", PartType.STORAGE, null, 6, 0);
        // Removable TF/microSD line on the TF bay. Capacities are item metadata;
        // placement is gated by each mainboard's BoardSlots (currently Orange Pi only).
        tf(8);
        tf(16);
        tf(32);
        tf(64);
        tf(128);
        tf(256);
        tf(512);
        tf(1024);
        tf(2048);

        OS_MODIFIER = Registry.register(Registries.ITEM, id("os_modifier"), new OsModifierItem(new Item.Settings().maxCount(1)));
        ASSEMBLY = Registry.register(Registries.SCREEN_HANDLER, id("assembly"),
                new net.minecraft.screen.ScreenHandlerType<>(AssemblyScreenHandler::new, net.minecraft.resource.featuretoggle.FeatureFlags.VANILLA_FEATURES));
    }

    private static void decor(String name, MapColor color, boolean wired) {
        Block block = wired
                ? new Block(NeonBlocks.decor(color, BlockSoundGroup.METAL)) {
                    @Override
                    public void onPlaced(World world, BlockPos pos, BlockState state, @Nullable LivingEntity placer, ItemStack stack) {
                        super.onPlaced(world, pos, state, placer, stack);
                        WireLinker.link(world, pos);
                    }
                }
                : new Block(NeonBlocks.decor(color, BlockSoundGroup.WOOD));
        DECOR.put(name, registerBlock(name, block));
    }

    private static Block registerBlock(String name, Block block) {
        return registerBlock(name, block, BlockItem::new);
    }

    private static Block registerBlock(String name, Block block, BiFunction<Block, Item.Settings, ? extends Item> itemFactory) {
        Registry.register(Registries.BLOCK, id(name), block);
        Registry.register(Registries.ITEM, id(name), itemFactory.apply(block, new Item.Settings()));
        return block;
    }

    private static void registerCase(String name) {
        PcCaseItem item = new PcCaseItem(NeonBlocks.PC_CASE, new Item.Settings(), name);
        Registry.register(Registries.ITEM, id(name), item);
        CASES.put(name, item);
    }

    private static void part(String name, PartType type, String socket, int watts, int supply) {
        part(name, type, socket, watts, supply, 0);
    }

    private static void part(String name, PartType type, String socket, int watts, int supply, int npu) {
        part(name, type, socket, watts, supply, npu, PartItem.Features.NONE);
    }

    private static void part(String name, PartType type, String socket, int watts, int supply, int npu, PartItem.Features features) {
        PartItem item = new PartItem(new Item.Settings().maxCount(16), type, socket, watts, supply, npu, features);
        Registry.register(Registries.ITEM, id(name), item);
        PARTS.put(name, item);
    }

    private static void tf(int capacityGb) {
        TfCardItem item = new TfCardItem(new Item.Settings().maxCount(16), capacityGb);
        Registry.register(Registries.ITEM, id("tf_" + capacityGb + "g"), item);
        PARTS.put("tf_" + capacityGb + "g", item);
    }
}
