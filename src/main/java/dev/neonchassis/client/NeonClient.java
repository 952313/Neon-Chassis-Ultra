package dev.neonchassis.client;

import dev.neonchassis.NeonRegistries;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.minecraft.client.gui.screen.ingame.HandledScreens;
import net.minecraft.item.ItemGroup;
import net.minecraft.resource.featuretoggle.FeatureFlags;

public class NeonClient implements ClientModInitializer {
    @Override
    public void onInitializeClient() {
        HandledScreens.register(NeonRegistries.ASSEMBLY, AssemblyScreen::new);
        ClientPlayNetworking.registerGlobalReceiver(dev.neonchassis.NeonChassis.ASSEMBLY_RESULT, (client, handler, buf, responseSender) -> {
            boolean success = buf.readBoolean();
            boolean close = buf.readBoolean();
            String message = buf.readString(32767);
            client.execute(() -> AssemblyScreen.receiveAssemblyResult(client, success, close, message));
        });
        if (Boolean.getBoolean("neonchassis.verifyCreative")) {
            ClientTickEvents.END_CLIENT_TICK.register(client -> {
                if (dev.neonchassis.NeonChassis.GROUP != null || dev.neonchassis.NeonChassis.CASE_GROUP != null) {
                    var context = new ItemGroup.DisplayContext(FeatureFlags.VANILLA_FEATURES, true, null);
                    if (dev.neonchassis.NeonChassis.GROUP != null) {
                        var group = dev.neonchassis.NeonChassis.GROUP;
                        dev.neonchassis.NeonChassis.GROUP = null;
                        group.updateEntries(context);
                        System.out.println("NEONCHASSIS_CREATIVE_VERIFY main=" + group.getDisplayStacks().size());
                    }
                    if (dev.neonchassis.NeonChassis.CASE_GROUP != null) {
                        var group = dev.neonchassis.NeonChassis.CASE_GROUP;
                        dev.neonchassis.NeonChassis.CASE_GROUP = null;
                        group.updateEntries(context);
                        System.out.println("NEONCHASSIS_CREATIVE_VERIFY cases=" + group.getDisplayStacks().size());
                    }
                }
            });
        }
    }
}
