# 主板插槽能力配置（1.6.1）

`BoardSlots.java` 是唯一的插槽能力数据源，`NeonRegistries` 把每个配置绑定到对应主板物品，`AssemblyLogic.install` 在放入时拒绝主板没有的槽位，`AssemblyLogic.inspect` 在最终组装时再次校验（防止旧/改过的 NBT 绕过）。桌面主板与 Orange Pi 的配置都是显式的，不由显示名或芯片组字符串猜测。

1.6.2 界面说明：GUI 中原来的“存储/STORAGE”显示名现为 **NVMe**；内部枚举 `PartType.STORAGE`、NBT/成品键 `storage` 为存档兼容保留。所有左侧行始终显示，主板没有的舱位是红色只读行（不可点击/聚焦/取回），不再隐藏；无主板时只有 CASE/BOARD 正常，服务器也要求先装 BOARD 再装其他配件。Orange Pi 缺少的 CPU/RAM/RAM2/GPU 行以红色显示板载默认值（`Allwinner A733`、`LPDDR5 12GB`、`Imagination BXM-4-64` 等），仍不能装独立配件。

资料查阅日期：2026-12-20。以下为**模组中实际可用的舱位**；“有”表示官方规格存在该物理接口，不表示模组实现了全部通道/全部卡型。

| 模组物品 ID | 资料核对的具体型号 | CPU 插槽 | DDR5 DIMM（模组 RAM1 / RAM2） | 独立显卡插槽 | M.2 NVMe（STORAGE） | TF / microSD 卡槽 | 配置常量 |
| --- | --- | :---: | :---: | :---: | :---: | :---: | --- |
| `rog_z890` | ASUS ROG MAXIMUS Z890 HERO | ✅ LGA1851 | ✅ 官方 4 槽，模组开放 2 槽 | ✅ PCIe x16 | ✅ 官方 6×M.2 | ❌ 规格无 microSD/TF | `BoardSlots.ROG_MAXIMUS_Z890_HERO` |
| `rog_x870e` | ASUS ROG CROSSHAIR X870E HERO | ✅ AM5 | ✅ 官方 4 槽，模组开放 2 槽 | ✅ 2×PCIe 5.0 x16 | ✅ 官方 5×M.2 | ❌ 规格无 microSD/TF | `BoardSlots.ROG_CROSSHAIR_X870E_HERO` |
| `msi_z890` | MSI MEG Z890 ACE | ✅ LGA1851 | ✅ 官方 4 槽，模组开放 2 槽 | ✅ 3×PCIe x16 | ✅ 官方 5×M.2 | ❌ 规格无 microSD/TF | `BoardSlots.MSI_MEG_Z890_ACE` |
| `msi_b650` | MSI MAG B650 TOMAHAWK WIFI | ✅ AM5 | ✅ 官方 4 槽，模组开放 2 槽 | ✅ 2×PCIe 4.0 x16 | ✅ 官方 3×M.2 | ❌ 规格无 microSD/TF | `BoardSlots.MSI_MAG_B650_TOMAHAWK_WIFI` |
| `msi_z790` | MSI MPG Z790 CARBON WIFI | ✅ LGA1700 | ✅ 官方 4 槽，模组开放 2 槽 | ✅ 2×PCIe x16 | ✅ 官方 5×M.2 | ❌ 规格无 microSD/TF | `BoardSlots.MSI_MPG_Z790_CARBON_WIFI` |
| `orange_pi_4_pro` | Orange Pi 4 Pro（Allwinner A733 单板机） | ❌ 焊接集成，无 CPU 插座 | ❌ 板载 LPDDR5，无 DIMM 槽 | ❌ 无 PCIe x16 独显槽 | ✅ M.2 M-Key（PCIe，支持 NVMe SSD） | ✅ microSD/TF 卡槽 | `BoardSlots.ORANGE_PI_4_PRO` |

所有配置还允许 `COOLER`（散热）和 `PSU`（电源）这两个通用整机舱位；`CASE` 是外部机箱，不归主板配置管。`BOARD` 自身占一个槽，不允许装第二块板。

## 型号对应说明

模组沿用朋友的简称，没有写零售版后缀。上表第一列是模组 ID，第二列是本次查资料采用的该系列代表型号（也是 `BoardSlots.referenceModel` 的值）：

- `rog_z890` → **ASUS ROG MAXIMUS Z890 HERO**；
- `rog_x870e` → **ASUS ROG CROSSHAIR X870E HERO**；
- `msi_z890` → **MSI MEG Z890 ACE**；
- `msi_b650` → **MSI MAG B650 TOMAHAWK WIFI**；
- `msi_z790` → **MSI MPG Z790 CARBON WIFI**。

如果实际想对应同系列其他子型号，只需核对它的规格后改对应 `BoardSlots` 常量的 `supportedBays`；当前五款的 CPU/DDR/GPU/M.2 均存在，差异主要在扩展数量/速度，而本模组只建模一个 CPU、两个内存、一个 GPU、一个 NVMe、一个 TF 舱位。五款官方规格均未列出内置 microSD/TF 卡槽。

## 官方资料

