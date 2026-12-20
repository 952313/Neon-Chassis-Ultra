# Neon Chassis Ultra 1.6.1

基于 `1.6.0-Ultra` 的小修复版本。按用户要求，**从这个版本起版本号不再带 `-Ultra` 后缀**：`mod_version=1.6.1`，成品文件内版本为 `1.6.1`。模组显示名仍为 Neon Chassis Ultra。

## 成品

- `dist/neonchassis-1.20.1-1.6.1.jar`：1,660,116 字节，364 个归档条目，31 个已重映射的运行时 class。
- SHA-256：`67d7b3d1e7a6e0f6ad3827b7c1e35fd80404f78c64e7b9782972b21f7a6e8330`。
- GitHub Release：[V1.6.1](https://github.com/952313/Neon-Chassis-Ultra/releases/tag/V1.6.1)（正式、latest；tag/构建提交 `7e987c31a168f4e276a7b40133c259947f91817d`）；已上传同名 JAR，GitHub 附件大小/digest 与本地一致。
- 上一版 `dist/neonchassis-1.20.1-1.6.0-Ultra.jar` 与 `1.5.0-Ultra` 原样保留；1.6.0-Ultra 已单独发布到 GitHub Release。
- 1.6.0 与 1.6.1 的客户端/服务端协议不兼容（槽位从 9 增至 10，新增拒绝规则），请同时升级两端。

## 1. 物品栏图标太小：统一缩放并居中硬件模型

**现象：** 物品栏/快捷栏里的 CPU、内存、NVMe、板卡等硬件模型只有几个像素，难以辨认。

**原因：** 3D 硬件物品继承原版 `block/block` 的 GUI 显示缩放（0.625），而多数模型的几何本身很小：CPU 仅约 `4.19×0.19×2.29`，NVMe 仅 `3.84×0.38×2.69`，单条内存最长也只有 `6.38` 个模型单位，且多数从 `y=0` 起没有居中。

**修复：** 新增 `tools/normalize_item_models.py`，对所有**非命名机箱**的硬件手持模型（共 52 个：5 主板、15 CPU、11 GPU、3 内存、3 散热、3 电源、2 NVMe、1 Orange Pi、9 TF 卡）做等比缩放并居中：最长轴统一为 **16 模型单位**，包围盒中心统一为 `(8,8,8)`，写回元素坐标；UV、面、贴图、模型父子关系不变，没有改变任何配方或物品 ID。

- 典型放大：CPU ×3.8172、NVMe ×4.1667、内存 ×2.5063、ROG Fan Cooler ×1.6197、PSU ×1.2071。
- 略缩小以统一大小：ROG RYUJIN/STRIX LC 280 水冷 ×0.9403；GPU ×1.0194、主板 ×1.0929 基本保持原视觉尺寸。
- 8 个命名机箱 `rog_hyperion` 等是原本就很大、辨识度足够的塔式造型，故意不归一化。
- `tools/validate_assets.py` 新增断言：每个非机箱硬件模型最长轴为 `16±0.02`、中心为 `8±0.02`、全部元素落在归一化立方体内；全部通过。
- **1.6.1 实机效果：** 同一批硬件在快捷栏里的图标明显变大，CPU 芯片、散热风扇、显卡、机箱/单板机等可以区分；见 [hardware-icons-in-hotbar.png](validation/1.6.1/hardware-icons-in-hotbar.png) 与 [ten-bays-preview-and-icons.png](validation/1.6.1/ten-bays-preview-and-icons.png)。

## 2. 新增九种 TF / microSD 卡与独立 TF 卡槽

- 新物品（`TfCardItem extends PartItem`，`PartType.TF`，`capacityGb` 容量字段，物品 `type=TF`）：

| 物品 ID | 中文名 | 英文名 | 标签色 |
| --- | --- | --- | --- |
| `tf_8g` | TF 卡 8GB | TF Card 8GB | 蓝 |
| `tf_16g` | TF 卡 16GB | TF Card 16GB | 青绿 |
| `tf_32g` | TF 卡 32GB | TF Card 32GB | 绿 |
| `tf_64g` | TF 卡 64GB | TF Card 64GB | 金 |
| `tf_128g` | TF 卡 128GB | TF Card 128GB | 橙 |
| `tf_256g` | TF 卡 256GB | TF Card 256GB | 红 |
| `tf_512g` | TF 卡 512GB | TF Card 512GB | 品红 |
| `tf_1024g` | TF 卡 1024GB | TF Card 1024GB | 紫 |
| `tf_2048g` | TF 卡 2048GB | TF Card 2048GB | 深石墨/青 |

- 每个容量都有独立的 128×128 透明图标（可读的容量字样、不同标签色）、独立的 256×256 调色板贴图与 3D 手持微卡模型（60 elements / 60 faces，已归一化到 16 单位）；tooltip 显示 `容量：N GB`，GUI 聚焦时右栏也显示容量。原创美术生成脚本：[tools/generate_tf_assets.py](../tools/generate_tf_assets.py)，九种图标总览见 [tf-card-icons.png](validation/1.6.1/tf-card-icons.png)。
- **独立 `PartType.TF` 舱位**：加在枚举最末尾（ordinal 9），原有 CASE…PSU 的 0..8 顺序完全不变，所以旧的 9 槽组装台存档仍按原槽位读取，新 TF 槽为空。`AssemblyBenchBlockEntity.SIZE` 自动变为 10，`Items` NBT 原样扩展；测试过把 `tf_2048g` 存在 slot 9 并 `createNbtWithId → createFromNbt` 还原。
- TF 卡只能进 TF 舱，不能进 `STORAGE`（NVMe）舱；NVMe 也不能进 TF 舱。新增 NBT/配置键 `tf`，成品 tooltip 列出 `TF Card: TF Card 128GB` 等；同时装 NVMe 与 TF 时分别写 `storage` 与 `tf` 并各自计功耗。
- **存储规则：** `STORAGE（NVMe）` 或 `TF` 任意一个有内容即满足存储需求。Orange Pi 可仅用一张 TF 卡完成存储（例如机箱+Orange Pi+ROG Fan Cooler+TF 128GB+ROG STRIX 850W：40+8+1=49W，NPU 3，`assembled:1b`，无 `storage/cpu/gpu/ram/ram2` 键，只有 `tf:"tf_128g"`）；也可同时装 NVMe+TF（该例额外 +6W=55W）。桌面主板没有 TF 槽，所以仍必须有 NVMe。
- 每张 TF 卡统一 `watts=1` 是存储附件的游戏化估值（各容量相同，不是实测功耗）；`npu=0`、`supply=0`，不供电。
- **容量边界说明：** Orange Pi 官方参数页标称 TF 卡扩展最高 128GB；本模组按用户明确列出的 8G/16G/32G/64G/128G/256G/512G/1024G/2048G 九档，全部允许插入存在 TF 槽的主板（当前只有 Orange Pi），不按容量额外拒绝。官方 128GB 是标称上限而非本模组编造的规格；如以后想严格限制容量，只需在 `BoardSlots`/`install` 加一条容量上限，无需改物品。

## 3. 每款主板独立的插槽能力配置（联网核对）

新增 `BoardSlots` 记录，作为唯一配置源，并绑定到每个 `PartItem.boardSlots`；详细型号依据、官方链接与逐项资料见 [BOARD_SLOTS.md](BOARD_SLOTS.md)。由于模组物品名省略了零售版后缀，选用系列中代表型号核对：

| 模组 ID | 核对型号 | CPU | RAM1/RAM2 | GPU | NVMe `STORAGE` | TF | 其它允许 |
| --- | --- | :---: | :---: | :---: | :---: | :---: | --- |
| `rog_z890` | ASUS ROG MAXIMUS Z890 HERO | ✅ LGA1851 | ✅ | ✅ | ✅ | ❌ | 散热、电源 |
| `rog_x870e` | ASUS ROG CROSSHAIR X870E HERO | ✅ AM5 | ✅ | ✅ | ✅ | ❌ | 散热、电源 |
| `msi_z890` | MSI MEG Z890 ACE | ✅ LGA1851 | ✅ | ✅ | ✅ | ❌ | 散热、电源 |
| `msi_b650` | MSI MAG B650 TOMAHAWK WIFI | ✅ AM5 | ✅ | ✅ | ✅ | ❌ | 散热、电源 |
| `msi_z790` | MSI MPG Z790 CARBON WIFI | ✅ LGA1700 | ✅ | ✅ | ✅ | ❌ | 散热、电源 |
| `orange_pi_4_pro` | Orange Pi 4 Pro | ❌ 已集成 | ❌ 仅板载 LPDDR5，无 DIMM 槽 | ❌ 无独显槽 | ✅ M.2 NVMe | ✅ | 散热、电源 |

- 五款桌面主板官方规格都有 CPU 插座、DDR5 DIMM、PCIe x16 显卡槽与 M.2（模组只建模 2 条内存、1 个 GPU、1 个 NVMe 舱）；**五款都没有内置 microSD/TF 卡槽**，因此任何 TF 卡插入桌面主板都会被拒绝。散热和电源是整机通用舱位，所有主板允许。
- **Orange Pi 4 Pro：** 官方规格为板载 LPDDR5（无 DIMM 槽）、SoC 集成 CPU、集成 iGPU、无 PCIe x16 独显槽；有 M.2 M-Key（PCIe，可接 NVMe SSD）与 TF/microSD 槽。因此它只开放 `COOLER / STORAGE / PSU / TF`。1.6.0 曾允许给 Orange Pi 加装额外内存或独显，1.6.1 按真实插槽限制**禁止装入**：内存、RAM2、独显、独立 CPU 均被拒绝；需要说明的是“可省 GPU/RAM”的规则仍成立，因为它的 iGPU/LPDDR5 已满足需求，而不是因为还能插这些卡。
- 配置不仅影响最终校验：`AssemblyLogic.install` 在放入时检查：
  - 主板已在位、目标舱位不在 `BoardSlots.supportedBays` → 拒绝且不从背包扣物品；GUI 顶部红字提示。Orange Pi 的内存提示 `该主板没有内存插槽，仅有板载 LPDDR5`；CPU 提示已集成；GPU 提示没有独立显卡插槽；桌面主板插 TF 提示没有 TF 卡插槽。
  - 允许先放配件后放主板，但若已暂存的配件（如 TF、独显、DDR）不被新插的主板支持，装主板时被拒并提示先取回不兼容配件。
  - `AssemblyLogic.inspect` 再做一次全舱校验（旧/改过的 NBT 即使绕过 `install` 也无法组装出成品）。主板的 tooltip 新增“可用插槽：…”列表，方便辨认。
- `AssemblyScreen` 的左侧列表扩为 10 行（`ROW_Y=29`、`ROW_STEP=11`），标题版本 `BUILD CONSOLE 1.6.1`，已装计数自动变为 `/9`。GUI 背景图仍是原 420×240 资源，没有改动贴图。

## 4. 验证

- `python tools/validate_assets.py`：exit 0，`VALIDATION_OK`；23 个放置方块模型/32,856 元素不变；128×128 图标 **83**（原74 + 9 TF）；3D 手持模型 **60**（原51 + 9 TF，包含8命名机箱）；全部 52 个非机箱硬件模型归一化断言通过。
- `python tools/verify_npu.py`：exit 0，`NEONCHASSIS_VERIFY_OK`；52 个 PartItem（43普通+9 TF）、8 命名机箱、15 CPU/11 GPU 数值表保持；逐项断言六款主板的 `BoardSlots` 绑定与允许舱位、TF 九容量、`PartType` 顺序/旧槽位兼容、安装与 inspect 的双重拒绝、`tf` NBT key、模型归一化脚本和 31 个重映射 class/新资源嵌入 JAR。产物 `fabric.mod.json.version == "1.6.1"`。
- **Fabric 真实运行时自检（MC 1.20.1 + Fabric Loader 0.20.1 + Java 21，最终 JAR）：88/88 通过**。包括：五款桌面配置与 TF 拒绝；Orange Pi 仅四舱；九种 TF 容量 item 元数据/只能进 TF 舱；桌面 iGPU 基本构建、独显/RAM2 可加；桌面插 TF 被 inspect 拒；Orange Pi 仅 TF（每种容量）即可组装、输出 NBT `tf` 正确且无其他可选键；NVMe+TF 同时可用并都计功耗；Orange Pi 拒绝 RAM1/RAM2/GPU/独立CPU；清空后恢复合法；10 槽 NBT 往返（含 TF 卡和嵌套成品 NBT）。原始输出：[selftest.txt](validation/1.6.1/selftest.txt)。
- **1.6.1 实机客户端（Windows，1.20.1/Fabric）：** 新建超平坦创造世界并启动；快速栏图标明显变大可辨（[hotbar 截图](validation/1.6.1/hardware-icons-in-hotbar.png)）；右键打开组装台可见 CASE/BOARD/CPU/COOLER/RAM/RAM2/GPU/STORAGE/PSU/TF CARD 共 10 行且 3D 机箱预览稳定留在右侧预览框内（[10 舱位界面](validation/1.6.1/ten-bays-preview-and-icons.png)，同时复核了上一轮预览漂移修复）。真实点击：
  - Orange Pi 放入 BOARD 后，点击内存 → 红字拒绝且 RAM 仍在背包；点击 RTX 4080S → 红字拒绝且 GPU 仍在背包。
  - 点击 TF 128GB → 成功进入 TF CARD 舱，右侧显示 `TF Card 128GB / Capacity: 128 GB / 功耗 1 W / NPU 0 TOPS`，遥测功耗由 40W 变 41W（当时还未装散热/电源）；[截图](validation/1.6.1/orange-pi-tf128-installed.png)。
  - 点击 CLEAR → Orange Pi 与 TF 卡返回背包、所有舱位空；接着装入 ROG CROSSHAIR X870E 主板后点击 TF 卡 → 红字 `该主板没有 TF 卡插槽`，TF 仍在背包。
- 本轮实机**没有**重新完成一次整机成功组装/退出重开/破坏台面的完整操作链；这些链路由 88 项 Fabric 运行时自检（NBT 往返、规则、输出）及 1.6.0 实机流程覆盖。`EJECT` 鼠标路径仍未逐项实机点击。未测试其他零售子型号、多人同台并发、光影/大型整合包。

## 5. 变更文件概览

- 新增：`src/main/java/dev/neonchassis/BoardSlots.java`、`TfCardItem.java`；`src/main/resources/assets/neonchassis/models/item/tf_*g.json`（9）；`textures/item/tf_*g.png` 与 `tf_*g_3d.png`（18）；`tools/generate_tf_assets.py`、`tools/normalize_item_models.py`；`docs/BOARD_SLOTS.md`、本 CHANGELOG、`docs/validation/1.6.1/`。
- 修改：`PartType`（末尾追加 TF）、`PartItem`（boardSlots 与可用插槽 tooltip）、`NeonRegistries`（五主板绑定、TF 九容量注册）、`AssemblyLogic`（按主板拒绝/存储 TF 规则/槽位标签）、`PcCaseItem`（`tf` 配置 key/标签）、`client/AssemblyScreen`（10 行布局、/9 计数、TF 容量详情、1.6.1 标题）、`gradle.properties`（`1.6.1`）、语言 JSON、`tools/validate_assets.py`、`tools/verify_npu.py`、README/ARCHITECTURE/ASSET_SOURCES、验证脚本/证据。
- 52 个非机箱硬件 `models/item/*.json` 的 `elements[].from/to` 被等比缩放/居中（仅坐标数值变化，UV/贴图/面不变）；命名机箱模型、23 个方块模型/贴图、既有 CPU/GPU/NPU 数值与 `others/` 备份未改。
