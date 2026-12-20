# Neon Chassis Ultra 1.6.0-Ultra

基于 1.5.0-Ultra 的功能与修复版本。本轮处理截图中的地面渲染异常、组装半成品退出后不保留的问题、3D 预览漂移，以及可选配件规则和 Orange Pi 4 Pro 新硬件。

## 成品

- `dist/neonchassis-1.20.1-1.6.0-Ultra.jar`：1,557,662 字节，333 个归档条目，27 个已重映射的运行时 class。
- SHA-256：`5c5943af696662c79f5a6ed392a1989d09b9fb7147faecabf3d174ec9583dbb1`。
- 同时保留上一版 `dist/neonchassis-1.20.1-1.5.0-Ultra.jar`（哈希不变）供对照或回退。
- 模组版本现由 `gradle.properties` 的 `mod_version` 管理；`tools/build_mod.py` 会依次执行 `javac --release 17` → TinyRemapper（named → intermediary）→ `tools/package_jar.py`。

## 1. 修复放置非满格模型后地面出现方块大小的蓝洞

**现象（用户截图）：** 草地上的机箱、组装台等非满格方块周围/下方出现一块整格大小的纯色浅蓝区域，像地面顶面消失。

**原因：** `NeonBlocks.decor(...)` 创建的方块仍使用不透明整方块遮挡属性。1.4.1 之后它们已是远小于一格的体素模型，但区块网格器仍把其所在格当作完整遮挡体，剔除下方草方块的上表面；原模型的底面朝下从上方不可见，透出的清屏色就是图里的蓝色方块。

**修复：** `NeonBlocks.decor(...)` 统一追加 `.nonOpaque()`，让非满格模型不再遮挡/剔除相邻面。23 个放置方块都经此设置，因此家具、显示器、机箱、组装台一起修正，模型 JSON 与贴图不需要改动。`validate_assets.py` 仍断言全部元素保持在 `[0,16]`。

**实机验证：** 隔离客户端在超平坦草地用 `pc_case`、`assembly_bench`、`sofa` 实际放置并观察，三者下方草地纹理完整连续，没有蓝色空洞。证据截图见 `docs/validation/1.6.0-Ultra/placed-blocks-render-fixed.png`。

## 2. 组装台持久槽位：不再留在背包、退出不清空

1.5.0 的 `selected[]` 只是客户端记住的背包槽位号，关闭界面后选择状态消失，物品却仍在背包。现在改为真正的组装台容器：

- 新增 `AssemblyBenchBlockEntity`（方块实体 + `Inventory`，9 个槽位：CASE、BOARD、CPU、COOLER、RAM、RAM2、GPU、STORAGE、PSU），槽位顺序就是 `PartType.ordinal()`。用 `Items` NBT 列表持久化，每个条目记录 `Slot` 和完整 `ItemStack`（包括嵌套 NBT）；例如配置好的成品作为物品再存入时也不会丢 NBT。
- 新增 `assembly_bench` 方块实体类型；组装台实现 `BlockEntityProvider`。破坏组装台时 `ItemScatterer.spawn` 掉落全部槽位内容并清空，避免连同半成品一起消失或复制。
- 首次打开：主手拿着机箱对空组装台右键，只把**1 个**机箱从手持堆叠移入 CASE 槽，并打开界面。若台面上已有半成品（含机箱），空手即可再次右键打开；手持另一只机箱也不会覆盖当前项目。台面完全为空且没有主手机箱时仍提示原消息。
- 点击玩家背包/快捷栏中兼容的配件：服务端从该格**只取 1 个**放入对应空槽；原堆叠数量减 1，剩余留在背包。RAM 会自动先占 RAM1、再占 RAM2；槽位已有物品时不覆盖（提示先点击取回）。
- 点击左侧**已装槽位**：把该槽整件取回到玩家背包（背包满则掉落在脚边）。CLEAR 按钮把所有槽位退回背包/掉落。物品移动全部由服务端 `AssemblyLogic.install/eject/clear` 校验；`AssemblyScreenHandler` 重写了 `onSlotClick` 禁掉可绕过规则的 vanilla slot 操作。
- 关闭界面（Esc、走远）不触发返还；所有物品原样留在台面。重开界面后槽位、遥测、3D 预览恢复；最终 JAR 重启后世界正常加载。界面仅在操作时确认的原生 9 槽 `ScreenHandler` 同步模型保证客户端看到的是服务端真实槽位。`canUse` 验证玩家距离与方块实体仍在原位。
- 网络协议更新：`neonchassis:assemble` 的槽位数组包改为统一的 `neonchassis:assembly_action`（动作、槽位索引、玩家背包索引）；服务端执行后发送 `assembly_result`（success、close、message）。`awaiting` 状态防重复点击，失败保留 GUI 并显示原因，成功关闭 GUI 并在聊天栏给出功耗/NPU。只修改了同版本客户端/服务端协议，**1.6.0 的两端需要一起升级**。

