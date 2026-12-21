# Neon Chassis Ultra 1.6.2

对 `1.6.1` 装机台界面的后续修正；版本号保持无 `-Ultra` 后缀。`V1.6.1` 是已发布的不可变版本，本次重新构建为 `1.6.2`，保留 `1.6.1` 成品不动。

## 成品

- `dist/neonchassis-1.20.1-1.6.2.jar`：1,661,571 字节，364 个归档条目，31 个已重映射运行时 class。
- SHA-256：`c22f42651e0c4ca27013ecff1c04974f706663959e97888ea460e74259cb7879`。
- `gradle.properties` / 嵌入元数据 / GUI 标题均为 `1.6.2`。
- GitHub Release：[V1.6.2](https://github.com/952313/Neon-Chassis-Ultra/releases/tag/V1.6.2)（正式、latest；tag/构建提交 `94ff03b6335be1b7d0feecbe311288ff46e9ca5b`）；已上传同名 JAR，GitHub 附件大小/digest 与本地一致。

## 界面行为：没有的舱位保留，但标红且只读

用户修正了上一版方案：“不是不要显示，是变红无法点击”。因此左侧仍是固定的 10 行，不删除/隐藏任何行；可用性由当前 `BOARD` 舱中的 `PartItem.boardSlots` 决定，与 `AssemblyLogic.install/inspect` 共用同一份主板配置。

| 当前状态 | 正常/可交互的行（标题栏青色选中、可点空行聚焦、可点已装行取回） | 红色只读行（不能聚焦/点击/取回） |
| --- | --- | --- |
| **BOARD 为空** | `CASE`、`BOARD` | 其余 8 行：显示红字 `请先装主板`。必须先装主板，UI 才按它的插槽开放后续舱位 |
| **五款桌面主板**（Z890 / X870E / MEG Z890 / B650 / MPG Z790） | `CASE`、`BOARD`、`CPU`、`COOLER`、`RAM`、`RAM2`、`GPU`、`NVMe`、`PSU` | `TF 卡`：红字 `不可用`（五款官方规格均无 TF/microSD 槽） |
| **Orange Pi 4 Pro** | `CASE`、`BOARD`、`COOLER`、`NVMe`、`PSU`、`TF 卡` | `CPU` → 红字 **`Allwinner A733`**；`RAM` → 红字 **`LPDDR5 12GB`**；`RAM2` → 红字 `不可用`；`GPU` → 红字 **`Imagination BXM-4-64`** |

要点：

- 红色行使用深红底、红色标签/内容，不参与焦点高亮。`mouseClicked` 命中红行直接吞掉点击，不再设置 `focus`、不再发 `ACTION_EJECT`；`usableFocus` 会把任何落在红行上的焦点回退到 BOARD。
- 红行若为空但主板有板载硬件，不再显示灰色 `EMPTY`：CPU/GPU/RAM 直接显示对应默认名称（`socName`、`igpuName`、新增的 `memoryName`）。显卡红行长名称使用更靠左的独立值区域（x=54、宽124），完整显示 `Imagination BXM-4-64` 而不被普通列宽截断。
- 对 Orange Pi ，“能看到板载 GPU/内存名称”不等于“能插东西”：这些行仍是红色只读，不能聚焦取回，也不能把独立 CPU/DDR/GPU 装入。它仍是 iGPU + 板载 LPDDR5，不需要用户另插 GPU/内存。`RAM2` 不重复显示同一块 12GB 内存，而是红色 `不可用`。
- 点击背包里的不受支持配件（例如 Orange Pi 画面下的内存/独显/CPU、桌面主板下的 TF）时，客户端在发安装包前拦截，显示与服务端相同的红色原因，例如 `该主板没有内存插槽，仅有板载 LPDDR5`、`该主板没有独立显卡插槽`、`该主板 CPU 已集成，无需另装独立处理器`、`该主板没有 TF 卡插槽`；物品留在背包。
- **先装主板再装件：** `AssemblyLogic.install` 对非 CASE/BOARD 舱位要求 BOARD 已存在，否则返回 `请先安装主板，再安装其他配件`。这保证红色只读行与服务器真实规则一致，不再允许 UI 不可点的“预装”。已有旧 NBT 暂存不兼容件仍由 `inspect` 拒绝；红行若实际有旧件会显示该物品名字但不能单独点取，应使用 CLEAR（仍始终可用）或换入兼容主板。
- 顶部 `已装 n/总` 分母改为**当前主板实际可用且非 CASE 的舱位数**：无主板时 `1`（仅 BOARD），五款桌面均为 `8`，Orange Pi 为 `5`（BOARD、COOLER、NVMe、PSU、TF），不再固定 `/9`。
- `BOARD` 始终可取出；若取出主板但留下其他配件，它们会成为红色只读，可用 CLEAR 取回；重新装入支持这些舱位的主板后恢复可点。

## “存储”正式显示为 NVMe；Orange Pi 板载内存默认 12GB

- `gui.neonchassis.type.storage` 中英文均改为 **`NVMe`**（原中文“存储”/英文“STORAGE”）。主板 tooltip 的“可用插槽/ Available bays”也使用该类型名，所以会显示 NVMe。内部枚举仍叫 `PartType.STORAGE`、NBT/成品键仍是 `storage`，避免破坏既有存档/成品；它代表 M.2 NVMe 舱位，不包含 TF 卡。
- `PartItem.Features` / `PartItem` 新增 `memoryName` 字段；Orange Pi 4 Pro 的注册数据新增默认板载内存标签 **`LPDDR5 12GB`**（`memoryName`），与官方“板载 LPDDR5、最高可选16GB”的硬件事实区分：这是本模组 Orange Pi 物品的固定默认配置标签，不是可拆换内存容量，也不按容量计算功耗/性能。
- Orange Pi tooltip 由 `板载内存：LPDDR5` 改为 `板载内存：LPDDR5 12GB`（格式串 `%s`，使用该字段）；GUI 选中主板时右栏也显示 `板载内存：LPDDR5 12GB`。GPU 默认名称仍为 `Imagination BXM-4-64`，CPU/SoC 默认名称仍为 `Allwinner A733`。
- 既有 1.6.1 的图标尺寸、TF 九容量、独立 TF 舱、主板插槽限制、成品 NBT 键和功率规则全部保留；`STORAGE`/`TF` 的枚举 ordinal 顺序未变。

## 验证与边界

- `python tools/validate_assets.py`：exit 0，`VALIDATION_OK`；资源无变动（23 方块模型/32,856 元素、83 图标、60 个 3D 手持模型）。
- `python tools/verify_npu.py`：exit 0，`NEONCHASSIS_VERIFY_OK`；断言版本 `1.6.2`、31 个重映射 class、`gui...storage == "NVMe"`、`memoryName`/`LPDDR5 12GB`、红色状态分支、`rowAvailable`/`usableFocus`/`onboardValue`、无主板先装限制、完整 GPU 名称显示宽度，以及所有 1.6.1 资源/主板/TF 规则。
- **最终 1.6.2 JAR 的 Fabric 1.20.1 运行时自检：19/19 通过**。检查 Orange Pi 的 `socName=Allwinner A733`、`igpuName=Imagination BXM-4-64`、`memoryName=LPDDR5 12GB`、可用舱位、拒绝消息；五款桌面仍可扩 DDR/GPU 且无 TF；Orange Pi + TF128 仍为 49W/3 TOPS，输出 NBT 仍只有 `tf` 存储键且无 CPU/GPU/RAM 键；拒绝 DDR/GPU/桌面 TF 的最终校验回归。原始输出：[selftest.txt](validation/1.6.2/selftest.txt)。
- 曾用隔离客户端加载 1.6.2、新建世界并进入游戏；但在继续发放测试物品时本人窗口被外部操作最小化。按桌面交互规则没有恢复/继续操作该窗口，因此 **1.6.2 新红色只读界面没有完成打开组装台后的实机截图核对**（没有虚构 1.6.2 实机截图；上面的视觉说明依据代码、编译、静态断言和运行时元数据测试）。若恢复窗口，应重点实拍确认：无主板红行/先装主板、Orange Pi 的 4 行红色板载信息、桌面仅 TF 红、红行点击不变更焦点、NVMe 标签及已装计数分母。
- 未新增或修改任何资源文件、配方或数值平衡；本次是客户端显示/交互与一项服务器顺序约束（必须先装 BOARD）以及 Orange Pi 默认板载内存展示字段。

## 主要修改文件

- `src/main/java/dev/neonchassis/client/AssemblyScreen.java`：动态可用性、红行只读/不可点击、板载硬件占位文字、NVMe 标题、GPU 长名称区域、动态已装分母、客户端安装拦截。
- `src/main/java/dev/neonchassis/AssemblyLogic.java`：先装主板的安装顺序校验，`denialMessage` 供客户端共用。
- `src/main/java/dev/neonchassis/PartItem.java`、`NeonRegistries.java`：`memoryName` + Orange Pi `LPDDR5 12GB`、tooltip 占位。
- `zh_cn.json` / `en_us.json`：NVMe、不可用、请先装主板等文案；`gradle.properties`：`1.6.2`。
- `tools/verify_npu.py`、`docs/validation/1.6.2/selftest.txt`、README/ARCHITECTURE/本 Changelog。

## 后续实机补记（1.6.3 开发期间）

1.6.3隔离客户端打开了调整后的两格组装台，界面在1.6.3中仍为相同的红色只读逻辑，已实拍到无主板时仅CASE/BOARD正常、其他行红字`INSTALL BOARD`且`已装0/1`：[补拍截图](validation/1.6.2/red-ui-confirmed-1.6.3-runtime.png)。因此上文“本版发布时未完成实拍”的历史验证边界已由后续实机补证；1.6.2原始JAR未重打包。
