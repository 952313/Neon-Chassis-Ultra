# Neon Chassis Ultra 架构与修 Bug 入口

> 对应源码：1.5.0-Ultra（Minecraft 1.20.1 / Fabric / Java 17+）。本文件是 2026-12-20 整理工作区时基于源码、构建工具与既有文档写成的导航，**不是新的 Bug 报告，也不表示任何未修复问题已解决**。具体的路径与行为以当前源码为准。

## 1. 整体思路

这是一个“装饰方块 + 电脑硬件物品 + 装机界面 + 可放置的带配置机箱”的模组：

- **注册层**：`NeonRegistries` / `NeonBlocks` 注册家具、机箱、普通硬件、机箱方块实体与菜单类型；`NeonChassis` 负责两个创造标签和网络包接收。
- **组装规则层**：`AssemblyLogic.assemble` 只在服务端按玩家背包槽位校验配件、计算功耗/NPU/接口，然后消耗材料并输出带 NBT 的机箱。
- **界面层**：`client.AssemblyScreen` 负责选件、遥测、3D 机箱转台预览与发包；`AssemblyOpener` / `AssemblyScreenHandler` / `client.NeonClient` 是打开与同步的配套。
- **世界层**：`NeonBlocks` 内的方块负责组装台入口、显示器系统切换、机箱 NBT 存取；`PcCaseBlockEntity` 存放置后的配置，`WireLinker` 在放置电子方块时尝试铺设红石线。

普通物品注册表里的 `PartItem` 是数据来源；界面显示和服务器规则各自计算一次遥测。**修改功耗、接口、NPU 或槽位顺序时，要同时检查这两条路径和校验脚本。**

## 2. Java 源文件地图

源根：`src/main/java/dev/neonchassis/`，共 14 个 `.java` 文件；编译成 24 个运行时 class（含枚举、内部类与 `AssemblyLogic$Result`）。

