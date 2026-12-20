package dev.neonchassis.client;

import dev.neonchassis.AssemblyLogic;
import dev.neonchassis.AssemblyScreenHandler;
import dev.neonchassis.NeonChassis;
import dev.neonchassis.NeonRegistries;
import dev.neonchassis.PartItem;
import dev.neonchassis.PartType;
import dev.neonchassis.PcCaseItem;
import dev.neonchassis.TfCardItem;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.networking.v1.PacketByteBufs;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.ingame.HandledScreen;
import net.minecraft.entity.player.PlayerInventory;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.network.PacketByteBuf;
import net.minecraft.text.Text;
import net.minecraft.util.Identifier;
import org.joml.Quaternionf;
import org.jetbrains.annotations.Nullable;

/**
 * Original dark-neon PC builder console.
 *
 * Components are no longer selected by remembering player inventory indexes.
 * The ten bays shown here are the synced contents of the persistent bench block
 * entity. Rows the installed board does not physically have stay visible in red
 * as read-only references (including soldered CPU/GPU/memory); only real bays
 * accept clicks. Closing the screen leaves every bay untouched on the bench.
 */
public class AssemblyScreen extends HandledScreen<AssemblyScreenHandler> {
    private static final int PANEL_W = 420;
    private static final int PANEL_H = 240;
    private static final Identifier TEXTURE = new Identifier(NeonRegistries.ID, "textures/gui/assembly.png");
    private static final int LEFT_X = 11;
    private static final int LEFT_ROW_W = 168;
    private static final int VALUE_X = 78;
    private static final int VALUE_W = 100;
    // The full Imagination GPU name is wider than the normal value column; the
    // short "GPU" label leaves enough room to show it untruncated in red.
    private static final int LONG_VALUE_X = 54;
    private static final int LONG_VALUE_W = 124;
    private static final int ROW_Y = 29;
    private static final int ROW_STEP = 11;
    private static final int INV_X = 12;
    private static final int INV_Y = 151;
    private static final int SLOT_STEP = 17;
    private static final int CLEAR_X = 188;
    private static final int CLEAR_Y = 210;
    private static final int CLEAR_W = 66;
    private static final int BUILD_X = 319;
    private static final int BUILD_Y = 210;
    private static final int BUILD_W = 88;
    private static final int BUTTON_H = 17;
    private static final int DETAIL_W = 132;

    private int focus = PartType.BOARD.ordinal();
    private boolean awaiting;
    private String statusMessage = "";
    private boolean statusSuccess;

    public AssemblyScreen(AssemblyScreenHandler handler, PlayerInventory inventory, Text title) {
        super(handler, inventory, title);
        this.backgroundWidth = PANEL_W;
        this.backgroundHeight = PANEL_H;
    }

    @Override
    protected void init() {
        super.init();
        // On reopening a saved project, focus the board (or the first filled bay
        // from BOARD onward) so the right panel immediately shows useful details.
        PartType[] types = PartType.values();
        this.focus = PartType.BOARD.ordinal();
        for (int i = PartType.BOARD.ordinal(); i < types.length; i++) {
            if (!this.stackFor(types[i]).isEmpty()) {
                this.focus = i;
                break;
            }
        }
    }

    private ItemStack stackFor(PartType type) {
        return this.handler.getBenchStack(type);
    }

    private static String typeName(PartType type) {
        return Text.translatable("gui.neonchassis.type." + type.name().toLowerCase()).getString();
    }

    /** The installed board profile, or null while the BOARD bay is empty. */
    @Nullable
    private PartItem installedBoard() {
        ItemStack stack = this.stackFor(PartType.BOARD);
        if (stack.getItem() instanceof PartItem part && part.type == PartType.BOARD && part.boardSlots != null) {
            return part;
        }
        return null;
    }

    /** CASE/BOARD always exist; all other rows require a real bay on the installed board. */
    private boolean rowAvailable(PartType type) {
        if (type == PartType.CASE || type == PartType.BOARD) {
            return true;
        }
        PartItem board = this.installedBoard();
        return board != null && board.boardSlots.supports(type);
    }

    /** Never leave keyboard/detail focus on a red read-only row. */
    private int usableFocus(PartType[] types) {
        if (this.focus >= 0 && this.focus < types.length && this.rowAvailable(types[this.focus])) {
            return this.focus;
        }
        this.focus = PartType.BOARD.ordinal();
        return this.focus;
    }

