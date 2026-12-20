package dev.neonchassis;

import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.itemgroup.v1.FabricItemGroup;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.item.ItemGroup;
import net.minecraft.item.ItemStack;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.text.Text;
import net.minecraft.util.Identifier;

public class NeonChassis implements ModInitializer {
    public static final Identifier ASSEMBLE = NeonRegistries.id("assemble");
    public static final Identifier ASSEMBLY_RESULT = NeonRegistries.id("assembly_result");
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
        ServerPlayNetworking.registerGlobalReceiver(ASSEMBLE, (server, player, handler, buf, response) -> {
            int[] slots = new int[PartType.values().length];
            for (int i = 0; i < slots.length; i++) {
                slots[i] = buf.readVarInt();
            }
            server.execute(() -> {
                if (player.currentScreenHandler instanceof AssemblyScreenHandler assembly) {
                    AssemblyLogic.Result result = AssemblyLogic.assemble(player, slots, assembly.getCaseSlot());
                    player.sendMessage(result.message(), true);
                    var resultBuf = net.fabricmc.fabric.api.networking.v1.PacketByteBufs.create();
                    resultBuf.writeBoolean(result.success());
                    resultBuf.writeString(result.message().getString(), 32767);
                    ServerPlayNetworking.send(player, ASSEMBLY_RESULT, resultBuf);
                }
            });
        });
    }
}
