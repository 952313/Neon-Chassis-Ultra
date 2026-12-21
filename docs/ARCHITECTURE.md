# Neon Chassis Ultra 架构与维护入口

> 对应源码：**1.6.3**（Minecraft 1.20.1 / Fabric / Java 17+；版本号自 1.6.1 起不带 `-Ultra` 后缀，产品显示名仍为 Neon Chassis Ultra）。2026-12-20/21 随 1.6.0-Ultra → 1.6.1 → 1.6.2 → 1.6.3 更新。当前版本（全部放置模型放大、四款两格宽家具）见 [CHANGELOG_1.6.3.md](CHANGELOG_1.6.3.md)，1.6.2（红行只读/板载硬件/NVMe）见 [CHANGELOG_1.6.2.md](CHANGELOG_1.6.2.md)，1.6.1（模型/TF/主板配置）见 [CHANGELOG_1.6.1.md](CHANGELOG_1.6.1.md)，1.6.0 见 [CHANGELOG_1.6.0-Ultra.md](CHANGELOG_1.6.0-Ultra.md)，插槽调查见 [BOARD_SLOTS.md](BOARD_SLOTS.md)。

## 1. 整体思路

模组提供装饰方块、硬件物品、装机界面、可放置的带配置机箱，以及一台有真实槽位的组装台。

- **注册层**：`NeonRegistries` / `NeonBlocks` 注册放置方块、机箱/硬件物品、方块实体与菜单类型；`NeonChassis` 负责两个创造标签及网络动作分发。
- **规则层**：`AssemblyLogic` 是服务端权威规则与组装台槽位操作。`inspect(Inventory)` 只读评估，同时用于客户端遥测和服务器校验；`install/eject/clear` 从/向玩家背包移动；`assemble` 从台面实际物品产出 NBT 成品。
- **持久存储层**：`AssemblyBenchBlockEntity` 是组装台的 10 槽 `Inventory`；`AssemblyScreenHandler` 只负责槽位同步与菜单生命周期；`PcCaseBlockEntity` 保存已放置的成品机箱配置。
- **界面层**：`client.AssemblyScreen` 绘制/处理点击/发包；`AssemblyOpener` 打开真实容器；`client.NeonClient` 注册渲染与回执接收。
- **世界表现层**：`NeonBlocks` / `WideFurnitureBlock` 负责放置家具（床式两格宽）、组装台入口/掉落、显示器 OS、机箱放置掉落与碰撞设置；`WireLinker` 是简单的红石线美化逻辑，不等同于完整线缆系统。

## 2. Java 源文件地图

源根：`src/main/java/dev/neonchassis/`，**18 个 `.java`** 文件 → 编译为 **32 个运行时 class**（含枚举、内部类、switch 合成类和 Result/Inspection/Features 等记录）。