    /** Soldered hardware shown in a non-expandable row instead of a misleading EMPTY. */
    @Nullable
    private static String onboardValue(PartType type, PartItem board) {
        if (type == PartType.CPU && board.hasIntegratedCpu) {
            return board.socName;
        }
        if (type == PartType.GPU && board.hasIgpu) {
            return board.igpuName;
        }
        if (type == PartType.RAM && board.hasLpddr) {
            return board.memoryName;
        }
        return null;
    }

    private void rejectInstall(PartType bay) {
        PartItem board = this.installedBoard();
        this.statusSuccess = false;
        this.statusMessage = board == null
                ? Text.translatable("message.neonchassis.board_first").getString()
                : AssemblyLogic.denialMessage(board, bay);
    }

    private static Identifier iconTexture(ItemStack stack) {
        Item item = stack.getItem();
        Identifier id = net.minecraft.registry.Registries.ITEM.getId(item);
        return new Identifier(id.getNamespace(), "textures/item/" + id.getPath() + ".png");
    }

    private void drawHighResIcon(DrawContext context, ItemStack stack, int ix, int iy, int size) {
        if (stack.isEmpty()) {
            return;
        }
        Identifier icon = iconTexture(stack);
        context.drawTexture(icon, ix, iy, 0.0F, 0.0F, size, size, size, size);
    }

    private static int inventoryIndex(int row, int column) {
        return row < 3 ? 9 + row * 9 + column : column;
    }

    private static int inventoryScreenY(int row) {
        return INV_Y + row * SLOT_STEP + (row == 3 ? 2 : 0);
    }

    private int hoveredInventorySlot(double mouseX, double mouseY) {
        for (int row = 0; row < 4; row++) {
            for (int col = 0; col < 9; col++) {
                double sx = this.x + INV_X + col * SLOT_STEP;
                double sy = this.y + inventoryScreenY(row);
                if (mouseX >= sx && mouseX < sx + 17 && mouseY >= sy && mouseY < sy + 17) {
                    return inventoryIndex(row, col);
                }
            }
        }
        return -1;
    }

    private void sendAction(int action, int bay, int playerSlot) {
        if (this.awaiting) {
            return;
        }
        this.awaiting = true;
        this.statusSuccess = false;
        this.statusMessage = Text.translatable(action == NeonChassis.ACTION_ASSEMBLE
                ? "gui.neonchassis.assembling" : "gui.neonchassis.working").getString();
        PacketByteBuf buf = PacketByteBufs.create();
        buf.writeByte(action);
        buf.writeInt(bay);
        buf.writeInt(playerSlot);
        ClientPlayNetworking.send(NeonChassis.ASSEMBLY_ACTION, buf);
    }

    /** Called on the client render thread when the server reports an action outcome. */
    public static void receiveAssemblyResult(MinecraftClient client, boolean success, boolean close, String message) {
        if (!(client.currentScreen instanceof AssemblyScreen screen)) {
            return;
        }
        screen.awaiting = false;
        screen.statusSuccess = success;
        screen.statusMessage = message;
        if (success && close) {
            if (client.player != null) {
                client.player.sendMessage(Text.literal(message), false);
            }
            client.setScreen(null);
        }
    }

    private void drawBuildPreview(DrawContext context, ItemStack caseStack, PartType[] types) {
        context.fill(193, 48, 271, 130, 0xDD0A1420);
        context.drawBorder(193, 48, 78, 82, 0xFF2B6177);
        context.fill(196, 51, 268, 53, 0xFF1D4558);
        if (!caseStack.isEmpty()) {
            // The stored case is a real 3D item model. Rotate it slowly on a GUI
            // turntable; it stays visible when the project is reopened after leaving.
            float angle = (float) Math.sin(System.nanoTime() / 1_600_000_000.0) * 0.28F;
            context.getMatrices().push();
            context.getMatrices().translate(232.0, 91.0, 140.0);
            context.getMatrices().multiply(new Quaternionf().rotationY(angle));
            context.getMatrices().scale(3.55F, 3.55F, 3.55F);
            // DrawContext.drawItem adds its own +150 Z translation. Cancel it in
            // this scaled/rotated matrix; otherwise that Z offset is turned into a
            // large X orbit and the model swings across the whole console instead
            // of staying inside the preview frame.
            context.getMatrices().translate(0.0, 0.0, -150.0);
            context.drawItem(caseStack, -8, -8);
            context.getMatrices().pop();
        }
        int installed = 0;
        int bayCount = 0;
        for (PartType type : types) {
            if (type != PartType.CASE && this.rowAvailable(type)) {
                bayCount++;
                if (!this.stackFor(type).isEmpty()) {
                    installed++;
                }
            }
        }
        context.drawText(this.textRenderer, "已装 " + installed + "/" + bayCount + "  ·  3D", 195, 132, 0xFF7FAFC2, false);
    }

