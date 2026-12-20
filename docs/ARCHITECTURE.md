# Neon Chassis Ultra 架构与维护入口

> 对应源码：**1.6.0-Ultra**（Minecraft 1.20.1 / Fabric / Java 17+）。2026-12-20 编写并随本轮修复更新。本文是导航与设计说明；版本改动、数值证据见 [CHANGELOG_1.6.0-Ultra.md](CHANGELOG_1.6.0-Ultra.md)，更早版本说明保留原文。

## 1. 整体思路

模组提供装饰方块、硬件物品、装机界面、可放置的带配置机箱，以及一台有真实槽位的组装台。

- **注册层**：`NeonRegistries` / `NeonBlocks` 注册放置方块、机箱/硬件物品、方块实体与菜单类型；`NeonChassis` 负责两个创造标签及网络动作分发。
- **规则层**：`AssemblyLogic` 是服务端权威规则与组装台槽位操作。`inspect(Inventory)` 只读评估，同时用于客户端遥测和服务器校验；`install/eject/clear` 从/向玩家背包移动；`assemble` 从台面实际物品产出 NBT 成品。
- **持久存储层**：`AssemblyBenchBlockEntity` 是组装台的 9 槽 `Inventory`；`AssemblyScreenHandler` 只负责槽位同步与菜单生命周期；`PcCaseBlockEntity` 保存已放置的成品机箱配置。
- **界面层**：`client.AssemblyScreen` 绘制/处理点击/发包；`AssemblyOpener` 打开真实容器；`client.NeonClient` 注册渲染与回执接收。
- **世界表现层**：`NeonBlocks` 负责组装台入口/掉落、显示器 OS、机箱放置掉落与家具碰撞设置；`WireLinker` 是简单的红石线美化逻辑，不等同于完整线缆系统。

## 2. Java 源文件地图

源根：`src/main/java/dev/neonchassis/`，**15 个 `.java`** 文件 → 编译为 **27 个运行时 class**（含枚举、内部类和 Result/Inspection/Features 等记录）。