| 文件 | 角色 | 修改时关注 |
| --- | --- | --- |
| `NeonChassis.java` | `ModInitializer` 主入口 | 创造标签（`main` / `cases`）；注册 C2S `assembly_action`（byte action、int bay、int playerSlot），切到 server 线程后仅在当前菜单为 `AssemblyScreenHandler` 且 `canUse(player)` 为真时分发 `AssemblyLogic.install/eject/clear/assemble`；发送 `assembly_result`（success、close、message）并 `screen.sendContentUpdates()` |
| `NeonRegistries.java` | 注册与数据表 | 23 放置方块、8 命名机箱 + 通用 pc_case、42 普通硬件 + Orange Pi 4 Pro + 9 张 TF 卡 = 52 个 `PartItem`；`ASSEMBLY_BENCH_BE` 方块实体类型；`IGPU` 给现有 15 款 CPU；`ORANGE_PI_4_PRO` 能力；五款桌面主板各自绑定 `BoardSlots`；`part(...)` 与 `tf(capacityGb)` 注册助手 |
| `NeonBlocks.java` | 方块设置/行为 | `decor()` 统一 `.nonOpaque()`；`AssemblyBenchBlock extends WideFurnitureBlock implements BlockEntityProvider`，仅主半创建BE、`leftPos`从任一半找主半、首次开台移动1个手持机箱、`onStateReplaced`清除BE并掉落内容；`GamingDeskBlock extends WideFurnitureBlock`；`MonitorBlock` OS轮换；`PcCaseBlock`放置/破坏/选取NBT |
| `WideFurnitureBlock.java` | **1.6.3新增：床式两格宽家具基类** | 状态 `WIDE`(默认false)、`PART`(BedPart foot/head)、`FACING`；新放置 `wide=true foot`且相邻右格 `wide=true head`；邻格不可替换则取消；`onPlaced`放配对半块；`onBreak`核对wide/facing/相反part后以SKIP_DROPS清配对；`other`/`leftPos`见下文 |
| `AssemblyBenchBlockEntity.java` | 台面持久容器 | `SIZE=PartType.values().length=10`；`DefaultedList<ItemStack>`；实现 `Inventory`；NBT 列表 `Items` 每项 `Slot` + `ItemStack.writeNbt`；`canPlayerUse` 检查方块实体仍在及距离；不实现 ticker |
| `AssemblyLogic.java` | 规则核心 + 台面操作 | `Inspection(ready,message,draw,supply,npu,board,cpu,hasRam,hasGpu)` 共享只读评估；`acceptsBay`；`install` 只取 1 个，检查空槽/类型/**先装 BOARD 才可装非 CASE/BOARD 件**/**主板 `BoardSlots` 是否支持目标舱位**/装主板时已存配件兼容性；`denialMessage` 公开供客户端共用；`eject` 整件取回；`clear` 全部返还；`assemble` 调 `createOutput` + `consumeBays` + 给玩家/掉落；存储需求 = NVMe `STORAGE` 或 `TF` 至少一个；溢出掉落见 `giveOrDrop` |
| `AssemblyOpener.java` | 开界面 | 仅服务端 `open(world,player,bench)`，玩家实体打开 `AssemblyScreenHandler` 工厂；`isCase` 检查 `PcCaseItem` |
| `AssemblyScreenHandler.java` | 菜单/同步 | 服务端 backing 为真实 BE；客户端 backing 为 `SimpleInventory(10)`；仅添加 10 个起点 `(-10000,-10000)` 的同步用 `Slot`（界面自绘，不用 vanilla 格子），不把玩家背包格加入菜单；重写 `onSlotClick` 为空禁止 vanilla 取放绕过规则；`canUse` 服务端验证 BE 仍在/距离；对外 `getBenchInventory`、`getBenchStack` |
| `PartType.java` | 槽位枚举/网络顺序 | `CASE, BOARD, CPU, COOLER, RAM, RAM2, GPU, STORAGE, PSU, TF`。10 槽 enum ordinal 同时是 BE 存储下标、NBT 键和 UI 行；1.6.1 仅末尾追加 `TF`(9) 保持旧槽索引；修改顺序/增删槽位须迁移旧 NBT/客户端一致 |
| `PartItem.java` | 硬件物品与能力 | 字段 `type/socket/watts/supply/npu`；`Features` 的 `hasIgpu/hasLpddr/hasIntegratedCpu` 决定可选规则，`boardSlots` 保存主板物理舱位表；描述字段 `socName/cpuDescription/igpuName/memoryName` 只用于展示，不能当能力开关；tooltip 分行显示 SoC/CPU/iGPU/NPU/板载内存名称/集成板说明和 `可用插槽：…` |
| `BoardSlots.java` | **1.6.1 新增：逐主板舱位配置** | `referenceModel` + 不可变 `supportedBays`；五个桌面 `desktopBays()` = CPU/COOLER/RAM/RAM2/GPU/STORAGE/PSU；Orange Pi = COOLER/STORAGE/PSU/TF；`supports`/`denialFor`；官方来源见 BOARD_SLOTS |
| `TfCardItem.java` | **1.6.1 新增：TF 卡物品** | `extends PartItem`；`capacityGb` 1..2048；`type=PartType.TF`，socket=null，watts=1（游戏估值），supply/npu=0；tooltip `容量：N GB`；注册 ID `tf_<capacity>g` |
| `PcCaseItem.java` | 可放置机箱物品 | `caseId`、翻译键 `item.neonchassis.<caseId>`；tooltip 从根层 NBT `case/board/cpu/cooler/ram/ram2/gpu/storage/psu/tf/watts/npu` 读取；旧无 tf 的成品兼容；`hasBuild = assembled 为真 OR 旧 cpu 字符串存在`；NPU 缺省 0；通用物品翻译键 `item.neonchassis.pc_case` |
| `PcCaseBlockEntity.java` | 已放置机箱 BE | `data` 放在 `{build:{...}}` 子标签；`PcCaseBlock` 放置复制物品根 NBT 到 data，破坏/替换掉落/中键选取恢复同配置 |
| `WireLinker.java` | 外观性自动铺线 | 放置电子方块时向周围范围找最近电子方块并尝试铺红石线；不是线缆/网络系统 |
| `OsModifierItem.java` | OS 切换标记物品 | 仅 `MonitorBlock.onUse` 使用，无其他逻辑 |
| `client/NeonClient.java` | `ClientModInitializer` | 绑定 `AssemblyScreen`；接收 `assembly_result` 读 success/close/message 并切 client 线程调用 `AssemblyScreen.receiveAssemblyResult`；`neonchassis.verifyCreative` 调试打印 |
| `client/AssemblyScreen.java` | 装机 GUI（420×240，自绘） | 读同步槽 `handler.getBenchStack`；`init` 从 BOARD 起聚焦首个非空槽；10 行始终可见（`ROW_Y=29`, `ROW_STEP=11`）；`rowAvailable` 按当前 BOARD 的 `BoardSlots` 决定可用性（CASE/BOARD 永远可用；无主板时其他行全红只读），`usableFocus` 不留在红行；红行深红底/红字但**不隐藏**，板载 CPU/GPU/RAM 显示真实默认名称；`onboardValue`、`installedBoard`、`rejectInstall`；点击背包是先检查可用性再发安装；只有可用已装行才发 `ACTION_EJECT`；CLEAR/ASSEMBLE仍可用；已装分母动态为可用非CASE行数；右侧详情含板载内存名称；标题 `BUILD CONSOLE 1.6.3` |

## 3. 组装台流程（1.6.0 起，1.6.1 扩为 10 舱，1.6.2 动态红行，1.6.3 两格组装台）

### 打开与退出