    @Override
    protected void drawBackground(DrawContext context, float delta, int mouseX, int mouseY) {
        context.drawTexture(TEXTURE, this.x, this.y, 0.0F, 0.0F, PANEL_W, PANEL_H, PANEL_W, PANEL_H);
    }

    private void drawDetail(DrawContext context, String text, int line, int color) {
        context.drawText(this.textRenderer, this.textRenderer.trimToWidth(text, DETAIL_W), 274, line, color, false);
    }

    @Override
    protected void drawForeground(DrawContext context, int mouseX, int mouseY) {
        PartType[] types = PartType.values();
        int activeFocus = this.usableFocus(types);
        PartItem board = this.installedBoard();
        PlayerInventory inventory = this.client != null && this.client.player != null
                ? this.client.player.getInventory() : null;
        int relMouseX = mouseX - this.x;
        int relMouseY = mouseY - this.y;

        // Header.
        context.drawText(this.textRenderer, this.title.getString() + "  //  NEON ASSEMBLY", 14, 7, 0xFFFF7A3D, false);
        String consoleVersion = "BUILD CONSOLE 1.6.2";
        context.drawText(this.textRenderer, consoleVersion, 413 - this.textRenderer.getWidth(consoleVersion), 7, 0xFF52C7D8, false);
        if (!this.statusMessage.isEmpty()) {
            int statusColor = this.awaiting ? 0xFFFFD166 : this.statusSuccess ? 0xFF61E6A4 : 0xFFFF6666;
            context.drawText(this.textRenderer, this.textRenderer.trimToWidth(this.statusMessage, 214), 192, 19, statusColor, false);
        }

        // Left: all ten rows stay visible. Bays absent on the installed board are red,
        // read-only references; soldered CPU/GPU/memory replace their EMPTY placeholder.
        for (int i = 0; i < types.length; i++) {
            PartType type = types[i];
            int ry = ROW_Y + i * ROW_STEP;
            boolean available = this.rowAvailable(type);
            boolean active = available && i == activeFocus;
            int rowFill = !available ? 0x991D1016 : active ? 0xEE153447 : 0x99101A28;
            context.fill(LEFT_X, ry - 1, LEFT_X + LEFT_ROW_W, ry + 11, rowFill);
            if (active) {
                context.drawBorder(LEFT_X, ry - 1, LEFT_ROW_W + 1, 13, 0xFF27C6DE);
            }
            ItemStack stack = this.stackFor(type);
            int labelColor = !available ? 0xFFFF6666 : active ? 0xFF7DEBFA : 0xFF9BAFC2;
            context.drawText(this.textRenderer, typeName(type), 29, ry + 2, labelColor, false);
            String value;
            int valueColor;
            int valueX = VALUE_X;
            if (!available) {
                if (!stack.isEmpty()) {
                    value = this.textRenderer.trimToWidth(stack.getName().getString(), VALUE_W);
                } else {
                    String onboard = board != null ? onboardValue(type, board) : null;
                    if (onboard != null) {
                        int valueWidth = VALUE_W;
                        if (type == PartType.GPU) {
                            valueX = LONG_VALUE_X;
                            valueWidth = LONG_VALUE_W;
                        }
                        value = this.textRenderer.trimToWidth(onboard, valueWidth);
                    } else {
                        value = Text.translatable(board == null
                                ? "gui.neonchassis.awaiting_board" : "gui.neonchassis.unavailable").getString();
                    }
                }
                valueColor = 0xFFFF6666;
            } else if (stack.isEmpty()) {
                value = Text.translatable("gui.neonchassis.empty").getString();
                valueColor = 0xFF586A7C;
            } else {
                value = this.textRenderer.trimToWidth(stack.getName().getString(), VALUE_W);
                valueColor = 0xFFF2F6FA;
            }
            context.drawText(this.textRenderer, value, valueX, ry + 2, valueColor, false);
            if (!stack.isEmpty()) {
                this.drawHighResIcon(context, stack, 13, ry, 11);
            }
        }
        context.drawText(this.textRenderer, Text.translatable("gui.neonchassis.backpack").getString(), INV_X, 140, 0xFF56C9DA, false);

        // Bottom-left: the actual player inventory, all 36 slots.
        int hovered = this.hoveredInventorySlot(mouseX, mouseY);
        for (int row = 0; row < 4; row++) {
            for (int col = 0; col < 9; col++) {
                int index = inventoryIndex(row, col);
                int sx = INV_X + col * SLOT_STEP;
                int sy = inventoryScreenY(row);
                context.fill(sx, sy, sx + 17, sy + 17, row == 3 ? 0xFF122237 : 0xFF0E1929);
                context.drawBorder(sx, sy, 17, 17, index == hovered ? 0xFF42D7EB : 0xFF23394D);
                if (inventory != null) {
                    ItemStack stack = inventory.getStack(index);
                    if (!stack.isEmpty()) {
                        context.drawItem(stack, sx + 1, sy + 1);
                        context.drawItemInSlot(this.textRenderer, stack, sx + 1, sy + 1);
                    }
                }
            }
        }

        // Top-right: live rotating 3D case preview + focused part details.
        ItemStack focused = this.stackFor(types[activeFocus]);
        ItemStack previewCase = this.stackFor(PartType.CASE);
        context.drawText(this.textRenderer, "3D BUILD PREVIEW", 194, 35, 0xFF56C9DA, false);
        this.drawBuildPreview(context, previewCase, types);
        if (focused.isEmpty()) {
            context.drawText(this.textRenderer, Text.translatable("gui.neonchassis.empty").getString(), 274, 60, 0xFF6D8296, false);
            context.drawText(this.textRenderer, "SELECT A PART", 274, 74, 0xFF40566A, false);
        } else {
            String name = this.textRenderer.trimToWidth(focused.getName().getString(), 134);
            context.drawText(this.textRenderer, name, 274, 52, 0xFFF5F8FB, false);
            int line = 65;
            if (focused.getItem() instanceof PartItem part) {
                if (part.socName != null) {
                    this.drawDetail(context, "SoC  " + part.socName, line, 0xFFFFD166);
                    line += 11;
                }
                if (part.cpuDescription != null) {
                    this.drawDetail(context, "CPU  " + part.cpuDescription, line, 0xFF9BB8CA);
                    line += 11;
                }
                if (part instanceof TfCardItem tf) {
                    this.drawDetail(context, Text.translatable("tooltip.neonchassis.tf_capacity", tf.capacityGb).getString(), line, 0xFFFFD166);
                    line += 11;
                }
                if (part.socket != null) {
                    this.drawDetail(context, "接口  " + part.socket, line, 0xFF9BB8CA);
                    line += 11;
                }
                if (part.watts > 0) {
                    this.drawDetail(context, "功耗  " + part.watts + " W", line, 0xFF9BB8CA);
                    line += 11;
                }
                if (part.hasIgpu) {
                    String igpu = part.igpuName != null ? part.igpuName
                            : Text.translatable("tooltip.neonchassis.igpu.builtin").getString();
                    this.drawDetail(context, "iGPU  " + igpu, line, 0xFF61E6A4);
                    line += 11;
                }
                if (part.hasLpddr) {
                    this.drawDetail(context, Text.translatable("tooltip.neonchassis.lpddr",
                            part.memoryName != null ? part.memoryName : "LPDDR5").getString(), line, 0xFFD8A8FF);
                    line += 11;
                }
                this.drawDetail(context, "NPU  " + part.npu + " TOPS", line, part.npu > 0 ? 0xFFFFD166 : 0xFF7B8FA2);
            } else if (focused.getItem() instanceof PcCaseItem) {
                int npu = focused.hasNbt() && focused.getNbt() != null ? focused.getNbt().getInt("npu") : 0;
                this.drawDetail(context, "NPU  " + npu + " TOPS", line, npu > 0 ? 0xFFFFD166 : 0xFF7B8FA2);
            }
        }

        // Bottom-right live telemetry, computed by the very same rule code the server uses.
        AssemblyLogic.Inspection inspection = AssemblyLogic.inspect(this.handler.getBenchInventory());
        int draw = inspection.draw();
        int supply = inspection.supply();
        int npu = inspection.npu();
        context.drawText(this.textRenderer, "SYSTEM TELEMETRY  //  实时遥测", 190, 147, 0xFF56C9DA, false);
        context.drawText(this.textRenderer, "功耗  " + draw + " W", 190, 160, 0xFFE8F1F8, false);
        String supplyText = supply > 0 ? "/ " + supply + " W" : "/ -- W";
        int sw = this.textRenderer.getWidth(supplyText);
        context.drawText(this.textRenderer, supplyText, 406 - sw, 160, supply > 0 ? 0xFF97B5CA : 0xFF62788C, false);
        context.fill(190, 172, 406, 175, 0xFF132535);
        double limit = supply > 0 ? supply * 0.9 : 0.0;
        double ratio = limit > 0.0 ? Math.min(1.0, draw / limit) : 0.0;
        int barColor = limit <= 0.0 ? 0xFF3B5368 : (draw > limit ? 0xFFFF5252 : 0xFF25D6E8);
        if (ratio > 0.0) {
            context.fill(190, 172, 190 + (int) Math.round(216 * ratio), 175, barColor);
        }
        context.drawText(this.textRenderer, "NPU  " + npu + " TOPS", 190, 180, npu > 0 ? 0xFFFFD166 : 0xFF8195A8, false);
        StringBuilder features = new StringBuilder();
        if (inspection.hasIgpu() && !inspection.hasGpu()) {
            features.append("iGPU");
        }
        if (inspection.hasLpddr()) {
            if (features.length() > 0) {
                features.append(" · ");
            }
            features.append("LPDDR");
        }
        if (features.length() > 0) {
            String label = features.toString();
            context.drawText(this.textRenderer, label, 406 - this.textRenderer.getWidth(label), 180, 0xFF61E6A4, false);
        }
        String socket;
        int socketColor;
        if (inspection.integratedBoard()) {
            String soc = inspection.board().socName != null ? inspection.board().socName : "INTEGRATED";
            socket = "SoC  " + soc;
            socketColor = 0xFFFFD166;
        } else if (inspection.boardSocket() == null || inspection.cpuSocket() == null) {
            socket = "SOCKET  " + (inspection.boardSocket() != null ? inspection.boardSocket()
                    : inspection.cpuSocket() != null ? inspection.cpuSocket() : "--") + " / --";
            socketColor = 0xFF8195A8;
        } else if (inspection.boardSocket().equals(inspection.cpuSocket())) {
            socket = "SOCKET  " + inspection.boardSocket() + "  /  MATCH";
            socketColor = 0xFF61E6A4;
        } else {
            socket = "SOCKET  " + inspection.boardSocket() + " != " + inspection.cpuSocket();
            socketColor = 0xFFFF6666;
        }
        context.drawText(this.textRenderer, socket, 190, 193, socketColor, false);

        // Original styled buttons (no vanilla ButtonWidget chrome).
        boolean clearHover = relMouseX >= CLEAR_X && relMouseX < CLEAR_X + CLEAR_W
                && relMouseY >= CLEAR_Y && relMouseY < CLEAR_Y + BUTTON_H;
        context.fill(CLEAR_X, CLEAR_Y, CLEAR_X + CLEAR_W, CLEAR_Y + BUTTON_H, clearHover ? 0xFF1D4257 : 0xFF132B3B);
        context.drawBorder(CLEAR_X, CLEAR_Y, CLEAR_W, BUTTON_H, clearHover ? 0xFF63E2F4 : 0xFF2D7089);
        String clear = Text.translatable("gui.neonchassis.clear").getString();
        context.drawText(this.textRenderer, clear, CLEAR_X + (CLEAR_W - this.textRenderer.getWidth(clear)) / 2, CLEAR_Y + 4, 0xFFD6F6FF, false);

        boolean buildHover = !this.awaiting && relMouseX >= BUILD_X && relMouseX < BUILD_X + BUILD_W
                && relMouseY >= BUILD_Y && relMouseY < BUILD_Y + BUTTON_H;
        context.fill(BUILD_X, BUILD_Y, BUILD_X + BUILD_W, BUILD_Y + BUTTON_H, buildHover ? 0xFFFF8A46 : 0xFFE75A24);
        context.drawBorder(BUILD_X, BUILD_Y, BUILD_W, BUTTON_H, buildHover ? 0xFFFFE6C7 : 0xFFFF9A5C);
        String build = Text.translatable(this.awaiting ? "gui.neonchassis.assembling" : "gui.neonchassis.assemble").getString();
        context.drawText(this.textRenderer, build, BUILD_X + (BUILD_W - this.textRenderer.getWidth(build)) / 2, BUILD_Y + 4, 0xFFFFFFFF, false);
    }

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        if (button != 0) {
            return super.mouseClicked(mouseX, mouseY, button);
        }
        if (this.awaiting) {
            return true;
        }
        double rx = mouseX - this.x;
        double ry = mouseY - this.y;