| 文件 | 角色 | 修改时关注 |
| --- | --- | --- |
| `NeonChassis.java` | `ModInitializer` 主入口 | 创造标签（`main` / `cases`）；注册 C2S `assembly_action`（byte action、int bay、int playerSlot），切到 server 线程后仅在当前菜单为 `AssemblyScreenHandler` 且 `canUse(player)` 为真时分发 `AssemblyLogic.install/eject/clear/assemble`；发送 `assembly_result`（success、close、message）并 `screen.sendContentUpdates()` |
| `NeonRegistries.java` | 注册与数据表 | 23 放置方块、8 命名机箱 + 通用 pc_case、42 普通硬件 + Orange Pi 4 Pro = 43 个 `PartItem`；`ASSEMBLY_BENCH_BE` 方块实体类型；`IGPU` 给现有 15 款 CPU；`ORANGE_PI_4_PRO` 能力；`part(name,type,socket,watts,supply[,npu[,features]])` |
| `NeonBlocks.java` | 方块设置/行为 | `decor()` 统一 `.nonOpaque()`（渲染修复）；`AssemblyBenchBlock implements BlockEntityProvider`，首次开台移动 1 个手持机箱、`onStateReplaced` 破坏掉落并清空；`GamingDeskBlock` 单格化兼容旧 PART；`MonitorBlock` OS 轮换；`PcCaseBlock` 放置/破坏/选取 NBT |
| `AssemblyBenchBlockEntity.java` | 台面持久容器 | `SIZE=9`；`DefaultedList<ItemStack>`；实现 `Inventory`；NBT 列表 `Items` 每项 `Slot` + `ItemStack.writeNbt`；`canPlayerUse` 检查方块实体仍在及距离；不实现 ticker |
| `AssemblyLogic.java` | 规则核心 + 台面操作 | `Inspection(ready,message,draw,supply,npu,board,cpu,hasRam,hasGpu)` 共享只读评估；`acceptsBay`；`install` 只取 1 个且检测空槽/类型/集成 CPU 冲突；`eject` 整件取回；`clear` 全部返还；`assemble` 调 `createOutput` + `consumeBays` + 给玩家/掉落；溢出掉落见 `giveOrDrop` |
| `AssemblyOpener.java` | 开界面 | 仅服务端 `open(world,player,bench)`，玩家实体打开 `AssemblyScreenHandler` 工厂；`isCase` 检查 `PcCaseItem` |
| `AssemblyScreenHandler.java` | 菜单/同步 | 服务端 backing 为真实 BE；客户端 backing 为 `SimpleInventory(9)`；仅添加 9 个起点 `(-10000,-10000)` 的同步用 `Slot`（界面自绘，不用 vanilla 格子），不把玩家背包格加入菜单；重写 `onSlotClick` 为空禁止 vanilla 取放绕过规则；`canUse` 服务端验证 BE 仍在/距离；对外 `getBenchInventory`、`getBenchStack` |
| `PartType.java` | 槽位枚举/网络顺序 | `CASE, BOARD, CPU, COOLER, RAM, RAM2, GPU, STORAGE, PSU`。9 槽 enum ordinal 同时是 BE 存储下标、NBT 键和 UI 行；修改顺序/增删槽位须迁移旧 NBT/客户端一致 |
| `PartItem.java` | 硬件物品与能力 | 字段 `type/socket/watts/supply/npu`；`Features` 的 `hasIgpu/hasLpddr/hasIntegratedCpu` 决定可选规则；描述字段 `socName/cpuDescription/igpuName` 只用于展示，不能当能力开关；tooltip 分行显示 SoC/CPU/iGPU/NPU/LPDDR/集成板说明 |
| `PcCaseItem.java` | 可放置机箱物品 | `caseId`、翻译键 `item.neonchassis.<caseId>`；tooltip 从根层 NBT `case/board/cpu/cooler/ram/ram2/gpu/storage/psu/watts/npu` 读取；`hasBuild = assembled 为真 OR 旧 cpu 字符串存在`；NPU 缺省 0；通用物品翻译键 `item.neonchassis.pc_case` |
| `PcCaseBlockEntity.java` | 已放置机箱 BE | `data` 放在 `{build:{...}}` 子标签；`PcCaseBlock` 放置复制物品根 NBT 到 data，破坏/替换掉落/中键选取恢复同配置 |
| `WireLinker.java` | 外观性自动铺线 | 放置电子方块时向周围范围找最近电子方块并尝试铺红石线；不是线缆/网络系统 |
| `OsModifierItem.java` | OS 切换标记物品 | 仅 `MonitorBlock.onUse` 使用，无其他逻辑 |
| `client/NeonClient.java` | `ClientModInitializer` | 绑定 `AssemblyScreen`；接收 `assembly_result` 读 success/close/message 并切 client 线程调用 `AssemblyScreen.receiveAssemblyResult`；`neonchassis.verifyCreative` 调试打印 |
| `client/AssemblyScreen.java` | 装机 GUI（420×240，自绘） | 读同步槽 `handler.getBenchStack`；`init` 聚焦首个非空槽；点击背包格判断目标槽并发 `ACTION_INSTALL`；点击非空台面槽发 `ACTION_EJECT`；CLEAR/ASSEMBLE 发对应动作；`awaiting` 期间忽略点击；成功/失败回执；`drawBuildPreview` 3D 预览；右侧详情与底部遥测（`AssemblyLogic.inspect`） |

## 3. 组装台流程（1.6.0 起）

### 打开与退出