1. 服务端 `AssemblyBenchBlock.onUse`：新式 `wide=true` 时先用 `leftPos(pos,state)` 把右半（PART=HEAD）映射到左半（FOOT）主位置；只有主半有 `AssemblyBenchBlockEntity`。若 `CASE` 槽为空：必须**主手**持有 `PcCaseItem`，把持有堆叠中的 **1 个**复制到 `CASE` 槽、原堆叠减 1（空则清手）；否则动作栏提示。若 `CASE` 非空，直接打开现有项目（空手也行，手持别的机箱也不会覆盖）。旧单格 `wide=false` 直接用自身位置。
2. `AssemblyOpener.open` → `SimpleNamedScreenHandlerFactory` → 服务端构造 `AssemblyScreenHandler(syncId, playerInv, bench)`，客户端由 `ScreenHandlerType` 工厂构造同步副本 `SimpleInventory(10)`。打开菜单时 vanilla 容器同步把 10 个槽发送到客户端。
3. 关闭界面（Esc/走远触发 `canUse` false）只结束观看，不返还、不清空。`AssemblyBenchBlock.onStateReplaced` 在方块被移除/替换时检查旧 BE，`world.isClient` 为假则 `ItemScatterer.spawn` 掉落全部槽再 `bench.clear()`，避免跨维度或手滑丢失。
4. 方块实体写入区块 NBT；`AssemblyBenchBlockEntity.readNbt/writeNbt` 的自检用 `createNbtWithId()` → `BlockEntity.createFromNbt` 进行了真实重建验证（见 changelog/validation）。

### 玩家点击到服务端动作

- **放入**：`AssemblyScreen.mouseClicked` 命中背包格，若有普通 `PartItem`（TF 卡也是 `PartItem` 子类）：先查 `rowAvailable(part.type)`；目标主板不支持的配件立即客户端红字拒绝（`rejectInstall`），不再发包、不扣物品。RAM 可用时优先选空 `RAM1`，否则空且可用的 `RAM2`，都满本地提示；其他件目标为 `part.type.ordinal()`，TF 卡只尝试 TF 舱（9）；目标空时 `sendAction(ACTION_INSTALL,bay,invSlot)`。把焦点设到目标槽。服务端 `AssemblyLogic.install` 再验证：菜单/范围、背包索引 0..35、非空、`acceptsBay`、目标槽必须空；**非 CASE/BOARD 舱位必须已有主板，否则“请先安装主板，再安装其他配件”**；目标舱必须是 `BoardSlots.supportedBays` 之一，否则红字拒绝且不扣物品；若正在装主板，则所有已占舱位都必须被新主板支持，否则提示先取回不兼容件。通过后 `copyWithCount(1)` 放槽，原堆叠 `decrement(1)`，空则置 `ItemStack.EMPTY`。**只放一个**，原堆叠剩余留在玩家背包。
- **取回**：点击左侧 **可用** 且有物品的槽（行边界由 `ROW_Y + i*ROW_STEP` 计算）→ `ACTION_EJECT,bay,-1` → 服务端 `AssemblyLogic.eject` 把该槽物品副本 `giveOrDrop` 给玩家；成功入包或溢出掉落均清槽。可用空槽点击只切焦点；红色不可用行直接吞掉点击，不改焦点也不取回。若旧 NBT 使红行实际有件，用 CLEAR 或换入支持该舱位的主板。CLEAR 永远可用并返回所有舱位物品。
- **清空**：CLEAR → `ACTION_CLEAR` → 遍历全部槽返还/掉落，清空。
- **完成组装**：按钮 / `ACTION_ASSEMBLE` → `sendAction` 设 `awaiting=true`，显示“正在组装…”，所有交互暂时忽略防连点；服务端 `AssemblyLogic.assemble` 通过 `inspect` 才创建成品、消耗所有非空槽各 1（当前每槽一件，所以全部变空）并 `giveOrDrop(out)`；发送回执 `success=true,close=true` 客户端聊天栏输出并 `setScreen(null)`。失败则 `success=false,close=false`，顶部红字显示原因，`awaiting=false` 可继续修改。成功/失败都发 feedback；安装/取回/清空也回一条反馈并复位 awaiting。
- `ScreenHandler.onSlotClick` 完全空实现，客户端也不加玩家背包到 `slots`，因此不能用数字键交换、Shift 点击、丢弃键把台面物品绕过 `AssemblyLogic` 拿走。自定义 3D 槽位显示位于屏幕外，不参与 `HandledScreen` 的焦点/高亮。

### `AssemblyLogic.inspect` 规则（客户端/服务端共用）

`Inspection` 的 `draw` 已含 `BASE_DRAW=40`；`supply` 取 PSU 的 `supply`；`npu` 为所有非空配件 npu 之和（包括 Orange Pi 3 TOPS 及 285K 的 13）。检查顺序大致是：槽位数据/类型 → 机箱 → 主板 → **主板 `BoardSlots` 校验所有已占舱位** → CPU/集成冲突/插座 → 散热 → 内存 → 显卡 → 存储（NVMe 或 TF）→ 电源/余量。

| 项 | 1.6.1/1.6.2 行为 |
| --- | --- |
| 机箱 | CASE 必须 `PcCaseItem`；没有则缺机箱 |
| 主板/SoC | BOARD 必须普通 `PartItem` 且 type BOARD，并有 `boardSlots` 配置；Orange Pi 是 `hasIntegratedCpu=true` 的 BOARD，其配置无 CPU/RAM/RAM2/GPU 舱。任何已占舱位不被主板支持（含旧/改过的 NBT）→ 直接失败并给出无此槽提示 |
| CPU | 普通板必须有 CPU 且 `board.socket == cpu.socket`（非空）；Orange Pi 配置无 CPU 舱，出现独立 CPU 报错（CPU 已集成），无需比较 socket |
| 散热/存储/电源 | 三者仍需安装；PSU `supply>0`，`draw*10 <= supply*9`（90%，整数计算）；**存储可由 `STORAGE`(NVMe) 或 `TF` 任一满足**，两者都有也都计功耗；只有具备 TF 舱的 Orange Pi 能走 TF-only 路线 |
| 显卡 | 1.6.1 先经 BoardSlots：Orange Pi 无 GPU 舱，已装独显即失败，`install` 也拒绝；五款桌面允许独显。桌面 `hasGpu` 真可直接用；空时仅当 `cpu.hasIgpu || board.hasIgpu` 允许；否则提示缺独显/核显。既有 iGPU 又另装独显在桌面合法 |
| 内存 | 1.6.1 先经 BoardSlots：Orange Pi 无 RAM/RAM2 舱，装入即失败且 `install` 拒绝；五款桌面两舱均可用。`hasRam = RAM 或 RAM2 非空`；`board.hasLpddr` 为真时 Orange Pi RAM/RAM2 可空并满足需求（它也不能另装）；桌面无 LPDDR，至少一条，不要求必须在 RAM1（单条 RAM2 也接受） |
| RAM2 槽物品 | 任意 `PartType.RAM` 或 RAM2 类型均可入 RAM2；普通硬件按自身类型入同 ordinal 槽；CASE 仅收 `PcCaseItem` |
| 功耗 | 40 + 所有非 PSU 且非空 PartItem 的 `watts`；空槽不贡献功耗，集成 Orange Pi 自身 `watts=0`；PSU 自身不加入 draw |
| NPU | 所有已装硬件 npu 求和；普通件为 0；当前 15 款 CPU 与 Orange Pi 有非零值；旧版 PC NBT 缺 npu 读 0 |