- ASUS ROG MAXIMUS Z890 HERO：<https://rog.asus.com/uk/motherboards/rog-maximus/rog-maximus-z890-hero/spec/>（CPU LGA1851；4×DIMM DDR5；PCIe x16；最多 6×M.2；I/O/规格无 microSD）
- ASUS ROG CROSSHAIR X870E HERO：<https://rog.asus.com/us/motherboards/rog-crosshair/rog-crosshair-x870e-hero/spec/>（AM5；4×DIMM DDR5；2×PCIe 5.0 x16；5×M.2；规格无 microSD）
- MSI MEG Z890 ACE 官方规格表 PDF：<https://storage-asset.msi.com/specSheet/de/mb/MEG%20Z890%20ACE.pdf>（LGA1851；4 DIMM DDR5；PCI-E x16 3 个；M.2 5 个；无 microSD/TF）
- MSI MAG B650 TOMAHAWK WIFI 官方规格表 PDF：<https://storage-asset.msi.com/datasheet/mb/pl/MAG-B650-TOMAHAWK-WIFI.pdf>（Socket AM5；4 DIMM DDR5；2×PCIe 4.0 x16；3×M.2 Gen4 x4；无 microSD/TF）
- MSI MPG Z790 CARBON WIFI 官方规格表 PDF：<https://storage-asset.msi.com/specSheet/es/mb/MPG%20Z790%20CARBON%20WIFI.pdf>（LGA1700；4 DIMM DDR5；PCI-E x16 2 个；M.2 5 个；无 microSD/TF）
- Orange Pi 4 Pro 官方参数页：<http://www.orangepi.cn/html/hardWare/computerAndMicrocontrollers/parameter/Orange-Pi-4-Pro.html>（A733，板载最高 16GB LPDDR5，无 DIMM；M.2 M-KEY 支持 NVMe；支持 TF 卡扩展，官方标注最高 128GB；GPU 为集成 Imagination BXM-4-64，无独显槽）。

## TF 卡与容量

- 新增独立舱位 `PartType.TF`，加在枚举末尾（ordinal 9），因此旧 9 槽存档的 CASE…PSU 索引不变；方块实体的 `SIZE` 自动变为 10。
- 新增九个 `TfCardItem`（继承 `PartItem`，`type=TF`）：`tf_8g`、`tf_16g`、`tf_32g`、`tf_64g`、`tf_128g`、`tf_256g`、`tf_512g`、`tf_1024g`、`tf_2048g`。显示名分别为 `TF 卡 8GB`…`TF 卡 2048GB` / `TF Card …`。每个都有独立 128×128 原创新图标、3D 手持模型、颜色标签和容量 tooltip；物品字段 `capacityGb` 保存容量。
- TF 卡只能进 TF 舱，不能塞进 NVMe 的 `STORAGE` 舱；NVMe 也不能塞进 TF 舱。目前只有 **Orange Pi 4 Pro** 的配置启用 TF 舱，所以五款桌面主板都会拒绝任何 TF 卡。反过来 Orange Pi 也不接受 RAM、RAM2、GPU、独立 CPU 的放入。
- 对 Orange Pi，**仅 TF 卡即可满足存储需求**（可以不用 NVMe）；也可同时安装 NVMe 与 TF，两者分别计入 NBT 的 `storage` 与 `tf` 键和各自功耗。桌面主板没有 TF 槽，仍必须有 NVMe。
- 每张 TF 卡的模组功耗统一为 **1W**（存储附件的游戏化估值，不是实测；各容量相同），NPU=0，供电=0。
- **容量说明**：Orange Pi 官方参数页标称 TF 最高扩展 128GB；按本次需求明确列出的 8G…2048G 九档，模组把这九档都做成可放入 TF 舱的物品（不按容量额外拒绝）。如果你希望严格按官方标称把 Orange Pi 限制在 ≤128GB，只需在 `BoardSlots` / `install` 增加容量上限规则；当前配置没有编造超过官方的硬件支持声明。

## 放入/最终校验的行为

1. 主板已在位时，点击背包里目标舱位不存在的配件（Orange Pi 的 RAM/RAM2/GPU/CPU，或桌面主板的 TF）→ 服务端 `install` 拒绝，物品不离开背包，GUI 状态栏红字说明，例如：
   - Orange Pi + 内存：`该主板没有内存插槽，仅有板载 LPDDR5`
   - Orange Pi + 独立 CPU：`该主板 CPU 已集成，无需另装独立处理器`
   - Orange Pi + GPU：`该主板没有独立显卡插槽`
   - 桌面主板 + TF：`该主板没有 TF 卡插槽`
2. 可先放配件后放主板：若槽位为空时允许暂存，但安装一块不支持已占舱位的新主板会被拒绝并提示先取回不兼容配件；例如先放了 TF 卡再装桌面主板、先放了独立 CPU/GPU/RAM 再装 Orange Pi 都会被拒绝。
3. 即使通过命令/NBT 修改绕过 `install`，`AssemblyLogic.inspect` 仍会检测已装件与主板配置不符并返回失败，不会产出成品。
4. 主板的 tooltip 会列出 `可用插槽：…`，方便游戏内辨认（例如 Orange Pi 只列散热/存储/电源/TF 卡）。