1. 服务端 `AssemblyBenchBlock.onUse` 先取 BE。若 `CASE` 槽为空：必须**主手**持有 `PcCaseItem`，把持有堆叠中的 **1 个**复制到 `CASE` 槽、原堆叠减 1（空则清手）；否则动作栏提示。若 `CASE` 非空，直接打开现有项目（空手也行，手持别的机箱也不会覆盖）。
2. `AssemblyOpener.open` → `SimpleNamedScreenHandlerFactory` → 服务端构造 `AssemblyScreenHandler(syncId, playerInv, bench)`，客户端由 `ScreenHandlerType` 工厂构造同步副本 `SimpleInventory(9)`。打开菜单时 vanilla 容器同步把 9 个槽发送到客户端。
3. 关闭界面（Esc/走远触发 `canUse` false）只结束观看，不返还、不清空。`AssemblyBenchBlock.onStateReplaced` 在方块被移除/替换时检查旧 BE，`world.isClient` 为假则 `ItemScatterer.spawn` 掉落全部槽再 `bench.clear()`，避免跨维度或手滑丢失。
4. 方块实体写入区块 NBT；`AssemblyBenchBlockEntity.readNbt/writeNbt` 的自检用 `createNbtWithId()` → `BlockEntity.createFromNbt` 进行了真实重建验证（见 changelog/validation）。

### 玩家点击到服务端动作

- **放入**：`AssemblyScreen.mouseClicked` 命中背包格，若有普通 `PartItem`：RAM 优先选空 `RAM1`，否则空 `RAM2`，都满本地提示；其他件目标为 `part.type.ordinal()`；空槽且非集成板 CPU 冲突时 `sendAction(ACTION_INSTALL,bay,invSlot)`。把焦点设到目标槽。服务端 `AssemblyLogic.install` 再验证：菜单/范围、背包索引 0..35、非空、`acceptsBay`、目标槽必须空、不能给集成板装独立 CPU、已有独立 CPU 时不能直接装集成板；通过后 `copyWithCount(1)` 放槽，原堆叠 `decrement(1)`，空则置 `ItemStack.EMPTY`。**只放一个**，原堆叠剩余留在玩家背包。
- **取回**：点击左侧有物品的槽（行边界由 `ROW_Y + i*ROW_STEP` 计算）→ `ACTION_EJECT,bay,-1` → 服务端 `AssemblyLogic.eject` 把该槽物品副本 `giveOrDrop` 给玩家；成功入包或溢出掉落均清槽。空的槽点击只切焦点。
- **清空**：CLEAR → `ACTION_CLEAR` → 遍历全部槽返还/掉落，清空。
- **完成组装**：按钮 / `ACTION_ASSEMBLE` → `sendAction` 设 `awaiting=true`，显示“正在组装…”，所有交互暂时忽略防连点；服务端 `AssemblyLogic.assemble` 通过 `inspect` 才创建成品、消耗所有非空槽各 1（当前每槽一件，所以全部变空）并 `giveOrDrop(out)`；发送回执 `success=true,close=true` 客户端聊天栏输出并 `setScreen(null)`。失败则 `success=false,close=false`，顶部红字显示原因，`awaiting=false` 可继续修改。成功/失败都发 feedback；安装/取回/清空也回一条反馈并复位 awaiting。
- `ScreenHandler.onSlotClick` 完全空实现，客户端也不加玩家背包到 `slots`，因此不能用数字键交换、Shift 点击、丢弃键把台面物品绕过 `AssemblyLogic` 拿走。自定义 3D 槽位显示位于屏幕外，不参与 `HandledScreen` 的焦点/高亮。

### `AssemblyLogic.inspect` 规则（客户端/服务端共用）

`Inspection` 的 `draw` 已含 `BASE_DRAW=40`；`supply` 取 PSU 的 `supply`；`npu` 为所有非空配件 npu 之和（包括 Orange Pi 3 TOPS 及 285K 的 13）。检查顺序大致是：槽位数据/类型 → 机箱 → 主板 → CPU/集成冲突/插座 → 散热 → 内存 → 显卡 → 存储 → 电源/余量。