        // Clicking a compatible player inventory stack moves one item to its bench bay.
        int invSlot = this.hoveredInventorySlot(mouseX, mouseY);
        if (invSlot >= 0) {
            if (this.client == null || this.client.player == null) {
                return true;
            }
            ItemStack stack = this.client.player.getInventory().getStack(invSlot);
            if (stack.isEmpty()) {
                return true;
            }
            if (stack.getItem() instanceof PartItem part && part.type != PartType.CASE) {
                if (!this.rowAvailable(part.type)) {
                    this.rejectInstall(part.type);
                    return true;
                }
                int bay;
                if (part.type == PartType.RAM) {
                    if (this.stackFor(PartType.RAM).isEmpty()) {
                        bay = PartType.RAM.ordinal();
                    } else if (this.rowAvailable(PartType.RAM2) && this.stackFor(PartType.RAM2).isEmpty()) {
                        bay = PartType.RAM2.ordinal();
                    } else {
                        this.focus = PartType.RAM.ordinal();
                        this.statusSuccess = false;
                        this.statusMessage = Text.translatable("message.neonchassis.ram_full").getString();
                        return true;
                    }
                } else {
                    bay = part.type.ordinal();
                }
                if (!this.rowAvailable(PartType.values()[bay])) {
                    this.rejectInstall(PartType.values()[bay]);
                    return true;
                }
                this.focus = bay;
                if (!this.stackFor(PartType.values()[bay]).isEmpty()) {
                    this.statusSuccess = false;
                    this.statusMessage = Text.translatable("message.neonchassis.bay_full").getString();
                    return true;
                }
                this.sendAction(NeonChassis.ACTION_INSTALL, bay, invSlot);
            } else if (stack.getItem() instanceof PcCaseItem) {
                this.focus = PartType.CASE.ordinal();
                if (!this.stackFor(PartType.CASE).isEmpty()) {
                    this.statusSuccess = false;
                    this.statusMessage = Text.translatable("message.neonchassis.bay_full").getString();
                    return true;
                }
                this.sendAction(NeonChassis.ACTION_INSTALL, PartType.CASE.ordinal(), invSlot);
            } else {
                this.statusSuccess = false;
                this.statusMessage = Text.translatable("message.neonchassis.not_installable").getString();
            }
            return true;
        }