| 文件 | 角色 | 修改时重点关注 |
| --- | --- | --- |
| `NeonChassis.java` | `ModInitializer` 主入口 | 创建主标签 `neonchassis:main` 和命名机箱专属 `neonchassis:cases`；注册 S2C 包 ID `assembly_result`；注册 C2S `assemble` 接收器：读 `PartType.values().length` 个 VarInt，确认当前 `ScreenHandler` 是 `AssemblyScreenHandler`，调用 `AssemblyLogic.assemble`，再发结果 |
| `NeonRegistries.java` | 注册与数据表 | 方块/物品/方块实体/菜单类型的 ID；8 个命名机箱 `registerCase`；19 个 `decor`（加组装台、电竞桌、显示器、通用机箱共 23 个放置方块）；普通配件 `part(name,type,socket,watts,supply[,npu])`；物品组/ID 的修改会影响 `verify_npu.py` 与语言/资源键 |
| `NeonBlocks.java` | 方块行为与设置 | `AssemblyBenchBlock.onUse` 是组装界面入口；`GamingDeskBlock` 单格化并兼容历史 `PART` 状态；`MonitorBlock` 用 `OsModifierItem` 轮换 `Os` 属性；`PcCaseBlock` 放置/掉落/选取时复制并恢复机箱 NBT |
| `AssemblyLogic.java` | 服务端组装核心规则 | 校验槽位数、机箱是否在主手背包槽、重复槽位、类型匹配、可选 `RAM2`、主板/CPU 接口、电源余量；计算 `draw=40+各配件watts`、`supply=PSU.supply`、`npu` 求和；写入 NBT，扣材料，给成品或掉落；返回 `Result(success, Text)` |
| `PartType.java` | 槽位枚举 | 顺序：`CASE, BOARD, CPU, COOLER, RAM, RAM2, GPU, STORAGE, PSU`。网络两端靠同一顺序解释 VarInt 数组；改顺序/增删槽位必须两端一致并同步改 UI |
| `PartItem.java` | 普通硬件物品 | `type/socket/watts/supply/npu` 元数据；旧构造委托给 6 参数构造；CPU 悬浮提示显示 `tooltip.neonchassis.npu` |
| `PcCaseItem.java` | 可放置机箱物品（`BlockItem`） | 通用与命名机箱都用它；`getTranslationKey()` 按 `caseId`；悬浮提示从 NBT 的 `CONFIG_KEYS` 读取 `case/board/cpu/cooler/ram/ram2/gpu/storage/psu`，重建注册名显示；缺 `npu` 默认 0；只有 `cpu` 为字符串才算已组装 |
| `PcCaseBlockEntity.java` | 放置机箱的方块实体 | 内存字段 `data`；`writeNbt` 写入 `build` 子复合标签，`readNbt` 从 `build` 复制回来 |
| `AssemblyOpener.java` | 界面打开入口 | 仅 `Hand.MAIN_HAND` 且物品是 `PcCaseItem`；只在服务端调用 `openHandledScreen`，将玩家库存选中槽 `selectedSlot` 作为机箱槽传给 `AssemblyScreenHandler`；返回 `TypedActionResult` |
| `AssemblyScreenHandler.java` | 服务端菜单/同步 | 用单值 `PropertyDelegate` 将 `caseSlot` 同步到客户端；`canUse` 当前恒为真；`quickMove` 不转移物品；本身没有槽位映射，背包格完全由客户端自定义绘制/命中 |
| `WireLinker.java` | 电子方块自动连线尝试 | 向周围 ±8/±2/±8 找曼哈顿距离最近的电子方块，若距离 ≤16 则沿 X 再 Z 铺 `REDSTONE_WIRE`（只替换空气/已有红石线，下面须是固体）；不是实际线缆/网络系统 |
| `OsModifierItem.java` | 系统切换工具物品 | 仅作为 `MonitorBlock.onUse` 的判定标记，无其他逻辑 |
| `client/NeonClient.java` | `ClientModInitializer` | 绑定 `AssemblyScreen` 到菜单类型；注册 `assembly_result` 的客户端接收器并在 client 线程调用 `AssemblyScreen.receiveAssemblyResult`；仅在 JVM 属性 `neonchassis.verifyCreative=true` 时执行创造标签条目验证打印 `NEONCHASSIS_CREATIVE_VERIFY ...` |
| `client/AssemblyScreen.java` | 装机 GUI（主要交互面） | 420×240 面板；36 个玩家背包格的手动命中 `hoveredInventorySlot`/`inventoryIndex`；维护 `selected[]`、`focus`、`awaiting`、`statusMessage`；`mouseClicked` 处理选件/清空/完成组装；`send()` 写槽位数组；`receiveAssemblyResult` 恢复按钮/显示红色失败或成功关闭并聊天栏输出；`drawBuildPreview` 用当前所持机箱物品模型做 3D 旋转展示 |

## 3. 组装链路（从点击到 NBT 成品）

1. **打开**：玩家主手拿任意 `PcCaseItem` 对组装台右键。`NeonBlocks.AssemblyBenchBlock.onUse` 检查 `AssemblyOpener.isCase(stack)`；没有机箱时动作栏提示 `message.neonchassis.bench_needs_case`。打开只由服务端 `AssemblyOpener.open` 完成，并把当前 `selectedSlot` 写入 `AssemblyScreenHandler` 的 `caseSlot`。
2. **选件（纯客户端状态）**：`AssemblyScreen.init` 清空 `selected` 后把 `CASE` 槽设为 `caseSlot`。点击背包中普通 `PartItem` 时按 `part.type.ordinal()` 记录该背包槽；点击 RAM 时选第一槽 `RAM`，再点可放第二槽 `RAM2`，或取消已选。`CASE` 不能从背包格重新选择。焦点 `focus` 只用于右侧详情。红框/蓝框表示已选/悬停。
3. **提交**：点击右下“完成组装”且 `!awaiting` 时，`send()` 设 `awaiting=true`、显示“正在组装…”，按 `PartType.values()` 顺序向 `neonchassis:assemble` 发送每个 `selected[i]`（未选为 `-1`）。
4. **服务端校验与产出**：`NeonChassis` 的接收器读相同数量的 VarInt；若 `player.currentScreenHandler instanceof AssemblyScreenHandler`，取 `getCaseSlot()`，调用 `AssemblyLogic.assemble(player, slots, caseSlot)`，先发一条动作栏文本，再发送 `neonchassis:assembly_result`（布尔 success + 字符串 message）。
   - `AssemblyLogic` 检查槽位长度、`caseSlot` 范围、对应背包槽仍是机箱、`CASE` 槽只允许 `-1` 或 `caseSlot`。
   - `RAM2` 为 `-1` 是合法的（单条 RAM 可完成）；非空 RAM2 接受任意 `PartType.RAM` 物品；其余槽要求 `part.type == types[i]`，且所选背包槽不能重复（机箱槽也记入已用）。
   - 每件已选硬件的 `npu` 相加；功耗基数 40W，非 PSU 配件加 `part.watts`；PSU 取 `part.supply`。要求主板与 CPU 的 `socket` 非空且相等；`supply > 0` 且 `draw <= supply * 0.9`。
   - 通过后新建同种机箱 `ItemStack`，写 NBT：每个有选件的槽以小写槽名为 key，值是该物品注册 ID 的 **path**（`Registries.ITEM.getId(item).getPath()`）；`watts`、`npu` 为整数。随后把所有已选非机箱配件的对应背包槽各 `decrement(1)`，机箱槽 `decrement(1)`；`player.giveItemStack(out)` 失败则 `player.dropItem(out,false)`。
