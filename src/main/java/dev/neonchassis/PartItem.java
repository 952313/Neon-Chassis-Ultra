package dev.neonchassis;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.item.TooltipContext;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;
import net.minecraft.world.World;
import org.jetbrains.annotations.Nullable;

public class PartItem extends Item {
    public final PartType type;
    public final String socket;
    public final int watts;
    public final int supply;
    /** Integrated NPU accelerator rating in TOPS; ordinary parts use zero. */
    public final int npu;
    public final boolean hasIgpu;
    public final boolean hasLpddr;
    public final boolean hasIntegratedCpu;
    /** Descriptive SoC / core names for tooltips; they do not affect matching by themselves. */
    public final String socName;
    public final String cpuDescription;
    public final String igpuName;
    /** Human-readable soldered memory preset shown when this board has no DIMM bay. */
    public final String memoryName;
    @Nullable public final BoardSlots boardSlots;

    /**
     * Optional hardware capabilities. Compatibility decisions use these explicit flags:
     * a GPU is optional when the CPU or mainboard provides an iGPU, and system RAM is
     * optional when the mainboard already has soldered LPDDR memory.
     */
    public record Features(
            boolean hasIgpu,
            boolean hasLpddr,
            boolean hasIntegratedCpu,
            @Nullable String socName,
            @Nullable String cpuDescription,
            @Nullable String igpuName,
            @Nullable String memoryName,
            @Nullable BoardSlots boardSlots) {
        public static final Features NONE = new Features(false, false, false, null, null, null, null, null);

        public static Features igpu() {
            return new Features(true, false, false, null, null, null, null, null);
        }

        public static Features board(BoardSlots slots) {
            return new Features(false, false, false, null, null, null, null, slots);
        }

        public static Features socBoard(
                String socName, String cpuDescription, String igpuName, boolean hasLpddr,
                @Nullable String memoryName, BoardSlots slots) {
            return new Features(true, hasLpddr, true, socName, cpuDescription, igpuName, memoryName, slots);
        }
    }

    public PartItem(Settings settings, PartType type, String socket, int watts, int supply) {
        this(settings, type, socket, watts, supply, 0);
    }

    public PartItem(Settings settings, PartType type, String socket, int watts, int supply, int npu) {
        this(settings, type, socket, watts, supply, npu, Features.NONE);
    }

    public PartItem(Settings settings, PartType type, String socket, int watts, int supply, int npu, Features features) {
        super(settings);
        this.type = type;
        this.socket = socket;
        this.watts = watts;
        this.supply = supply;
        this.npu = npu;
        this.hasIgpu = features.hasIgpu();
        this.hasLpddr = features.hasLpddr();
        this.hasIntegratedCpu = features.hasIntegratedCpu();
        this.socName = features.socName();
        this.cpuDescription = features.cpuDescription();
        this.igpuName = features.igpuName();
        this.memoryName = features.memoryName();
        this.boardSlots = features.boardSlots();
    }

    @Override
    public void appendTooltip(ItemStack stack, @Nullable World world, List<Text> tooltip, TooltipContext context) {
        super.appendTooltip(stack, world, tooltip, context);
        // The product name stays the item name (for example Orange Pi 4 Pro). The SoC,
        // core layout and iGPU are separate labelled fields so they never masquerade
        // as the product name or as one another.
        if (socName != null) {
            tooltip.add(Text.translatable("tooltip.neonchassis.soc", socName).formatted(Formatting.GOLD));
        }
        if (cpuDescription != null) {
            tooltip.add(Text.translatable("tooltip.neonchassis.cpu", cpuDescription).formatted(Formatting.GRAY));
        }
        if (hasIgpu) {
            Text value = igpuName != null
                    ? Text.literal(igpuName)
                    : Text.translatable("tooltip.neonchassis.igpu.builtin");
            tooltip.add(Text.translatable("tooltip.neonchassis.igpu", value).formatted(Formatting.GREEN));
        }
        if (type == PartType.CPU || npu > 0) {
            tooltip.add(Text.translatable("tooltip.neonchassis.npu", npu).formatted(Formatting.AQUA));
        }
        if (hasLpddr) {
            tooltip.add(Text.translatable("tooltip.neonchassis.lpddr",
                    memoryName != null ? memoryName : "LPDDR5").formatted(Formatting.LIGHT_PURPLE));
        }
        if (hasIntegratedCpu) {
            tooltip.add(Text.translatable("tooltip.neonchassis.integrated_board").formatted(Formatting.DARK_AQUA));
        }
        if (boardSlots != null) {
            List<String> available = new ArrayList<>();
            for (PartType bay : PartType.values()) {
                if (boardSlots.supports(bay)) {
                    available.add(Text.translatable("gui.neonchassis.type." + bay.name().toLowerCase()).getString());
                }
            }
            tooltip.add(Text.translatable("tooltip.neonchassis.board_slots", String.join(" / ", available))
                    .formatted(Formatting.GRAY));
        }
    }
}