        // Click a filled, actually available bay to take its item back; clicking an
        // empty available row only focuses it. Red read-only rows swallow the click.
        for (int i = 0; i < PartType.values().length; i++) {
            int top = ROW_Y + i * ROW_STEP - 1;
            if (rx >= LEFT_X && rx <= LEFT_X + LEFT_ROW_W && ry >= top && ry <= top + 13) {
                if (!this.rowAvailable(PartType.values()[i])) {
                    return true;
                }
                this.focus = i;
                if (!this.stackFor(PartType.values()[i]).isEmpty()) {
                    this.sendAction(NeonChassis.ACTION_EJECT, i, -1);
                }
                return true;
            }
        }
        if (rx >= CLEAR_X && rx < CLEAR_X + CLEAR_W && ry >= CLEAR_Y && ry < CLEAR_Y + BUTTON_H) {
            this.sendAction(NeonChassis.ACTION_CLEAR, -1, -1);
            return true;
        }
        if (rx >= BUILD_X && rx < BUILD_X + BUILD_W && ry >= BUILD_Y && ry < BUILD_Y + BUTTON_H) {
            this.sendAction(NeonChassis.ACTION_ASSEMBLE, -1, -1);
            return true;
        }
        return super.mouseClicked(mouseX, mouseY, button);
    }
}