5. **客户端回执**：`NeonClient` 接收并切回 client 线程 → `AssemblyScreen.receiveAssemblyResult`。服务器拒绝或文本一般留在 GUI 顶部显示红色原因，`awaiting` 恢复为 false；成功时 `awaiting=false`、发白色聊天栏消息并 `client.setScreen(null)` 关闭界面。若此时已经不是 `AssemblyScreen`，客户端忽略回执。

### 修这条链路时要额外注意

- `selected[]`、`caseSlot`、背包实际内容分属客户端状态/同步字段/服务端背包。选件只记槽位号；是否仍为同一物品、是否被其它操作改动，应以服务端实际读取为准。
- `PartType` 顺序既是 UI 行顺序又是网络数组下标和 NBT key 来源；`CASE` 也占数组第 0 位，但左侧渲染循环把九种类型都画出来（标题/注释写“八个组件舱位”，显示计数只算非 CASE 的已选槽）。这是读界面代码时容易混淆的地方。
- 服务端和客户端各写了一套功耗/供给/NPU/接口计算逻辑，不是共用一个方法；只改一边会出现遥测和真实结果不一致。
- 现在没有协议版本字段；客户端/服务端安装不匹配的模组版本时，用不同 `PartType` 顺序解释包会出问题。

## 4. 物品元数据、NBT 与资源约定

- **普通硬件**：`NeonRegistries.register()` 中 `part(...)` 的数据是唯一注册源；`NeonRegistries.PARTS` 供主创造标签列出。当前代码 `verify_npu.py` 断言 42 个普通 `PartItem`、8 个命名机箱、15 个 CPU（含 11 个带 NPU 的移动/嵌入式型号）和 11 个 GPU。新增/改数值时同步检查静态表、工具提示、模型/贴图/语言。
- **机箱成品 NBT**：放在物品 NBT 根层；示例键为 `case`、`board`、`cpu`、`cooler`、`ram`、`ram2`、`gpu`、`storage`、`psu`、`watts`、`npu`。`case` 是例如 `rog_hyperion`/`pc_case` 的注册 path；`PcCaseItem` 用 `new Identifier("neonchassis", storedValue)` 重建物品 ID。空机箱无配置 NBT；有 NBT 不代表已装过，tooltip 以 `cpu` 字符串判断“已组装”，`npu` 缺省读 0。
- **放置后的 NBT**：`PcCaseBlock.onPlaced` 把持有物品的 NBT 复制到 `PcCaseBlockEntity.data`；没有 `case` 时补上机箱 ID 并 `markDirty()`。破坏/替换方块时 `onStateReplaced` 从非空 `data` 重建对应 `PcCaseItem` 并 `dropStack`；`getPickStack`（创造中键选取）同样带配置。方块实体的持久化结构是 `{build: {...}}`，与物品根层 NBT 不同一层。铁砧重命名等物品修改/旧 NBT 兼容是排错时值得跟踪的边界。
- **主代理入口**：`src/main/resources/fabric.mod.json` 声明 `main → dev.neonchassis.NeonChassis`、`client → dev.neonchassis.client.NeonClient`、mod id `neonchassis`、版本占位 `${version}`、依赖 `fabricloader >=0.15.0`、`minecraft ~1.20.1`、`java >=17`、`fabric-api *`。
- **资源**（`src/main/resources/assets/neonchassis/`）：
  - `lang/en_us.json`、`zh_cn.json`：物品、创造标签、GUI、tooltip 等翻译键；某些画面文本（“3D BUILD PREVIEW”“已装 n/8”等）直接写在 Java 里。
  - `blockstates/`、`models/block/`、`textures/block/`：23 个放置方块的方块状态/体素模型/256×256 调色板贴图；`models/item/`、`textures/item/` 是普通物品/机箱/硬件的图标与 3D 手持模型贴图；`textures/gui/assembly.png` 是 420×240 控制台背景；`os_modifier.png` 是小占位贴图。
  - `licenses/` 与 `ASSET_CREDITS.txt`：资产署名随 JAR 分发，清理目录时不能丢。