| 项 | 1.6.0 行为 |
| --- | --- |
| 机箱 | CASE 必须 `PcCaseItem`；没有则缺机箱 |
| 主板/SoC | BOARD 必须普通 `PartItem` 且 type BOARD；Orange Pi 是 `hasIntegratedCpu=true` 的 BOARD |
| CPU | 普通板必须有 CPU 且 `board.socket == cpu.socket`（非空）；集成板 CPU 槽必须为空，出现独立 CPU 报错；集成板无需比较 socket |
| 散热/存储/电源 | 三者仍需安装；PSU `supply>0`，`draw*10 <= supply*9`（90%，整数计算） |
| 显卡 | `hasGpu` 真可直接用；空时仅当 `cpu.hasIgpu || board.hasIgpu` 允许；否则提示缺独显/核显。既支持 iGPU 又另装独显也合法 |
| 内存 | `hasRam = RAM 或 RAM2 非空`；`board.hasLpddr` 为真时 RAM1/RAM2 都可空且仍可另装；否则至少一条，不要求必须在 RAM1（单条在 RAM2 也按至少一条接受） |
| RAM2 槽物品 | 任意 `PartType.RAM` 或 RAM2 类型均可入 RAM2；普通硬件按自身类型入同 ordinal 槽；CASE 仅收 `PcCaseItem` |
| 功耗 | 40 + 所有非 PSU 且非空 PartItem 的 `watts`；空槽不贡献功耗，集成 Orange Pi 自身 `watts=0`；PSU 自身不加入 draw |
| NPU | 所有已装硬件 npu 求和；普通件为 0；当前 15 款 CPU 与 Orange Pi 有非零值；旧版 PC NBT 缺 npu 读 0 |

> 能力位建模：现有 15 款 CPU 全部有 iGPU（`IGPU`），普通 5 款桌面主板没有 LPDDR/iGPU/集成 CPU；Orange Pi 4 Pro 是带集成 CPU、iGPU、LPDDR5 的 BOARD。若新增 CPU/主板，优先在 `PartItem.Features` 声明能力，不要把显示名判断散落到规则里。`PartType` 顺序是网络协议和 NBT 槽位的一部分，跨版本客户端/服务端不兼容。

## 4. 物品 NBT 与持久化契约

- **配置完成的机箱物品**（`PcCaseItem` 根层 NBT）：键 `case, board, cpu, cooler, ram, ram2, gpu, storage, psu` 中实际安装的槽才写入，值均为对应物品注册 ID 的 path（如 `orange_pi_4_pro`、`amd_9800x3d`、`rog_hyperion`）；`watts`、`npu` 为整数。1.6.0 起额外写 `assembled:1b`。旧版成品没有 `assembled` 但有 `cpu`，tooltip 兼容两种。仅用空的普通机箱没有这些 NBT。
- **放置后的机箱**：`PcCaseBlock.onPlaced` 把物品根 NBT 复制到 `PcCaseBlockEntity.data`（无 `case` 则补上机箱 ID）；`PcCaseBlockEntity` 以 `{build:{...}}` 存储；破坏/替换时 `PcCaseBlock.onStateReplaced` 根据 `data.case` 选 `PcCaseItem` 并 `setNbt(data.copy())` 掉落；`getPickStack` 同理。不要把物品根层和 BE `build` 子层混淆。
- **组装台**：`AssemblyBenchBlockEntity.createNbtWithId()` 产出 `{id:"neonchassis:assembly_bench", Items:[{Slot:0b,id:"...",Count:1b,...},...]}`。`Slot` 是 `PartType.ordinal`；空槽不写入；`readNbt` 清空后按 `Slot & 0xFF` 恢复 `ItemStack.fromNbt`；栈内全部 NBT 原样保存（实测把组装好的配置物品放入 RAM2 测试槽也能往返）。多出的/负 slot 忽略；`getStack` 越界返回 EMPTY。
- 当前每槽设计容量为一件；`setStack` 只按通常堆叠上限截断但不阻止外部代码放多件。组装消耗每非空槽 1 个，因此正常界面流程会把槽清空；若外挂/命令塞入多件，剩余仍在台面。注意此边界以后再决定是否强制 `getMaxCountPerStack()==1`。

## 5. Orange Pi 4 Pro 数据与命名