> 能力位建模：现有 15 款 CPU 全部有 iGPU（`IGPU`），五款桌面主板没有 LPDDR/iGPU/集成 CPU，均允许 CPU/RAM1/RAM2/GPU/NVMe/散热/PSU，无 TF；Orange Pi 4 Pro 是带集成 CPU、iGPU、LPDDR5 的 BOARD，仅 COOLER/STORAGE/PSU/TF。若新增 CPU/主板，优先在 `PartItem.Features` 声明能力并在 `BoardSlots` 写真实插槽；不要把显示名判断散落到规则里。`PartType` 顺序是网络协议和 NBT 槽位的一部分，跨版本客户端/服务端不兼容（旧 9 槽存档除外，追加 TF 保持索引0..8）。

### 1.6.3 放置模型与两格宽家具

- **所有放置模型先过尺寸标准**：`tools/resize_placed_models.py` 是放置几何的唯一目标表，不在资源生成器里继续沿用7.2单位/米。23个逻辑方块的当前包围盒目标、旧→新尺寸详见 CHANGELOG_1.6.3。`--check`必须通过；只对 `models/block` 坐标及 UV 切分，不改调色板 PNG、物品图标、掉落表。
- **模型文件**：19个单格模型各一个 JSON。4个宽家具各3个模型：`<name>.json`=放大的旧单格兼容版，`<name>_left.json`、`<name>_right.json`=新两格左右半。切分按原X中心（8）分元素，跨线的 greedy cuboid 切成两段、删除内部 east/west 面并裁切 X 向 UV。左右半最终 X 都为 `0..W/2`（左半在原块内位于 `16-W/2..16`），整体跨两格。
- **`WideFurnitureBlock` 状态机**：所有4款用 `facing`、`part(foot/head)`、`wide`。`getPlacementState`：`facing=ctx.getHorizontalPlayerFacing()`，companion=`pos.offset(facing.rotateYClockwise())`；`ctx.getWorld().getBlockState(companion).canReplace(ctx)` 不通过则return null（不消耗物品）。返回 `wide=true,part=foot`。`onPlaced`在非客户端把companion设为同状态但 `part=head`。blockstate `y`：north0/east90/south180/west270；wide=true foot→`_left`，head→`_right`；wide=false任意part→`<name>`兼容模型。
- **配对清理**：`onBreak` 只在 `wide=true` 且邻格同为本block、同facing、wide=true、part相反时用 `NOTIFY_ALL|SKIP_DROPS` 清掉伙伴；其它相邻同款、旧单格foot不和别人配对。然后super正常掉落当前块一次。无BE的三个宽型由此天然只掉一次。
- **组装台BE**：`AssemblyBenchBlock.createBlockEntity` 对 `wide=true && part=HEAD` 返回null；右半点击时 `leftPos` 得到左半位置，`world.getBlockEntity(leftPos)` 读取同一BE；旧 `wide=false` 用自身位置。方块破坏时右半`onBreak`先清左半→左半`onStateReplaced`把台面所有物品`ItemScatterer.spawn`并clear→super掉落当前物品一次。左半被破坏同理先清右半再触发左半BE。实机覆盖左右半打开同一项目和破坏右半两格一起消失。
- **旧状态兼容**：新属性 `wide` 默认false。旧存档缺属性的状态解析到false，旧模型是放大的单格fallback，不显示半截；旧家具不自动迁移两格，需挖掉重放。world `onUse`、BE等均对wide=false分支保持原位置行为。
- **碰撞仍是普通整格固体**：两格宽的每格默认完整碰撞，不另建VoxelShape；目前需求是模型大小/外观拓宽，不是可穿行沙发缝或精确碰撞。

## 4. 物品 NBT 与持久化契约