- **数据**（`src/main/resources/data/neonchassis/`）：方块战利品表 `loot_tables/blocks/*.json` 与 `tags/blocks/appliances.json`（`WireLinker.electronic` 使用该 tag）。

## 5. 工具、构建与验证

### 5.1 当前成品怎样来的

根说明与 `docs/CHANGELOG_1.5.0-Ultra.md` 记录：历史发布用 **JDK 21 的 `javac --release 17`** 编译命名类 → **TinyRemapper** 重映射为 intermediary → `tools/package_jar.py` 打包。命名/中间映射的依赖和 class 在 `.build-libs/`、`build/classes/`。这套流程在当前目录**没有一键脚本**；`build/javac-release-1.5.0-Ultra.args` 等原始命令参数/日志已移入 `others/build-history/build/`，只作为历史/重建参考，里面的绝对路径是旧机器的。

同时保留的标准入口是 `build.gradle`（Fabric Loom `1.6.12` + `maven-publish`，`archiveName=neonchassis`，Java 17）、`gradle.properties`（MC 1.20.1、Yarn `1.20.1+build.10`、Loader 0.16.9、Fabric API 0.92.2+1.20.1、mod_version 1.5.0-Ultra）和 `settings.gradle`。但项目没有 `gradlew`/`gradlew.bat`，当前环境 `Get-Command gradle` 找不到，本次未运行 Loom 构建，不能把“配置存在”当成“已在本机验证能 Gradle 构建”。

### 5.2 活动工具

| 工具 | 作用 | 现状/修改提示 |
| --- | --- | --- |
| `tools/verify_npu.py` | 无第三方依赖的静态/成品检查 | 读当前 `src` 源码文本、`lang`、`dist/neonchassis-1.20.1-1.5.0-Ultra.jar`；断言注册数量、CPU/GPU 数值表、NPU 默认、RAM2 可选分支、网络回执、3D 预览、源码字符串、24 个 class 且无命名 `Text` 引用等。**大量是字符串/数值精确断言**：改实现/改名/升版要同步更新期望与 JAR 路径，否则它失败不一定是新 Bug |
| `tools/validate_assets.py` | 资源结构与尺寸校验 | 需要 Pillow；校验 23 个方块模型 element 全在 `[0,16]`、方块/物品贴图尺寸 RGBA、3D 手持模型、73 个 128×128 图标、GUI 背景等；改模型/贴图后先跑它 |
| `tools/package_jar.py` | 用已编译类和当前资源重建成品 | 依赖 `build/libs/neonchassis-1.0.1.jar` 作基线、`build/classes/neonchassis-1.5.0-Ultra-intermediary.jar` 的 class、`src/main/resources` 与 `LICENSE`；硬编码 `VERSION`/输出到 `dist/neonchassis-1.20.1-1.5.0-Ultra.jar`，会删除同名旧输出并断言资源/类哈希；**升版时先改脚本再打包**。它不做 javac/TinyRemapper，不能把旧 class 当新源码产物 |
| `tools/runtime_smoke_test.py` | 启动隔离客户端并抓日志的冒烟脚本 | `--prepare-only` 会重建/清空 `runtime-test`、复制当前成品与 Fabric API，再启动游戏；依赖本机 Minecraft profiles/libraries。**硬编码 `C:\Users\19901\AppData\Roaming\.minecraft` 等旧机器路径，本机不存在，需先适配**；不是本次已运行的检查 |
| `tools/build_assets.py` + `mesh_render.py`、`minecraft_models.py`、`voxelize.py`、`preview_voxel.py`、`recolors.py` 等 | 由授权源模型重新烘焙家具/硬件体素模型、图标与预览 | 需 numpy/Pillow/trimesh 等；`tools/vendor` 留有 trimesh 源码，研究素材现在位于 `others/research/model-research`（路径已更新）。会写 `src/main/resources/assets/neonchassis` 和 `build/asset-previews`，不要在未备份/未验证时盲跑覆盖现有资产 |
| `tools/grab3d_download.py`、`grab3d_meta.py`、`fetch_url.py`、`extract_compile_deps.py`、`RegistryProbe.java` 等 | 素材下载/元数据、旧依赖提取、探针等辅助脚本 | `grab3d_*` 的研究目录已指向归档；`extract_compile_deps.py` 仍硬编码旧机 `.minecraft/mods/neonchassis-1.20.1.jar.disabled` 路径。它们不是日常修 Bug 必需 |