- 注册 ID `neonchassis:orange_pi_4_pro`，显示名两种语言均为 **Orange Pi 4 Pro**，在普通 `PARTS` 表/创造主标签列出，复用一个 `PartItem`。
- `type=BOARD`，`socket=null`，`watts=0`（不虚构 TDP；基础 40W 仍计入），`supply=0`，`npu=3`；`Features.socBoard("Allwinner A733", "2 × Cortex-A76 + 6 × Cortex-A55", "Imagination BXM-4-64", true)` → hasIgpu=true, hasLpddr=true, hasIntegratedCpu=true。来源依据：用户提供的规格；官方产品页 SoC/CPU/GPU/NPU/LPDDR5 核对（见 CHANGELOG 链接）。
- 工具提示分开标注产品名、SoC、CPU 核心配置、iGPU、NPU、板载 LPDDR5；GUI 聚焦显示。**A733 不是另一件要单独选择的 CPU，也不是产品名。**
- 典型最小合法配置：CASE + Orange Pi BOARD + COOLER + STORAGE + PSU；不算 CPU/GPU/RAM/RAM2。加独显/内存也合法；给集成板加独立 CPU 被拒绝。功耗由实际已装件决定（例如 40+8+6=54W，850W PSU 有充足余量，NPU 3）。产出 NBT 无 `cpu/gpu/ram/ram2` 键，但有 `assembled:1b`。
- 美术：`models/item/orange_pi_4_pro.json`（325 elements，parent `minecraft:block/block`）、`textures/item/orange_pi_4_pro_3d.png`（256×256 调色板）和 `orange_pi_4_pro.png`（128×128 透明图标）由 `tools/generate_orange_pi_assets.py` 原创绘制，MIT；详见 ASSET_SOURCES。

## 6. 资源与数据

- `src/main/resources/fabric.mod.json`：id `neonchassis`、name `Neon Chassis Ultra`、version `${version}`（打包时替换为 gradle.properties 当前版本），主入口 NeonChassis，客户端入口 NeonClient，依赖 loader ≥0.15.0、MC ~1.20.1、Java ≥17、Fabric API。
- `assets/neonchassis/lang/en_us.json`、`zh_cn.json`：所有物品/方块/工具提示/GUI 消息；新增键含 `item.neonchassis.orange_pi_4_pro`、`tooltip.neonchassis.{soc,cpu,igpu,igpu.builtin,lpddr,integrated_board}`、`gui.neonchassis.working`、`message.neonchassis.{bay_full,ram_full,not_installable}`。部分画面常量文本（3D BUILD PREVIEW、已装 n/8、SoC 前缀）直接写在 Java。
- `assets/.../blockstates`、`models/block`、`textures/block`：23 个放置方块、32,856 元素、256×256 调色板贴图；**本轮没有改动这些模型**，修复在方块属性 `.nonOpaque()`。UV/贴图透明不是蓝洞原因，不要误删调色板透明区。
- `models/item`/`textures/item`：51 个 3D 手持模型 + 配套图标（23 方块物品图标+51 硬件图标=74 个 128×128 图标）与 `os_modifier` 小图。GUI `textures/gui/assembly.png` 420×240 背景保留原样；3D 预览代码位置修复。
- `data/neonchassis`：方块战利品表与 `appliances` tag；`ASSET_CREDITS.txt` 与 `licenses/` 随 JAR 分发不可删。

## 7. 工具、构建与验证