- **配置完成的机箱物品**（`PcCaseItem` 根层 NBT）：键 `case, board, cpu, cooler, ram, ram2, gpu, storage, psu, tf` 中实际安装的槽才写入，值均为对应物品注册 ID 的 path（如 `orange_pi_4_pro`、`amd_9800x3d`、`rog_hyperion`、`tf_128g`）；`watts`、`npu` 为整数。1.6.0 起写 `assembled:1b`。旧版成品没有 `assembled` 但有 `cpu`，没有 `tf` 键的旧成品照常读取；tooltip 兼容。仅用空的普通机箱没有这些 NBT。1.6.1 起 `tf` 是可选独立键，只有安装了 TF 卡才写，NVMe 仍写 `storage`。
- **放置后的机箱**：`PcCaseBlock.onPlaced` 把物品根 NBT 复制到 `PcCaseBlockEntity.data`（无 `case` 则补上机箱 ID）；`PcCaseBlockEntity` 以 `{build:{...}}` 存储；破坏/替换时 `PcCaseBlock.onStateReplaced` 根据 `data.case` 选 `PcCaseItem` 并 `setNbt(data.copy())` 掉落；`getPickStack` 同理。不要把物品根层和 BE `build` 子层混淆。
- **组装台**：`AssemblyBenchBlockEntity.createNbtWithId()` 产出 `{id:"neonchassis:assembly_bench", Items:[{Slot:0b,id:"...",Count:1b,...},...]}`。`Slot` 是 `PartType.ordinal`；空槽不写入；`readNbt` 清空后按 `Slot & 0xFF` 恢复 `ItemStack.fromNbt`；栈内全部 NBT 原样保存（实测把组装好的配置物品放入 RAM2 测试槽也能往返）。多出的/负 slot 忽略；`getStack` 越界返回 EMPTY。
- 当前每槽设计容量为一件；`setStack` 只按通常堆叠上限截断但不阻止外部代码放多件。组装消耗每非空槽 1 个，因此正常界面流程会把槽清空；若外挂/命令塞入多件，剩余仍在台面。注意此边界以后再决定是否强制 `getMaxCountPerStack()==1`。

## 5. Orange Pi 4 Pro 数据与命名

- 注册 ID `neonchassis:orange_pi_4_pro`，显示名两种语言均为 **Orange Pi 4 Pro**，在普通 `PARTS` 表/创造主标签列出，复用一个 `PartItem`。
- `type=BOARD`，`socket=null`，`watts=0`（不虚构 TDP；基础 40W 仍计入），`supply=0`，`npu=3`；`Features.socBoard("Allwinner A733", "2 × Cortex-A76 + 6 × Cortex-A55", "Imagination BXM-4-64", true, "LPDDR5 12GB", BoardSlots.ORANGE_PI_4_PRO)` → hasIgpu=true, hasLpddr=true, hasIntegratedCpu=true，`memoryName="LPDDR5 12GB"`，且 `boardSlots` 仅允许 COOLER/STORAGE/PSU/TF。来源依据：用户提供的规格及官方参数页（见 BOARD_SLOTS）；12GB 是本模组 Orange Pi 物品的固定默认展示值，不是可换内存槽或官方唯一配置。
- 工具提示分开标注产品名、SoC、CPU 核心配置、iGPU、NPU、板载内存 `LPDDR5 12GB`；GUI聚焦显示。**A733 不是另一件要单独选择的 CPU，也不是产品名。** 1.6.2 起左侧红色只读行也直接显示 `CPU Allwinner A733`、`RAM LPDDR5 12GB`、`GPU Imagination BXM-4-64`，不再用灰色 EMPTY 或隐藏行。
- 典型最小合法配置（1.6.1）：CASE + Orange Pi BOARD + COOLER + PSU + 存储；存储可用 NVMe（例如 40+8+6=54W），也可仅用 TF（40+8+1=49W）；两者同装则都计功耗（例如 55W）。不算 CPU/GPU/RAM/RAM2；**加独显、DDR 内存或独立 CPU 均被 `install` 拒绝，`inspect` 兜底**（1.6.0 曾允许额外内存/独显，这两条已收紧）。产出 NBT 无 `cpu/gpu/ram/ram2` 键，有 `assembled:1b`，以及实际存储对应的 `storage`/`tf` 键。
- 美术：`models/item/orange_pi_4_pro.json`（325 elements，parent `minecraft:block/block`）、`textures/item/orange_pi_4_pro_3d.png`（256×256 调色板）和 `orange_pi_4_pro.png`（128×128 透明图标）由 `tools/generate_orange_pi_assets.py` 原创绘制，MIT；详见 ASSET_SOURCES。

## 6. 资源与数据

- `src/main/resources/fabric.mod.json`：id `neonchassis`、name `Neon Chassis Ultra`、version `${version}`（打包时替换为 gradle.properties 当前版本），主入口 NeonChassis，客户端入口 NeonClient，依赖 loader ≥0.15.0、MC ~1.20.1、Java ≥17、Fabric API。
- `assets/neonchassis/lang/en_us.json`、`zh_cn.json`：所有物品/方块/工具提示/GUI 消息；含 `item.neonchassis.orange_pi_4_pro`、`item.neonchassis.tf_<N>g`（九档）、`tooltip.neonchassis.{soc,cpu,igpu,igpu.builtin,lpddr,integrated_board,tf_capacity,board_slots}`（`lpddr` 是 `%s` 占位）、`gui.neonchassis.type.{tf,storage}`（`storage` 中英文均显示 `NVMe`，内部枚举/NBT 仍是 STORAGE/storage）、`gui.neonchassis.{unavailable,awaiting_board}`、`message.neonchassis.{bay_full,ram_full,not_installable,board_first}`。部分画面常量文本（3D BUILD PREVIEW、标题 `BUILD CONSOLE 1.6.2`、动态已装分子/分母、SoC 前缀）直接写在 Java。服务端额外拒绝提示仍是中文常量（沿用原设计）。
- `assets/.../blockstates`、`models/block`、`textures/block`：23 个放置方块、32,856 元素、256×256 调色板贴图；**本轮没有改动这些模型**，修复在方块属性 `.nonOpaque()`。UV/贴图透明不是蓝洞原因，不要误删调色板透明区。
- `models/item`/`textures/item`：60 个 3D 手持模型（51既有+9 TF）+ 配套图标（23 方块物品图标+60 硬件图标=83 个 128×128 图标）与 `os_modifier` 小图。GUI `textures/gui/assembly.png` 420×240 背景保留原样；3D 预览代码位置修复，1.6.1 再实机确认。52 个非命名机箱硬件模型元素坐标均已归一化到最长16/中心(8,8,8)；8个命名机箱模型和方块模型不变。
- `data/neonchassis`：方块战利品表与 `appliances` tag；`ASSET_CREDITS.txt` 与 `licenses/` 随 JAR 分发不可删。

