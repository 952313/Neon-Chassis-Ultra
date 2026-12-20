package dev.neonchassis.client;

import dev.neonchassis.AssemblyScreenHandler;
import dev.neonchassis.NeonChassis;
import dev.neonchassis.NeonRegistries;
import dev.neonchassis.PartItem;
import dev.neonchassis.PartType;
import dev.neonchassis.PcCaseItem;
import java.util.Arrays;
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

/**
 * Original dark-neon PC builder console. The interaction pattern is inspired
 * by category bays + inventory selection + live stat readouts used by tactical
 * gun customization screens; no third-party textures or code are copied.
 */
public class AssemblyScreen extends HandledScreen<AssemblyScreenHandler> {
    private static final int PANEL_W = 420;
    private static final int PANEL_H = 240;
    private static final Identifier TEXTURE = new Identifier(NeonRegistries.ID, "textures/gui/assembly.png");
    private static final int LEFT_X = 11;
    private static final int ROW_Y = 31;
    private static final int ROW_STEP = 12;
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

    private final int[] selected = new int[PartType.values().length];
    private int focus;
    private boolean awaiting;
    private String statusMessage = "";
    private boolean statusSuccess;

    public AssemblyScreen(AssemblyScreenHandler handler, PlayerInventory inventory, Text title) {
        super(handler, inventory, title);
        this.backgroundWidth = PANEL_W;
        this.backgroundHeight = PANEL_H;
        Arrays.fill(this.selected, -1);
    }

    @Override
    protected void init() {
        super.init();
        Arrays.fill(this.selected, -1);
        this.selected[PartType.CASE.ordinal()] = this.handler.getCaseSlot();
    }

    private void ensureCaseSelected() {
        int caseSlot = this.handler.getCaseSlot();
        if (caseSlot >= 0) {
            this.selected[PartType.CASE.ordinal()] = caseSlot;
        }
    }

    private ItemStack stackFor(PartType type) {
        if (this.client == null || this.client.player == null) {
            return ItemStack.EMPTY;
        }
        int slot = this.selected[type.ordinal()];
        if (slot < 0 || slot >= this.client.player.getInventory().size()) {
            return ItemStack.EMPTY;
        }
        return this.client.player.getInventory().getStack(slot);
    }