| 工具 | 作用/注意 |
| --- | --- |
| `tools/build_mod.py` | **1.6.0 新增** 一键离线构建：读 gradle.properties 版本，javac --release17（15 java）→ `build/classes/java/main-<version>` → 命名 JAR → TinyRemapper(named→intermediary，yarn-mappings.tiny，--ignoreConflicts) → `package_jar.py`。需要 JAVA_HOME/JDK21、`.build-libs/{minecraft-named,annotations,remapped,tiny-remapper,mapping-io,yarn-mappings}` 以及本地 `compile-libs/`、`remapper/`（被 Git 忽略） |
| `tools/package_jar.py` | 基线 `build/libs/neonchassis-1.0.1.jar` 提供清单/旧基础资源，使用 `build/classes/neonchassis-<VERSION>-intermediary.jar` 全部 class、当前 `src/main/resources` 与 LICENSE；读 `mod_version` 自动定位输出 `dist/neonchassis-1.20.1-<VERSION>.jar`；断言嵌入版本、资源哈希与 class 集一致（不再硬编码 class 数 24） |
| `tools/verify_npu.py` | 更新为 1.6 断言：43 PartItem/8 cases、15 CPU 的 IGPU 标记、11 GPU 与功耗表、无 iGPU 分支存在源码；Orange Pi 元数据/翻译/资源、共享 inspect、9 槽 BE NBT、动作协议、ScreenHandler 防 vanilla 点击、预览 -150 补偿；成品 JAR 27 class 且无 named Text/ItemStack/Registry 引用、版本嵌入。改数据/协议/实现后同步维护 |
| `tools/validate_assets.py` | 23 方块模型尺寸/边界/UV、贴图/图标、3D 手持模型与 GUI 尺寸；PARTS 现包含 orange_pi_4_pro（总计 51 个 3D 手持物品模型、74 个 128×128 图标）。改模型/新物品必须更新此集合 |
| `tools/generate_orange_pi_assets.py` | 1.6 新增；生成 Orange Pi 原创图标+3D 模型三个输出，需要 Pillow/numpy；可重复，不改旧资产 |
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

1.6 最终验证记录：validate exit0（23 方块模型、74 图标、51 个手持 3D 模型）；verify exit0（`NEONCHASSIS_VERIFY_OK`）；Fabric 自检 54/54（详见 `validation/1.6.0-Ultra/selftest.txt`）；隔离客户端实际启动/放置/交互/保存重启（边界见 CHANGELOG）。`.work/` 是临时下载的测试运行时，不属于源码；需要时重搭，主验证输出已复制到 `docs/validation/1.6.0-Ultra/`。

## 8. 历史问题与已知限制（来自文档/测试）

- **1.4.0 创造栏重复条目崩溃**：旧 `others/diagnostics` 日志是 1.4.0，1.4.1 已拆独立 `neonchassis:cases` 标签并验证；当前保留该拆分。旧日志不能直接作为 1.6 复现证据。
- **1.5.0 单条内存无反应**：旧版 RAM2 的 -1 被统一拒绝、失败文本只在被 GUI 遮挡的行动栏；1.5 已引入可选 RAM2、S2C结果、awaiting、失败红字等。1.6 保留并改成真实槽位，不会退回旧索引模型。
- **文档明示尚未实现**：放置后的机箱内部没有按已装部件逐件动态渲染；显卡扇叶无旋转动画；PC 与显示器的完整自动导线/网络未实现（`WireLinker` 仅铺红石外观）；家具仍是单格碰撞。
- **1.6 验证边界**：最终 JAR 预览位置修复通过代码/静态/编译核对，但修复后 GUI 没重新截图（测试窗口最后被最小化）；EJECT/CLEAR 鼠标路径未逐项实机点测（核心逻辑自检覆盖，安装已实机）；未测多人并发同台、大型整合包/光影兼容；Orange Pi `watts=0` 是缺少功耗规格时的显式设计选择，不代表实际零功耗。真实发布前可请用户在自己的备份存档/整合包中复核预览与完整流程。
- 历史 CHANGELOG 中引用的 `model-research/`、`build/runtime-*` 等是整理前旧路径，实际文件在 `others/` 或 `build/` 已被忽略的本地缓存中；历史文档不改写。

## 9. 按症状找入口