## 7. 工具、构建与验证

| 工具 | 作用/注意 |
| --- | --- |
| `tools/build_mod.py` | **1.6.0 新增** 一键离线构建：读 gradle.properties 版本，javac --release17（18 java，32 class）→ `build/classes/java/main-<version>` → 命名 JAR → TinyRemapper(named→intermediary，yarn-mappings.tiny，--ignoreConflicts）→ `package_jar.py`。需要 JAVA_HOME/JDK21、`.build-libs/{minecraft-named,annotations,remapped,tiny-remapper,mapping-io,yarn-mappings}` 以及本地 `compile-libs/`、`remapper/`（被 Git 忽略） |
| `tools/package_jar.py` | 基线 `build/libs/neonchassis-1.0.1.jar` 提供清单/旧基础资源，使用 `build/classes/neonchassis-<VERSION>-intermediary.jar` 全部 class、当前 `src/main/resources` 与 LICENSE；读 `mod_version` 自动定位输出 `dist/neonchassis-1.20.1-<VERSION>.jar`；断言嵌入版本、资源哈希与 class 集一致（不再硬编码 class 数 24） |
| `tools/verify_npu.py` | 更新为 1.6.3 断言：43普通 PartItem + 9 TF =52、8 cases、15 CPU/11 GPU表；六主板`BoardSlots`/拒绝/TF/存储；OrangePi元数据、NVMe显示、动态红行等全部1.6.2 UI断言；新增`WideFurnitureBlock`默认false/两格检查/配对清理/组装台任一半定位、四个半模型与16状态映射；成品 JAR 32 class、无 named Text/ItemStack/Registry 引用、版本嵌入。改数据/协议/实现后同步维护 |
| `tools/validate_assets.py` | 23逻辑方块/31 block模型文件（4款各+左右半）尺寸/边界/UV、贴图/图标、3D手持、GUI；宽家具逐状态验证模型/y/wide；PARTS含OrangePi与九TF并验证硬件归一化；总计60个3D手持模型、83个128图标。 |
| `tools/resize_placed_models.py` | **1.6.3新增**：全部23个放置模型的目标表/等比或定向放大；4宽型在X中心切分、裁切UV/删内面；写16状态blockstate；对已处理文件幂等、`--check`只验证。重建原始资源后必须运行（`build_assets.py`仍产生旧的米制小模型）。 |
| `tools/generate_orange_pi_assets.py` | 1.6 新增；生成 Orange Pi 原创图标+3D 模型三个输出，需要 Pillow/numpy；可重复，不改旧资产 |
| `tools/generate_tf_assets.py` | 1.6.1 新增；程序化生成九种原创 TF 卡 128 图标 + 3D 微卡模型 + 256 调色板贴图，需 Pillow/numpy，可重复 |
| `tools/normalize_item_models.py` | 1.6.1 新增；把所有非命名机箱 3D 硬件模型等比缩放到最长轴16并居中(8,8,8)，保 UV/面；`--check` 只检查不改文件，幂等 |
| `tools/build_assets.py` + `minecraft_models.py` 等 | 由授权第三方源模型烘焙原家具/硬件体素资源；研究目录现位于 `others/research/model-research`，`RESEARCH` 路径已更新；需要 numpy/Pillow/trimesh。不要未经备份盲覆盖资产 |
| `tools/runtime_smoke_test.py`、`extract_compile_deps.py` | 仍含旧机路径 `C:\Users\19901\...`，本轮未修复/未运行；需要本机游戏/隔离运行时适配。实际 1.6 的客户端/自检是在 `.work` 临时运行时环境验证，脚本不随发布 |
| `tools/vendor/trimesh` 等 | 第三方 Python 资源生成库，许可证保留；`.pyc` 缓存已归档清理 |

构建/验证命令示例：

```powershell
$env:JAVA_HOME = 'C:\Program Files\Amazon Corretto\jdk21.0.13_0'
python tools\build_mod.py       # 编译、重映射、打包；会更新 build 和 dist 当前版本 JAR
python tools\validate_assets.py # 资源校验
python tools\verify_npu.py      # 源码/成品 JAR 断言
```

1.6.1 最终验证记录：validate exit0（23 方块模型、83 图标、60 个手持 3D 模型、归一化通过）；verify exit0；Fabric 自检 **88/88**（`docs/validation/1.6.1/selftest.txt`）；隔离客户端实际打开十舱位、热栏图标放大可辨、预览固定，实点 Orange Pi 拒绝 RAM/GPU、TF128 成功、CLEAR 成功、桌面 X870E 拒绝 TF（截图在 `docs/validation/1.6.1/`）。

1.6.2 验证记录：validate/verify通过；最终 JAR 的 Fabric 自检 **19/19**（`docs/validation/1.6.2/selftest.txt`）。其红色只读 UI 已在后续1.6.3隔离客户端实拍确认：[图](validation/1.6.2/red-ui-confirmed-1.6.3-runtime.png)（无主板时仅CASE/BOARD正常，其余红字只读，已装0/1）。

1.6.3 最终验证记录：`resize_placed_models --check`→`ALL_23_PLACED_MODEL_TARGETS_OK`；validate exit0（31 block模型文件/23逻辑/38334元素/2031最大面/83图标/60手持）；verify exit0（版本1.6.3、32 class、全部宽家具源码/成品资产断言）；隔离客户端实机实际右键放置四种两格宽家具、冰箱放大、其余19单格排三行实拍；两格组装台从左右两半均打开同一保存项目，创造破坏右半两格同时清掉并掉落保存的机箱。截图 docs/validation/1.6.3。`.work` 临时运行时/测试世界不属源码，结束清理，证据复制到docs。

## 8. 历史问题与已知限制（来自文档/测试）

- **1.4.0 创造栏重复条目崩溃**：旧 `others/diagnostics` 日志是 1.4.0，1.4.1 已拆独立 `neonchassis:cases` 标签并验证；当前保留该拆分。旧日志不能直接作为 1.6 复现证据。
- **1.5.0 单条内存无反应**：旧版 RAM2 的 -1 被统一拒绝、失败文本只在被 GUI 遮挡的行动栏；1.5 已引入可选 RAM2、S2C结果、awaiting、失败红字等。1.6 保留并改成真实槽位，不会退回旧索引模型。
- **文档明示尚未实现**：放置后的机箱内部没有按已装部件逐件动态渲染；显卡扇叶无旋转动画；PC 与显示器的完整自动导线/网络未实现（`WireLinker` 仅铺红石外观）；家具仍是单格碰撞。
- **1.6.1 验证边界**：实机新截图确认 10 舱位 GUI、3D 预览固定、热栏模型放大、Orange Pi 拒绝 RAM/GPU、TF128 装入成功、CLEAR 返还、桌面 X870E 拒绝 TF；本轮实机**没有**重新完成一次整机成功组装/退出重开/破坏台面的完整链（由 88 项 Fabric 自检与 1.6.0 实机覆盖），`EJECT` 鼠标路径仍未逐项实机点击；未测多人并发同台、其他零售子型号、大型整合包/光影兼容。Orange Pi `watts=0` 是缺少功耗规格时的显式设计选择，不代表实际零功耗；TF 的 1W 是游戏估值；TF 九档按用户要求全部允许，不表示官方标称支持超过128GB。
- **1.6.2 验证边界（后续已补实机）**：发布时因窗口最小化只做了编译、静态断言与元数据自检；后续1.6.3实机截图已确认无主板时红色只读行与`已装0/1`，见上文链接。`memoryName=LPDDR5 12GB` 是固定默认展示；若要提供多内存容量版本需单独设计物品/NBT。无主板先装限制仅要求 BOARD 先放入；旧 NBT 的不兼容暂存仍由 inspect 拒绝，红行不可单点取回的用 CLEAR。
- **1.6.3 验证边界**：旧存档放置的家具升级为legacy单格并重新放置变两格只按属性默认值/模型状态静态验证，未在真实旧档端到端重放；四种新宽家具实机都朝南放置并截图，未逐朝向截图；未测爆炸/活塞/只清一半等异常；生存掉落数按SKIP_DROPS+loot实现，实机用创造模式破坏右半看到两格消失并掉出保存机箱。模型只改几何，碰撞仍是整格；原`build_assets.py`不会自动调用新缩放工具，重建素材后需手动执行`resize_placed_models.py`。
- 历史 CHANGELOG 中引用的 `model-research/`、`build/runtime-*` 等是整理前旧路径，实际文件在 `others/` 或 `build/` 已被忽略的本地缓存中；历史文档不改写。

## 9. 按症状找入口

| 症状/需求 | 先看 | 同时核对 |
| --- | --- | --- |
| 放置家具/机箱后地面变透明/蓝洞 | `NeonBlocks.decor()` 的 `.nonOpaque()` 是否被改回；`AbstractBlock.Settings` | `validate_assets.py` 只检查几何边界，不检测遮挡剔除；实机放置截图 |
| 3D 预览飞出框/挡住右侧详情 | `AssemblyScreen.drawBuildPreview` 的 translate/rotation/scale 顺序与 `-150Z` 补偿；`DrawContext.drawItem` 内部平移 | 不要随意删 `-150`；`verify_npu.py` 有断言 |
| 半成品退出消失/重开为空 | `AssemblyBenchBlock.onUse`、`AssemblyBenchBlockEntity.read/writeNbt`、服务器槽同步 `AssemblyScreenHandler.addSlot`、`NeonChassis.handleAction` | 打开是否成功移入 CASE；服务端当前菜单/距离检查；`onStateReplaced` 掉落；NBT `Items` 是否保存 |
| 背包点物品没放入/放错槽/重复扣物品 | `AssemblyScreen.mouseClicked` 目标槽推导与 `sendAction`；`AssemblyLogic.acceptsBay/install`；`awaiting` | RAM1/RAM2空槽规则、已有配件/localized 提示、背包索引0..35、服务器 `sendContentUpdates` |
| **主板已有但某配件（RAM/GPU/TF/CPU）点不进去或不该允许** | `BoardSlots` 对应常量 `supportedBays`；`AssemblyLogic.install` 的已装主板分支/装 BOARD 冲突分支；`inspect` `board.boardSlots.supports` 兜底；`NeonRegistries` 的 `BOARD_*`/Orange Pi 绑定 | 模组简称对应的具体零售型号是否选对（docs/BOARD_SLOTS.md）；Orange Pi 不应加 DDR/GPU；五款桌面无 TF；先清空不兼容暂存件；旧NBT兜底 |
| **1.6.2 红色只读行/板载默认名称/NVMe显示/已装计数不对** | `AssemblyScreen.rowAvailable`、`usableFocus`、`onboardValue`、`installedBoard`、`rejectInstall`；`PartItem.memoryName`；`NeonRegistries` 的 Orange Pi `memoryName`；语言键 `gui...{storage,unavailable,awaiting_board}` | 没有的主板舱位仍要显示红字且不可点击，不要改回隐藏；无 BOARD 时只有 CASE/BOARD 正常；Orange Pi 的 CPU/RAM/GPU 红行显示板载值但仍不能插入；`STORAGE` 仅改显示名，不改枚举/NBT `storage`；GPU长名称用 `LONG_VALUE_X/W`；改后先打开各主板界面实拍 |
| **放置家具/家电仍很小、双格家具缺半/错位/掉两份** | `tools/resize_placed_models.py` 的 `SINGLE/WIDE`目标与切分；`WideFurnitureBlock` 的 `WIDE/PART/FACING`、`getPlacementState/onPlaced/onBreak`；四款`blockstates`；`AssemblyBenchBlock.leftPos/createBlockEntity/onUse` | 新放置应 wide=true 两格；旧档缺wide默认false走放大的单格兼容，必须挖掉重放才变双格；位置是点击左半+玩家右侧，y随facing；不要误删邻居同款；保持BE只在FOOT；`build_assets.py`重烘焙后要再跑resize；资源/状态/实机截图一起检查 |
| **TF 卡不认、只能进错槽、不能当存储** | `PartType.TF` 在末尾；`NeonRegistries.tf(cap)`；`TfCardItem.capacityGb`；`AssemblyLogic.acceptsBay`/`inspect` `hasStorage = STORAGE || TF`；`PcCaseItem.CONFIG_KEYS` 是否含 `tf` | 主板是否在 TF 支持表（当前仅 Orange Pi）；NVMe仍走STORAGE；旧9槽向后兼容；新物品图标/模型/翻译是否齐全；1W/键名 |
| **物品栏/热栏硬件图标太小或大小不一** | `tools/normalize_item_models.py`（最长轴16、中心8，排除命名机箱）；目标模型 parent=`minecraft:block/block`；`validate_assets.py` 归一化断言 | 新硬件模型须纳入归一化/`PARTS` 与 verify；不要误缩放命名机箱和放置方块；`--check` 应通过 |
| 点击槽位无法取回/CLEAR 没返还/物品掉地 | `AssemblyScreen.mouseClicked` 行命中、`ACTION_EJECT/CLEAR`；`AssemblyLogic.eject/clear/giveOrDrop` | `awaiting` 是否卡住、背包空位与掉落位置、`canUse` |
| 合法配置被拒/非法通过/功耗 NPU 错误 | `AssemblyLogic.inspect` 与服务端 `assemble`；`PartItem.Features`/`BoardSlots`、`NeonRegistries` 数据 | 客户端遥测也走 inspect；`verify_npu.py` 数值表；自检边界 90%；NVMe/TF存储与电源计功耗 |
| Orange Pi 不认/可装独立 CPU/无 NPU/无 LPDDR | `NeonRegistries.ORANGE_PI_4_PRO`、`PartItem.Features`、工具提示/NBT `assembled` | 旧 NBT 是否缺 cpu；配方/资源 id；`PcCaseItem.hasBuild` |
| 机箱放置/破坏后配置丢失 | `PcCaseBlock` 的 onPlaced/onStateReplaced/getPickStack、`PcCaseBlockEntity`、`PcCaseItem` | NBT 根层 vs build 子层；`assembled`/旧 cpu 兼容；铁砧重命名 |
| 创造栏崩溃/翻译键显示原文 | `NeonChassis.onInitialize` 两个标签、`NeonRegistries.CASES/PARTS`、语言 JSON | 物品 `getTranslationKey`（含 pc_case）；旧 1.4.0 日志版本 |
| 模型/贴图/图标/3D 手持显示异常 | `tools/validate_assets.py`、新物品生成脚本、`ASSET_SOURCES`/`licenses` | 先备份成品 JAR；不要改调色板透明区域误当垃圾 |
| 构建失败/重映射找不到类 | `tools/build_mod.py` 的 classpath、`.build-libs/compile-libs`/`remapper`、`gradle.properties` | package_jar class 数与版本动态读数；`build/libs/neonchassis-1.0.1.jar` 基线；不要运行会覆盖 dist 的旧日志命令 |

## 10. 建议修改流程

1. 确认 Git 工作树状态，基于当前已提交的 `main`（含1.6.3）工作。不要提交 `others/`、`.build-libs/`、`.work/`、`build/`（都被忽略）；`dist/` 当前与保留版本 JAR 属受控交付物。
2. 规则改动先改 `AssemblyLogic.inspect`/`PartItem.Features`/`BoardSlots`/`NeonRegistries` 单一数据源；UI 从 inspect 读数，不要再复制计算。协议/槽位 enum 顺序变更要同步两端与 NBT 兼容处理；追加 TF 保持旧 ordinal，不要任意插到中间。
3. 完成后 `python tools/build_mod.py` → `validate_assets.py` → `verify_npu.py`；改动大时跑真实客户端或临时 Fabric 自检。自检临时模组用命名主模组 JAR 作重映射 classpath，避免模组 override 方法名（映射后的 `method_*`）漏改。
4. 升版本需更新 `gradle.properties`、更新或新增测试/期望、写新 CHANGELOG、重打包并保留旧 dist 发行件；不要改写旧 CHANGELOG 或重写已发布标签。更新 README/验证证据后提交并推送，部署给玩家前在备份存档实测。