    private static String typeName(PartType type) {
        return Text.translatable("gui.neonchassis.type." + type.name().toLowerCase()).getString();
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

    private void send() {
        if (this.awaiting) {
            return;
        }
        this.ensureCaseSelected();
        this.awaiting = true;
        this.statusMessage = Text.translatable("gui.neonchassis.assembling").getString();
        this.statusSuccess = false;
        PacketByteBuf buf = PacketByteBufs.create();
        for (int slot : this.selected) {
            buf.writeVarInt(slot);
        }
        ClientPlayNetworking.send(NeonChassis.ASSEMBLE, buf);
    }

    /** Called on the client render thread when the server validates the build. */
    public static void receiveAssemblyResult(MinecraftClient client, boolean success, String message) {
        if (!(client.currentScreen instanceof AssemblyScreen screen)) {
            return;
        }
        screen.awaiting = false;
        screen.statusSuccess = success;
        screen.statusMessage = message;
        if (success) {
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
            // The selected case is a real 3D item model. Rotate it slowly on a
            // GUI turntable; the preview reacts immediately when another named
            // case is held and the screen is reopened.
            float angle = (float) Math.sin(System.nanoTime() / 1_600_000_000.0) * 0.28F;
            context.getMatrices().push();
            context.getMatrices().translate(232.0, 91.0, 140.0);
            context.getMatrices().multiply(new Quaternionf().rotationY(angle));
            context.getMatrices().scale(3.55F, 3.55F, 3.55F);
            context.drawItem(caseStack, -8, -8);
            context.getMatrices().pop();
        }
        int installed = 0;
        for (int i = 0; i < types.length; i++) {
            if (i != PartType.CASE.ordinal() && !this.stackFor(types[i]).isEmpty()) {
                installed++;
            }
        }
        context.drawText(this.textRenderer, "已装 " + installed + "/8  ·  3D", 195, 132, 0xFF7FAFC2, false);
    }

    @Override
    protected void drawBackground(DrawContext context, float delta, int mouseX, int mouseY) {
        context.drawTexture(TEXTURE, this.x, this.y, 0.0F, 0.0F, PANEL_W, PANEL_H, PANEL_W, PANEL_H);
    }

    @Override
    protected void drawForeground(DrawContext context, int mouseX, int mouseY) {
        this.ensureCaseSelected();
        PartType[] types = PartType.values();
        PlayerInventory inventory = this.client != null && this.client.player != null ? this.client.player.getInventory() : null;
        int relMouseX = mouseX - this.x;
        int relMouseY = mouseY - this.y;

        // Header.
        context.drawText(this.textRenderer, this.title.getString() + "  //  NEON ASSEMBLY", 14, 7, 0xFFFF7A3D, false);
        context.drawText(this.textRenderer, "BUILD CONSOLE 1.5", 339, 8, 0xFF52C7D8, false);
        if (!this.statusMessage.isEmpty()) {
            int statusColor = this.awaiting ? 0xFFFFD166 : this.statusSuccess ? 0xFF61E6A4 : 0xFFFF6666;
            context.drawText(this.textRenderer, this.textRenderer.trimToWidth(this.statusMessage, 214), 192, 21, statusColor, false);
        }

        // Left: eight component bays.
        for (int i = 0; i < types.length; i++) {
            int ry = ROW_Y + i * ROW_STEP;
            boolean active = i == this.focus;
            context.fill(LEFT_X, ry - 1, LEFT_X + 160, ry + 11, active ? 0xEE153447 : 0x99101A28);
            if (active) {
                context.drawBorder(LEFT_X, ry - 1, 161, 13, 0xFF27C6DE);
            }
            ItemStack stack = this.stackFor(types[i]);
            context.drawText(this.textRenderer, typeName(types[i]), 29, ry + 2, active ? 0xFF7DEBFA : 0xFF9BAFC2, false);
            String value;
            int valueColor;
            if (stack.isEmpty()) {
                value = Text.translatable("gui.neonchassis.empty").getString();
                valueColor = 0xFF586A7C;
            } else {
                value = this.textRenderer.trimToWidth(stack.getName().getString(), 90);
                valueColor = 0xFFF2F6FA;
            }
            context.drawText(this.textRenderer, value, 82, ry + 2, valueColor, false);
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
                boolean chosen = false;
                for (int slot : this.selected) {
                    if (slot == index) {
                        chosen = true;
                        break;
                    }
                }
                context.fill(sx, sy, sx + 17, sy + 17, row == 3 ? 0xFF122237 : 0xFF0E1929);
                context.drawBorder(sx, sy, 17, 17, chosen ? 0xFFFFB84D : (index == hovered ? 0xFF42D7EB : 0xFF23394D));
                if (inventory != null) {
                    ItemStack stack = inventory.getStack(index);
                    if (!stack.isEmpty()) {
                        context.drawItem(stack, sx + 1, sy + 1);
                        context.drawItemInSlot(this.textRenderer, stack, sx + 1, sy + 1);
                    }
                }
            }
        }

        // Top-right: live rotating 3D case build preview + focused part details.
        ItemStack focused = this.stackFor(types[this.focus]);
        ItemStack previewCase = this.stackFor(types[PartType.CASE.ordinal()]);
        context.drawText(this.textRenderer, "3D BUILD PREVIEW", 194, 35, 0xFF56C9DA, false);
        this.drawBuildPreview(context, previewCase, types);
        if (focused.isEmpty()) {
            context.drawText(this.textRenderer, Text.translatable("gui.neonchassis.empty").getString(), 274, 60, 0xFF6D8296, false);
            context.drawText(this.textRenderer, "SELECT A PART", 274, 74, 0xFF40566A, false);
        } else {
            String name = this.textRenderer.trimToWidth(focused.getName().getString(), 134);
            context.drawText(this.textRenderer, name, 274, 52, 0xFFF5F8FB, false);
            int line = 69;
            if (focused.getItem() instanceof PartItem part) {
                if (part.socket != null) {
                    context.drawText(this.textRenderer, "接口  " + part.socket, 274, line, 0xFF9BB8CA, false);
                    line += 12;
                }
                if (part.watts > 0) {
                    context.drawText(this.textRenderer, "功耗  " + part.watts + " W", 274, line, 0xFF9BB8CA, false);
                    line += 12;
                }
                context.drawText(this.textRenderer, "NPU  " + part.npu + " TOPS", 274, line, part.npu > 0 ? 0xFFFFD166 : 0xFF7B8FA2, false);
            } else if (focused.getItem() instanceof PcCaseItem) {
                int npu = focused.hasNbt() && focused.getNbt() != null ? focused.getNbt().getInt("npu") : 0;
                context.drawText(this.textRenderer, "NPU  " + npu + " TOPS", 274, line, npu > 0 ? 0xFFFFD166 : 0xFF7B8FA2, false);
            }
        }

        // Bottom-right live telemetry.
        int draw = 40;
        int supply = 0;
        int npu = 0;
        String board = null;
        String cpu = null;
        for (PartType type : types) {
            if (type == PartType.CASE) {
                continue;
            }
            ItemStack stack = this.stackFor(type);
            if (!(stack.getItem() instanceof PartItem part)) {
                continue;
            }
            npu += part.npu;
            if (part.type == PartType.PSU) {
                supply = part.supply;
            } else {
                draw += part.watts;
            }
            if (part.type == PartType.BOARD) {
                board = part.socket;
            }
            if (part.type == PartType.CPU) {
                cpu = part.socket;
            }
        }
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
        String socket;
        int socketColor;
        if (board == null || cpu == null) {
            socket = (board != null ? board : cpu != null ? cpu : "--") + " / --";
            socketColor = 0xFF8195A8;
        } else if (board.equals(cpu)) {
            socket = board + "  /  MATCH";
            socketColor = 0xFF61E6A4;
        } else {
            socket = board + " != " + cpu;
            socketColor = 0xFFFF6666;
        }
        context.drawText(this.textRenderer, "SOCKET  " + socket, 190, 193, socketColor, false);

        // Original styled buttons (no vanilla ButtonWidget chrome).
        boolean clearHover = relMouseX >= CLEAR_X && relMouseX < CLEAR_X + CLEAR_W && relMouseY >= CLEAR_Y && relMouseY < CLEAR_Y + BUTTON_H;
        context.fill(CLEAR_X, CLEAR_Y, CLEAR_X + CLEAR_W, CLEAR_Y + BUTTON_H, clearHover ? 0xFF1D4257 : 0xFF132B3B);
        context.drawBorder(CLEAR_X, CLEAR_Y, CLEAR_W, BUTTON_H, clearHover ? 0xFF63E2F4 : 0xFF2D7089);
        String clear = Text.translatable("gui.neonchassis.clear").getString();
        context.drawText(this.textRenderer, clear, CLEAR_X + (CLEAR_W - this.textRenderer.getWidth(clear)) / 2, CLEAR_Y + 4, 0xFFD6F6FF, false);

        boolean buildHover = relMouseX >= BUILD_X && relMouseX < BUILD_X + BUILD_W && relMouseY >= BUILD_Y && relMouseY < BUILD_Y + BUTTON_H;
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
        double rx = mouseX - this.x;
        double ry = mouseY - this.y;
        this.ensureCaseSelected();

        // Choose from the actual backpack/hotbar grid.
        int invSlot = this.hoveredInventorySlot(mouseX, mouseY);
        if (invSlot >= 0 && this.client != null && this.client.player != null) {
            ItemStack stack = this.client.player.getInventory().getStack(invSlot);
            if (stack.getItem() instanceof PartItem part && part.type != PartType.CASE) {
                if (part.type == PartType.RAM) {
                    int first = PartType.RAM.ordinal();
                    int second = PartType.RAM2.ordinal();
                    if (this.selected[first] == invSlot) {
                        this.selected[first] = -1;
                        this.focus = first;
                    } else if (this.selected[second] == invSlot) {
                        this.selected[second] = -1;
                        this.focus = second;
                    } else if (this.selected[first] < 0) {
                        this.selected[first] = invSlot;
                        this.focus = first;
                    } else if (this.selected[second] < 0) {
                        this.selected[second] = invSlot;
                        this.focus = second;
                    } else {
                        int bay = this.focus == second ? second : first;
                        this.selected[bay] = invSlot;
                        this.focus = bay;
                    }
                    return true;
                }
                int bay = part.type.ordinal();
                this.selected[bay] = this.selected[bay] == invSlot ? -1 : invSlot;
                this.focus = bay;
            }
            return true;
        }

        // Focus a component bay to inspect its stats.
        for (int i = 0; i < PartType.values().length; i++) {
            int top = ROW_Y + i * ROW_STEP - 1;
            if (rx >= LEFT_X && rx <= LEFT_X + 160 && ry >= top && ry <= top + 13) {
                this.focus = i;
                return true;
            }
        }
        if (rx >= CLEAR_X && rx < CLEAR_X + CLEAR_W && ry >= CLEAR_Y && ry < CLEAR_Y + BUTTON_H) {
            Arrays.fill(this.selected, -1);
            this.selected[PartType.CASE.ordinal()] = this.handler.getCaseSlot();
            this.focus = PartType.CPU.ordinal();
            return true;
        }
        if (rx >= BUILD_X && rx < BUILD_X + BUILD_W && ry >= BUILD_Y && ry < BUILD_Y + BUTTON_H) {
            if (!this.awaiting) {
                this.send();
            }
            return true;
        }
        return super.mouseClicked(mouseX, mouseY, button);
    }
}