**实测：** 在隔离世界打开组装台，放入 Orange Pi 4 Pro、ROG Fan Cooler、NVMe 2TB、ROG STRIX 850W，顶栏显示绿色“已放入 …”，左侧直接显示实物，背包对应物品减少，遥测变为 54W / 850W / NPU 3 TOPS / iGPU·LPDDR。按 Esc 关闭后空手再次右键可重开，4 个部件＋机箱仍然都在台面。全部组装成功后输出进入背包，台面清空。

## 3. 一并修复：3D 预览随机横向漂移

实机检查时发现原 `drawBuildPreview` 在 `scale(3.55)` 和 `rotationY(angle)` 之后调用 `context.drawItem(caseStack,-8,-8)`。vanilla `DrawContext.drawItem` 自己还会平移 `(x+8, y+8, 150)`；该 +150 Z 位移被外层 3.55 倍缩放放大，并被 Y 旋转转换成约 ±150 GUI 像素的横向摆动，导致机箱模型飞出右侧预览框、扫过面板。

**修复：** 在 drawItem 之前追加 `translate(0, 0, -150)` 抵消其内部固定 Z 位移（`AssemblyScreen.drawBuildPreview` 内有原因注释）。现在模型固定在 `(232,91)` 的预览框中心旋转，右侧部件详情不再被挡住。另修复了：安装/打开时聚焦已装部件；重新打开半成品会聚焦第一个非空槽位；通用 `pc_case` 物品缺失的 `item.neonchassis.pc_case` 翻译（“通用机箱 / Generic PC Case”）。

> 实测边界说明：漂移问题在修复前构建的实机截图中清楚可见；修复后的最终 JAR 重新编译并成功重启加载世界（Fabric 日志显示 `neonchassis 1.6.0-Ultra`、玩家加入），但检查时测试窗口被最小化，未再截取修复后的 GUI 画面。位移抵消的代码路径和编译结果已核对，静态校验 `verify_npu.py` 断言该变换存在。

## 4. 可选配件规则（iGPU / 板载 LPDDR / RAM2）

规则集中到 `AssemblyLogic.inspect(Inventory)`，客户端遥测和服务器最终校验使用同一方法，不再是两边各写一份计算。

| 情况 | 规则 |
| --- | --- |
| RAM1 已装、RAM2 空 | 合法（原有规则保留）；RAM2 有兼容 RAM 也合法。RAM1 空、RAM2 有模块的单内存情形也按“至少一条”接受 |
| 没有 LPDDR、两个 RAM 槽都空 | 拒绝，提示缺少内存 |
| 主板带 LPDDR | RAM1、RAM2 均可空；仍接受额外内存模块 |
| CPU 带 iGPU（`PartItem.hasIgpu`） | GPU 槽可为空；也允许另装独显 |
| 主板/集成 SoC 带 iGPU | 同样使 GPU 可选 |
| CPU 和主板都没有 iGPU、GPU 空 | 拒绝，提示缺少独立显卡或 iGPU |
| 机箱、主板（或单板机）、处理器（独立 CPU 平台）、散热、存储、电源 | 仍必需（不支持无散热/无存储/无电源装机） |
| 功耗 | 基数 40W + 所有已安装非 PSU 配件的 `watts`；PSU 取 `supply`；仍必须 `draw ≤ supply × 90%`。缺失的可选件不加瓦数 |