### 5.3 重打包前的注意点

- 运行 `tools/package_jar.py` 会重写 `dist` 里的当前成品，哈希/时间戳可能变化；已验证发布的 SHA-256 是 `c35c5d7c...`。修改后要重新验证、更新新版本记录（不要改旧 CHANGELOG），并确认 `verify_npu.py` 的 JAR 路径/版本常量仍匹配。
- 本次整理为了不污染验证结果，**没有执行重打包，也没有启动游戏**；只重新运行了 `validate_assets.py` 与 `verify_npu.py`，两者 exit 0。
- `.build-libs/` 体积较大，是离线编译/重映射的关键输入，仅在确定重建依赖链后才可以处置。

## 6. 已知历史问题与明确限制（来自现有文档/源码）

- **1.4.0 创造栏崩溃**：旧崩溃日志显示 `Accidentally adding the same item stack twice ... Creative Mode Tab: 霓虹机箱`，原因是共享 `pc_case` 方块的通用 BlockItem 与命名机箱同时进主标签。`docs/CHANGELOG_1.4.1.md` 记录已把命名机箱拆进独立 `neonchassis:cases` 标签并验证 `main=66, cases=8`。`others/diagnostics` 的日志属于 1.4.0 历史，当前源码为 1.5.0-Ultra，不要直接把旧日志当作现行复现。
- **1.5.0-Ultra 的修复**：`docs/CHANGELOG_1.5.0-Ultra.md` 记录单条内存时 `RAM2=-1` 被旧服务端统一拒绝、失败仅写动作栏被 GUI 挡住造成“点完成组装没反应”；当前代码已有可选 RAM2、`Result`、S2C 回执、`awaiting` 防重入、失败显示红字、3D 旋转机箱预览。若类似症状再次出现，先确认问题是否走不同路径（如 `currentScreenHandler` 不匹配、成功回执时界面已切换、其它校验失败），不要只复述旧根因。
- **文档明示尚未实现的项**（不是本次回归，也未被 1.5.0 冒称为完成）：放置后的机箱内部没有按实际已装部件逐件动态渲染；显卡扇叶没有机械旋转动画；组装电脑与相邻显示器之间的“自动导线/网络系统”没有真正实现（`WireLinker` 仅铺红石的外观性逻辑，不能等同于线缆系统）；家具仍统一为单格碰撞。
- **验证边界**：历史发布记录称做过真实客户端启动、创造栏枚举与静态/字节码检查，但 GUI 没有真人逐项鼠标点按的自动化结果。修复 UI/交互 Bug 后仍应在备份的测试存档里手工验证。
- 当前本次整理未做新的游戏内复现或运行时测试；不要将旧日志、静态脚本或文档声明当成新的游戏内验证。

## 7. 按症状找入口

