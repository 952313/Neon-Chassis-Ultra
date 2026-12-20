package dev.neonchassis;

import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.itemgroup.v1.FabricItemGroup;
import net.fabricmc.fabric.api.networking.v1.PacketByteBufs;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.inventory.Inventory;
import net.minecraft.item.ItemGroup;
import net.minecraft.item.ItemStack;
import net.minecraft.network.PacketByteBuf;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.text.Text;
import net.minecraft.util.Identifier;

public class NeonChassis implements ModInitializer {
    public static final Identifier ASSEMBLY_ACTION = NeonRegistries.id("assembly_action");
    public static final Identifier ASSEMBLY_RESULT = NeonRegistries.id("assembly_result");
    public static final int ACTION_INSTALL = 0;
    public static final int ACTION_EJECT = 1;
    public static final int ACTION_CLEAR = 2;
    public static final int ACTION_ASSEMBLE = 3;
    public static ItemGroup GROUP;
    public static ItemGroup CASE_GROUP;

    @Override
    public void onInitialize() {
        NeonRegistries.register();
        GROUP = Registry.register(Registries.ITEM_GROUP, NeonRegistries.id("main"),
                FabricItemGroup.builder()
                        .displayName(Text.translatable("itemGroup.neonchassis"))
                        .icon(() -> new ItemStack(NeonBlocks.ASSEMBLY))
                        .entries((context, entries) -> {
                            entries.add(NeonBlocks.ASSEMBLY);
                            entries.add(NeonBlocks.GAMING_DESK);
                            entries.add(NeonBlocks.MONITOR);
                            entries.add(NeonBlocks.PC_CASE);
                            NeonRegistries.DECOR.values().forEach(entries::add);
                            NeonRegistries.PARTS.values().forEach(entries::add);
                            entries.add(NeonRegistries.OS_MODIFIER);
                        })
                        .build());
        // Named cases live in their own tab. Besides being easier to browse,
        // this avoids sharing a creative-tab entry set between the generic
        // BlockItem and multiple named BlockItems for the same block.
        CASE_GROUP = Registry.register(Registries.ITEM_GROUP, NeonRegistries.id("cases"),
                FabricItemGroup.builder()
                        .displayName(Text.translatable("itemGroup.neonchassis.cases"))
                        .icon(() -> new ItemStack(NeonRegistries.CASES.get("rog_hyperion")))
                        .entries((context, entries) -> NeonRegistries.CASES.values().forEach(entries::add))
                        .build());
        ServerPlayNetworking.registerGlobalReceiver(ASSEMBLY_ACTION, (server, player, handler, buf, response) -> {
            // All actions carry the same fixed header: action id, bay index, player slot.
            // Unused fields for an action are simply written as -1 by the client.
            int action = buf.readByte();
            int bay = buf.readInt();
            int playerSlot = buf.readInt();
            server.execute(() -> handleAction(player, action, bay, playerSlot));
        });
    }

    private static void handleAction(ServerPlayerEntity player, int action, int bay, int playerSlot) {
        if (!(player.currentScreenHandler instanceof AssemblyScreenHandler screen) || !screen.canUse(player)) {
            return;
        }
        Inventory bench = screen.getBenchInventory();
        AssemblyLogic.Result result = switch (action) {
            case ACTION_INSTALL -> AssemblyLogic.install(player, bench, bay, playerSlot);
            case ACTION_EJECT -> AssemblyLogic.eject(player, bench, bay);
            case ACTION_CLEAR -> AssemblyLogic.clear(player, bench);
            case ACTION_ASSEMBLE -> AssemblyLogic.assemble(player, bench);
            default -> new AssemblyLogic.Result(false, Text.literal("未知的组装台操作"));
        };
        if (bench instanceof AssemblyBenchBlockEntity entity) {
            entity.markDirty();
        }
        if (action == ACTION_ASSEMBLE) {
            player.sendMessage(result.message(), true);
        }
        boolean close = action == ACTION_ASSEMBLE && result.success();
        PacketByteBuf resultBuf = PacketByteBufs.create();
        resultBuf.writeBoolean(result.success());
        resultBuf.writeBoolean(close);
        resultBuf.writeString(result.message().getString(), 32767);
        ServerPlayNetworking.send(player, ASSEMBLY_RESULT, resultBuf);
        // Push the changed bay stacks to the open client view right away.
        screen.sendContentUpdates();
    }
}