- 现有 **15 款 CPU 均按实际集成显卡规格标记为带 iGPU**，所以它们单独省掉 GPU 是合法的；普通桌面主板（非 Orange Pi）没有 LPDDR，也没有 iGPU。
- `PartItem.Features` 用显式布尔能力位 `hasIgpu / hasLpddr / hasIntegratedCpu`，而不是从显示名或字符串猜测。
- 没有修改任何已有 CPU/GPU 的 watts、socket、NPU 数值；NPU 求和现在同样包含带 NPU 的主板（Orange Pi 3 TOPS）。

## 5. 新增 Orange Pi 4 Pro

### 如何区分名称

- **产品/物品名：** `Orange Pi 4 Pro`（物品注册 ID：`neonchassis:orange_pi_4_pro`）。
- **SoC 型号：** `Allwinner A733`（A733 是 SoC 型号，不是产品名；也不是 CPU 核心名）。来源：[Orange Pi 4 Pro 官方产品页](http://www.orangepi.cn/html/hardWare/computerAndMicrocontrollers/parameter/Orange-Pi-4-Pro.html)。
- **CPU：** `2 × Cortex-A76 + 6 × Cortex-A55`——这是 A733 SoC 内部的 CPU 核心配置，是另一个字段，不作为独立 SKU/物品名。
- **iGPU：** `Imagination BXM-4-64`。
- **NPU：** `3 TOPS`。
- 因此工具提示分别显示 `SoC：Allwinner A733`、`CPU：2 × Cortex-A76 + 6 × Cortex-A55`、`iGPU：Imagination BXM-4-64`、`NPU：3 TOPS`、`板载内存：LPDDR5`；GUI 右栏聚焦 Orange Pi 时也会显示 SoC、核心、iGPU、NPU 及板载内存。A733 不会和“Cortex-A76/A55”混成同一个显示名。

### 游戏化接入方式

- 类型为 `PartType.BOARD`，占 **主板槽**；它是集成单板机：`hasIntegratedCpu=true`、`hasIgpu=true`、`hasLpddr=true`、`igpuName="Imagination BXM-4-64"`、`cpuDescription="2 × Cortex-A76 + 6 × Cortex-A55"`、`socName="Allwinner A733"`、`npu=3`。
- 因此插上它后 **CPU 槽必须为空**（再点独立 CPU 会被拒绝，提示“主板已集成 CPU，无需另装独立处理器”；已有独立 CPU 时也不能直接装 Orange Pi，需先点击 CPU 槽取回）。独立 CPU 平台的插座匹配规则不适用于集成平台。
- GPU 与两条系统 RAM 均可省（由它的 iGPU/LPDDR5 满足），当然仍可额外装独显/内存；散热器、存储、电源仍要安装，功率规则照常。
- 用户未提供该板功耗；为避免编造 TDP，Orange Pi 的 `watts=0`，不额外加瓦数，模组基础 40W 仍计入整机 `draw`。其 NPU 3 TOPS 计入整机 NPU。
- 实测最小 Orange Pi 配置（ROG Hyperion 机箱 + Orange Pi 4 Pro + ROG Fan Cooler + NVMe 2TB + ROG STRIX 850W，不装 CPU/GPU/RAM/RAM2）：`draw=54W`（40+8+6）、`supply=850W`、`npu=3 TOPS`。成品 `/data get` 的 NBT：`{npu:3, psu:"rog_strix850", watts:54, cooler:"rog_fans", storage:"nvme_2t", assembled:1b, case:"rog_hyperion", board:"orange_pi_4_pro"}`，无 `cpu/gpu/ram/ram2` 键。
- 成品 tooltip 的“已组装”判定同时支持旧版（有 `cpu` 键）与新版（`assembled:1b`），因此无独立 CPU 的 Orange Pi 成品能正常显示配置；放置后的 `PcCaseBlockEntity` 存取逻辑不变。

### 美术

新增原创（本项目 MIT）的 Orange Pi 4 Pro 美术：`textures/item/orange_pi_4_pro.png`（128×128 透明图标，橙色单板机、金属接口、SoC 散热盖、内存颗粒、GPIO 针脚）与 `models/item/orange_pi_4_pro.json` + `textures/item/orange_pi_4_pro_3d.png`（325 elements、325 faces、13 色，3D 手持模型）。生成脚本 `tools/generate_orange_pi_assets.py` 只依赖 Pillow/numpy/tools 自带体素建模器，可重复执行。没有使用厂商商标图案或第三方原厂 CAD。

## 6. 验证摘要

- `python tools/validate_assets.py`：exit 0，`VALIDATION_OK`；23 个方块模型/32,856 个元素不变，128×128 图标 **74**（+Orange Pi），3D vanilla 手持模型 **51**（+Orange Pi）。
- `python tools/verify_npu.py`：exit 0，`NEONCHASSIS_VERIFY_OK`；检查 43 个 `PartItem` 注册（+Orange Pi）、8 个命名机箱、15 CPU/11 GPU NPU 表、全部新规则代码、持久化/协议/坐标修正代码、27 个重映射 class、无 named MC 引用、新资源/翻译/版本嵌入。
- Fabric 运行时自检（Minecraft 1.20.1 + Fabric Loader 0.20.1 + Java 21；在工作区隔离目录用真实注册表和最终 JAR 运行；测试模组不随发布）：**54 项全部通过**。覆盖：空台错误；仅 iGPU 的桌面平台通过；缺 RAM 仍拒绝（加独显不能替代）；独显可选且 +320W；无 iGPU CPU 必须装 GPU；缺散热/存储/电源、插座错误拒绝；220W 对 244W 电源拒绝、245W 接受；RAM2 可选/单条 RAM；Orange Pi 极简、拒绝独立 CPU、可加独显/内存；输出 NBT 键与功耗/NPU；`AssemblyBenchBlockEntity.createNbtWithId` → `BlockEntity.createFromNbt` 重建并逐槽恢复物品/嵌套 NBT。原始输出：[selftest.txt](validation/1.6.0-Ultra/selftest.txt)。
- 实机：Windows Minecraft 1.20.1/Fabric 客户端启动成功并进入测试世界；实际放置 pc_case/assembly_bench/sofa 检查地面（截图见上）；通过界面真实点击安装 4 个部件、关闭重开保留、非法 CPU 被拒、完成 Orange Pi 极简组装并读取成品 NBT；再保存退出，用最终 1.6.0 JAR 重启并成功加入同一世界。
- 未实测/边界：最终修复后 GUI 预览画面未重新截图（窗口被最小化）；未实际用鼠标点 EJECT/CLEAR（逻辑和服务端处理已通过静态/自检，安装路径由实机验证）；未测试多个玩家同时打开同一组装台的并发场景；未在带光影或不兼容模组的正式整合包中运行。建议你在自己的测试存档里先备份再验证。

## 7. 文件变更概览

- 新增：`AssemblyBenchBlockEntity.java`、Orange Pi 模型/贴图/语言、`tools/build_mod.py`、`tools/generate_orange_pi_assets.py`、本 CHANGELOG 与验证证据。
- 修改：`PartItem`（能力位与工具提示）、`NeonRegistries`（Orange Pi、新 BE、CPU iGPU 标记）、`AssemblyLogic`（共享 inspect/新规则/容器操作/版本无关 NBT 输出）、`NeonBlocks`（nonOpaque、BE provider、开关/破坏行为）、`AssemblyOpener`、`AssemblyScreenHandler`、`NeonChassis`、`client/NeonClient`、`client/AssemblyScreen`、`PcCaseItem`、语言、`gradle.properties`、`tools/package_jar.py`、`tools/verify_npu.py`、`tools/validate_assets.py`、README/架构文档、`.gitignore`。
- 未修改：原有 23 个方块模型/贴图、已有 CPU/GPU 数值、许可证正文、`others/` 备份内容。