| 症状/需求 | 先看 | 同时核对 |
| --- | --- | --- |
| 放置家具/机箱后地面变透明/蓝洞 | `NeonBlocks.decor()` 的 `.nonOpaque()` 是否被改回；`AbstractBlock.Settings` | `validate_assets.py` 只检查几何边界，不检测遮挡剔除；实机放置截图 |
| 3D 预览飞出框/挡住右侧详情 | `AssemblyScreen.drawBuildPreview` 的 translate/rotation/scale 顺序与 `-150Z` 补偿；`DrawContext.drawItem` 内部平移 | 不要随意删 `-150`；`verify_npu.py` 有断言 |
| 半成品退出消失/重开为空 | `AssemblyBenchBlock.onUse`、`AssemblyBenchBlockEntity.read/writeNbt`、服务器槽同步 `AssemblyScreenHandler.addSlot`、`NeonChassis.handleAction` | 打开是否成功移入 CASE；服务端当前菜单/距离检查；`onStateReplaced` 掉落；NBT `Items` 是否保存 |
| 背包点物品没放入/放错槽/重复扣物品 | `AssemblyScreen.mouseClicked` 目标槽推导与 `sendAction`；`AssemblyLogic.acceptsBay/install`；`awaiting` | RAM1/RAM2空槽规则、已有配件/localized 提示、背包索引0..35、服务器 `sendContentUpdates` |
| 点击槽位无法取回/CLEAR 没返还/物品掉地 | `AssemblyScreen.mouseClicked` 行命中、`ACTION_EJECT/CLEAR`；`AssemblyLogic.eject/clear/giveOrDrop` | `awaiting` 是否卡住、背包空位与掉落位置、`canUse` |
| 合法配置被拒/非法通过/功耗 NPU 错误 | `AssemblyLogic.inspect` 与服务端 `assemble`；`PartItem.Features`、`NeonRegistries` 数据 | 客户端遥测也走 inspect；`verify_npu.py` 数值表；自检边界 90% |
| Orange Pi 不认/可装独立 CPU/无 NPU/无 LPDDR | `NeonRegistries.ORANGE_PI_4_PRO`、`PartItem.Features`、工具提示/NBT `assembled` | 旧 NBT 是否缺 cpu；配方/资源 id；`PcCaseItem.hasBuild` |
| 机箱放置/破坏后配置丢失 | `PcCaseBlock` 的 onPlaced/onStateReplaced/getPickStack、`PcCaseBlockEntity`、`PcCaseItem` | NBT 根层 vs build 子层；`assembled`/旧 cpu 兼容；铁砧重命名 |
| 创造栏崩溃/翻译键显示原文 | `NeonChassis.onInitialize` 两个标签、`NeonRegistries.CASES/PARTS`、语言 JSON | 物品 `getTranslationKey`（含 pc_case）；旧 1.4.0 日志版本 |
| 模型/贴图/图标/3D 手持显示异常 | `tools/validate_assets.py`、新物品生成脚本、`ASSET_SOURCES`/`licenses` | 先备份成品 JAR；不要改调色板透明区域误当垃圾 |
| 构建失败/重映射找不到类 | `tools/build_mod.py` 的 classpath、`.build-libs/compile-libs`/`remapper`、`gradle.properties` | package_jar class 数与版本动态读数；`build/libs/neonchassis-1.0.1.jar` 基线；不要运行会覆盖 dist 的旧日志命令 |

## 10. 建议修改流程

1. 确认 Git 工作树状态，基于当前 `main`/已提交的 1.6.0 基线建修复分支。不要提交 `others/`、`.build-libs/`、`.work/`、`build/`（都被忽略）；`dist/` 当前 JAR 属受控交付物。
2. 规则改动先改 `AssemblyLogic.inspect`/`PartItem.Features`/`NeonRegistries` 单一数据源；UI 从 inspect 读数，不要再复制计算。协议/槽位 enum 顺序变更要同步两端与 NBT 兼容处理。
3. 完成后 `python tools/build_mod.py` → `validate_assets.py` → `verify_npu.py`；改动大时跑真实客户端或临时 Fabric 自检。自检临时模组用命名主模组 JAR 作重映射 classpath，避免模组 override 方法名（映射后的 `method_*`）漏改。
4. 升版本需更新 `gradle.properties`、更新或新增测试/期望、写新 CHANGELOG、重打包并保留旧 dist 发行件；不要改写旧 CHANGELOG 或重写已发布标签。更新 README/验证证据后提交并推送，部署给玩家前在备份存档实测。