| 你遇到的问题 | 先看哪里 | 同时核对 |
| --- | --- | --- |
| 启动/进入创造标签崩溃、注册 ID 错误 | `NeonChassis.java`（两个标签和网络接收）、`NeonRegistries.java`、`fabric.mod.json`、`lang` | 崩溃日志顶部版本/堆栈；`assets/neonchassis/lang` 键；`verify_npu.py` 对注册/标签的断言 |
| “完成组装”没反应、按钮一直灰、失败原因不显示、成功不关界面 | `client/AssemblyScreen.java` 的 `send/mouseClicked/receiveAssemblyResult`、`NeonChassis.java` 接收器、`client/NeonClient.java` 回执注册 | `AssemblyLogic.assemble` 返回哪条失败原因；`AssemblyScreenHandler.getCaseSlot` 与 `currentScreenHandler`；`awaiting` 是否有回执复位 |
| 合法配置被拒绝/非法配置通过；功耗、电源余量、接口、NPU 错误 | `AssemblyLogic.java`（服务端真相）；数据在 `NeonRegistries.java` 的 `part(...)` | `client/AssemblyScreen.java` 的 `drawForeground` 遥测副本；`PartItem`、`PcCaseItem` tooltip；`verify_npu.py` 数值表 |
| 选中的物品/槽位错位、内存双槽、36 格背包点击热区、焦点/清空 | `client/AssemblyScreen.java`（`PartType.values()` 顺序、`selected`、`inventoryIndex`/`inventoryScreenY`/`hoveredInventorySlot`、`mouseClicked`）；`PartType.java` | `AssemblyLogic` 对背包槽实际内容的复核；`AssemblyScreenHandler` 的 `caseSlot`；GUI 缩放/坐标 |
| 放置/破坏/中键取回机箱丢配置、铁砧改名后配置变化、旧存档读取 | `PcCaseItem.java`、`NeonBlocks.java` 的 `PcCaseBlock`、`PcCaseBlockEntity.java` | 物品 NBT 根层 vs 方块 `{build:...}`；`NeonRegistries.createCaseStack` 对未知 case 的通用回退；`case` 字段与 `cpu` 是否组装 |
| 家具模型悬空/越界/地板撕裂、电竞桌多块或拆错相邻桌 | `NeonBlocks.GamingDeskBlock`（历史 `PART` 兼容）、`NeonRegistries` 的方块注册；模型在 `src/main/resources/assets/neonchassis/models/block/` | `tools/validate_assets.py` 的 `[0,16]` 边界、`build_assets.py` 烘焙参数；`docs/CHANGELOG_1.4.1.md` 历史修复 |
| 显示器 OS 切换、自动铺线异常 | `NeonBlocks.MonitorBlock`、`OsModifierItem`、`WireLinker.java` 与 `NeonRegistries` 的 `onPlaced` 调用 | `NeonBlocks.Os` 状态属性、redstone 放置条件、`appliances` tag；文档明示自动线缆系统未真正实现 |
| 资源/贴图/3D 手持显示、创造栏条数、发布包缺文件 | `src/main/resources/assets/neonchassis/`、`data/neonchassis/`、`tools/validate_assets.py`、`tools/package_jar.py`、`tools/verify_npu.py` | 文件名与物品注册 ID 一致；先保留已验证 JAR；`others/source-release` 可对照发布快照 |

## 8. 建议的修复流程

1. **留存当前基线**：根目录已初始化 Git 仓库并托管到私有仓库 `952313/Neon-Chassis-Ultra`（`main` 为整理后的初始提交）。修改前确认工作树干净，按问题创建修复分支；不要提交 `others/` 备份或盲目覆盖 `dist/` 已发布成品。
2. **复现并记录版本**：明确用的是 `dist` 的 1.5.0-Ultra 还是自行构建，留存崩溃/日志版本号；必要时在备份存档和隔离目录测试，不直接污染正式存档。
3. **选择入口**：服务端规则/数据改动从 `AssemblyLogic`/`NeonRegistries` 开始；UI 从 `AssemblyScreen`；放置持久化从物品/方块实体；模型从资源或 `build_assets.py`。
4. **改完先静态校验**：`python tools/validate_assets.py`、`python tools/verify_npu.py`；如改的是校验器预期，确认是有意变更而不是为了“让测试变绿”。
5. **重新编译/重映射并重打包**：当前缺一键编译入口（这是下一步需要补的工程基础工作），不能只改 `.java` 就认为 `build/classes` JAR 已更新；`package_jar.py` 只打包已有 class。升版时更新脚本版本常量、成品名、文档与校验器，再运行打包。
6. **游戏内实测**：适配 `runtime_smoke_test.py` 的本机路径或手工启动隔离客户端；对组装台做真实点击、单/双内存、成功/失败回执、退出重进后的放置机箱 NBT 验证。
