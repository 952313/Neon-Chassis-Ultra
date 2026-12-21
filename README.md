# Neon Chassis Ultra · 工作区指南

Minecraft **1.20.1 / Fabric** 的装机与家具模组 **Neon Chassis Ultra（霓虹机箱）** 活动项目根目录。2026-12-20 至 12-21 依次完成：工作区整理归档 → [1.6.0-Ultra](docs/CHANGELOG_1.6.0-Ultra.md) 渲染/持久化/可选硬件 → [1.6.1](docs/CHANGELOG_1.6.1.md) 图标/九档TF/逐主板插槽 → [1.6.2](docs/CHANGELOG_1.6.2.md) 红行只读/板载硬件/NVMe → [1.6.3](docs/CHANGELOG_1.6.3.md) **全部放置家具模型放大 + 四款宽家具两格自动拓宽**。**版本号自1.6.1起不带 `-Ultra` 后缀**；当前成品 `1.6.3`，旧 JAR/标签保留。

## 项目速览

| 项目 | 值 |
| --- | --- |
| 模组 | Neon Chassis Ultra，当前版本 `1.6.3`（无后缀），mod id `neonchassis` |
| 平台 | Minecraft 1.20.1、Fabric、Java 17+（JDK 21 编译到 `--release 17`） |
| 入口 | 主端 `dev.neonchassis.NeonChassis`；客户端 `dev.neonchassis.client.NeonClient` |
| 当前成品 | [neonchassis-1.20.1-1.6.3.jar](dist/neonchassis-1.20.1-1.6.3.jar)（1,723,978 字节） |
| 当前成品 SHA-256 | `cd4e276317dfeb4172985c394812fab811a1ebe94fbc98d1955a66ab046274ec` |
| 保留旧发行 | [1.6.2](dist/neonchassis-1.20.1-1.6.2.jar)（`V1.6.2`）；[1.6.1](dist/neonchassis-1.20.1-1.6.1.jar)（`V1.6.1`）；[1.6.0-Ultra](dist/neonchassis-1.20.1-1.6.0-Ultra.jar)（`V1.6.0-Ultra`）；[1.5.0-Ultra](dist/neonchassis-1.20.1-1.5.0-Ultra.jar) |
| 许可证 | 原创代码/美术为 MIT；第三方素材见 [THIRD_PARTY_LICENSES](THIRD_PARTY_LICENSES/) 与 [docs/ASSET_SOURCES.md](docs/ASSET_SOURCES.md) |

当前版本改动、尺寸表和实机证据见 [CHANGELOG_1.6.3](docs/CHANGELOG_1.6.3.md)；历史见1.6.2/1.6.1 changelog。架构/工具/修 Bug 入口见 [ARCHITECTURE](docs/ARCHITECTURE.md)，主板资料见 [BOARD_SLOTS](docs/BOARD_SLOTS.md)。

## 1.6.3 要点（当前版本）

用户截图指出放置后的组装台、沙发、冰箱等仍太小（之前只修了物品栏手持图标）。本轮审计全部 **23 个放置方块模型**：

- **四个宽家具改为原版床式自动两格宽**，新放置时点击位置为左半、玩家右侧自动生成配对右半；`PART=foot/head`、`FACING`、`WIDE=true` 共16状态。两格宽整体尺寸（模型像素，16=一格）：
  - 组装台 `assembly_bench`：10.8×6.48×5.4 → **25.3×15.2×12.7**（两格宽）。
  - 电竞桌 `gaming_desk`：11.52×5.4×5.76 → **31.5×14.8×15.8**（两格几乎铺满）。
  - 沙发 `sofa`：15.12×5.4×6.48 → **31.0×11.2×13.3**。
  - 餐桌 `dining_table`：11.59×5.41×6.57 → **28.2×13.2×15.9**。
  - 新增 `WideFurnitureBlock`：相邻格被占则取消放置、不扣物品；`onBreak` 配对半块 SKIP_DROPS 清除，掉一次；左右半模型 `_left/_right.json` 从原模型中线切分，裁切UV、删除内部切面，调色板贴图/物品图标未改。
  - **旧存档兼容**：1.6.2及更早状态没有 `wide` 属性→默认 false→使用也做了放大的单格兼容模型（不显示半截/不损坏）；但**旧存档里已经放下的家具不会自动变两格，挖掉重新放即可**。新放置总为 wide=true 两格。
- **其余19个单格家具/家电全部放大**。重点：冰箱4.32×10.8×5.04→**11.5×15.5×12**；咖啡机1.76×2.48×2.90→**9.4×13.3×15.5**；洗衣机→10.5×15×11.5；微波炉→15.5×8.9×13.1；空调→15.5×15.5×7；书架→12.8×15.3×4.3；衣柜→12.8×15.3×8.8；椅子→8×15.2×8.3；落地灯→4.6×15.5×5.6；挂钟→12.5×12.5×1.8；床→15.2×9.5×15.5；电视→15.5×13.1×4.4；显示器→14×11.2×4.2；功能PC机箱→7.75×15.5×14.8；键盘→15.5×1.9×9.2；鼠标→6×3×10.5；耳机→10.5×11.8×5.5；地毯→15.5×1.1×14；盆栽→15.4×14.8×14.8。完整旧→新表见 [CHANGELOG_1.6.3](docs/CHANGELOG_1.6.3.md)。
- 工具：新增 `tools/resize_placed_models.py`（幂等、`--check` 验证全部23目标；只改block模型及4个宽家具blockstate，不改图标/贴图/配方）。`validate_assets.py`/`verify_npu.py`已同步。18个Java源、32个运行时class；JAR31个block模型文件（23逻辑方块+8半模型）。
- **实机验证（1.6.3 新创造世界）**：四个宽家具均真实右键放置，截图确认两格连续；冰箱实机放大；其余19个单格模型用setblock排成三行实拍正常。两格组装台从左右任一半都能打开同一保存项目（BE只在FOOT主半创建），破坏右半后两格一起消失并只掉落保存的机箱。1.6.2红色只读UI也在本轮 finally 实拍到。证据在 [docs/validation/1.6.3/](docs/validation/1.6.3/) 与 [1.6.2补图](docs/validation/1.6.2/red-ui-confirmed-1.6.3-runtime.png)。
- 边界/未测：未在真正旧版世界做升级端到端（按属性默认值/兼容模型静态验证）；未逐个实拍四家具全部朝向（实机朝南）；未测爆炸/活塞/命令只删一半等异常；生存掉落数量按SKIP_DROPS+loot路径设计，实机破坏使用创造模式。

## 1.6.1–1.6.2 已有功能摘要

- **1.6.2**：不存在的舱位保留但深红只读不可点击；无主板其他行红字“请先装主板”，服务器要求先装BOARD；桌面仅TF红；Orange Pi四行红字显示板载 `Allwinner A733` / `LPDDR5 12GB` / RAM2不可用 / `Imagination BXM-4-64`，可交互仅CASE/BOARD/COOLER/NVMe/PSU/TF；原显示名“存储/STORAGE”改 **NVMe**（内部`STORAGE`/NBT`storage`不变）；`已装n/总`动态分母（无主板1、桌面8、OrangePi5）；`memoryName`数据字段默认LPDDR5 12GB。
- **1.6.1**：52个非机箱硬件手持模型归一化（最长轴16中心8；CPU约×3.82、NVMe×4.17、内存×2.51、大机箱不动）；九档TF卡8/16/32/64/128/256/512/1024/2048GB，原创图标/3D模型/配色/容量tooltip/每张1W游戏功耗；独立`PartType.TF`末尾追加ordinal9、10槽BE/NBT/ScreenHandler、旧9槽兼容；TF只能进TF舱、NVMe只能STORAGE；OrangePi可TF-only存储（例49W）或NVMe+TF（例55W，NBT写`storage`+`tf`）；五桌面拒绝TF，OrangePi只允许散热/NVMe/电源/TF，拒绝额外RAM/RAM2/GPU/独立CPU。官方TF标称128GB，九档全接受是设计选择。来源 [BOARD_SLOTS](docs/BOARD_SLOTS.md)，1.6.1验证见 [docs/validation/1.6.1/](docs/validation/1.6.1/)。
- **1.6.0-Ultra**：`nonOpaque`修放置蓝洞、3D预览`-150Z`补偿、BE持久化/服务端权威组装/半成品退出保留/破坏掉落、OrangePi初版、可选独显与内存规则。详见 [CHANGELOG_1.6.0-Ultra](docs/CHANGELOG_1.6.0-Ultra.md)。
- 更早1.5/1.4/1.3保留历史changelog；`others/`是整理时原始备份，不参与运行/打包/Git。

## 目录结构

```text
D:\MinecraftMod20261220\
├─ README.md                     本指南
├─ docs\
│  ├─ ARCHITECTURE.md            当前架构、数据流、工具与修 Bug 入口（含1.6.3宽家具）
│  ├─ CHANGELOG_1.6.3.md         当前：全部放置模型放大；四款两格宽；旧存档兼容
│  ├─ CHANGELOG_1.6.2.md         红行只读/板载硬件/NVMe
│  ├─ CHANGELOG_1.6.1.md         模型缩放、TF九档、主板插槽
│  ├─ CHANGELOG_1.6.0-Ultra.md   渲染、持久化、可选硬件、Orange Pi
│  ├─ CHANGELOG_1.5.0-Ultra.md / 1.4.1 / 1.4.0 / 1.3.0  历史原文
│  ├─ BOARD_SLOTS.md             六款主板官方规格来源与逐舱配置
│  ├─ CPU_NPU.md                 CPU/NPU 数值表历史说明
│  ├─ ASSET_SOURCES.md           第三方素材 + 原创美术/放置模型后处理说明
│  ├─ OPEN_SOURCE_README.md      原开源发布说明快照（旧布局）
│  └─ validation\
│     ├─ 1.6.3\                  1.6.3放置模型实机截图、宽家具/旧兼容说明
│     ├─ 1.6.2\                  19项Fabric运行时自检 + 1.6.3实拍红UI补图
│     ├─ 1.6.1\                  selftest.txt + 图标/十舱位/TF 实机截图 + TF 图标总览
│     └─ 1.6.0-Ultra\            1.6.0 自检与渲染截图
├─ src\main\java\dev\neonchassis\ 18个Java源文件（编译为32个运行时class），含WideFurnitureBlock
├─ src\main\resources\            fabric.mod.json、语言、模型、贴图、数据表、资产署名
├─ tools\                         build_mod.py、package_jar.py、verify_npu.py、validate_assets.py、resize_placed_models.py、normalize_item_models.py、generate_* 等
├─ THIRD_PARTY_LICENSES\         第三方许可证原文/摘要
├─ build.gradle / gradle.properties / settings.gradle / LICENSE
├─ dist\                         当前1.6.3 + 保留的1.6.2、1.6.1、1.6.0-Ultra、1.5.0-Ultra JAR
├─ build\                        本地编译/重映射class与JAR（忽略）
├─ .build-libs\                  离线构建库/映射/依赖缓存（忽略，勿删）
└─ others\                       整理时原始备份归档（忽略，不参与运行/打包/Git）
```

## 构建与校验

```powershell
$env:JAVA_HOME = 'C:\Program Files\Amazon Corretto\jdk21.0.13_0'
python tools\build_mod.py              # javac --release17 -> TinyRemapper -> package_jar.py
python tools\validate_assets.py        # 方块/图标/3D手持/半模型/状态/归一化全部资源校验
python tools\verify_npu.py             # 数值/规则/宽家具/资源/最终JAR 断言
python tools\resize_placed_models.py --check  # 23个放置模型目标尺寸/半模型/宽state检查
```

- `tools/build_mod.py` 离线一键构建，需要 `.build-libs/` 的已缓存依赖（忽略不入库）；`package_jar.py` 从 `gradle.properties` 读版本（现`1.6.3`），输出 `dist/neonchassis-1.20.1-<version>.jar`，断言版本/资源哈希/class。「标准Gradle Loom配置保留，但本机无Gradle/Wrapper，实际用离线脚本」。
- 若由 `tools/build_assets.py` 重新烘焙原作模型：该脚本产生旧的7.2单位/米小尺寸；**之后必须运行 `python tools/resize_placed_models.py`** 把全部23个放置模型放大/切分（宽家具会生成左右半与旧兼容单格）。工具对已处理模型幂等，不重覆缩放。
- **1.6.3最终校验**：`resize_placed_models --check`→`ALL_23_PLACED_MODEL_TARGETS_OK`；`validate_assets` exit0（31模型文件/23逻辑/38334元素/2031最大面/83图标/60手持）；`verify_npu` exit0（`NEONCHASSIS_VERIFY_OK`，版本1.6.3、32 class、宽家具源码/状态/JAR全通过）。成品JAR 1,723,978字节，SHA-256 `cd4e2763…6274ec`。
- 1.6.2最终Fabric运行时回归19/19仍记录在 [docs/validation/1.6.2/selftest.txt](docs/validation/1.6.2/selftest.txt)；1.6.3的基础规则未改且静态verify覆盖，本轮重点实机核对模型/放置结构见上。
- 正式使用前备份存档；1.6.2→1.6.3网络协议、NBT键、硬件数值不变，但家具方块状态新增wide属性/四款行为改两格，建议两端与存档备份同步更新。

## Git / 发布 / 归档

- 私有仓库：[952313/Neon-Chassis-Ultra](https://github.com/952313/Neon-Chassis-Ultra)。已发布：`V1.6.0-Ultra`（tag/commit `11ebaf7`，SHA-256 `5c5943af…3dbb1`）、`V1.6.1`（tag `7e987c3`，SHA-256 `67d7b3d1…6e8330`）、`V1.6.2`（tag `94ff03b`，SHA-256 `c22f4265…9cb7879`；正式latest）。1.6.2附件1,661,571字节，GitHub digest一致。
- **Release `V1.6.3`** 已发布（正式、非草稿、非预发布、最新）：<https://github.com/952313/Neon-Chassis-Ultra/releases/tag/V1.6.3>，标签/构建提交 `8584bd512a46fd2f5559bd033dcd4c2a489e383a`，附件 `neonchassis-1.20.1-1.6.3.jar` 1,723,978字节，GitHub digest 与本地 SHA-256均为 `cd4e2763…6274ec`。`.gitignore`排除`others/`、`.build-libs/`、`build/`、`.work/`与缓存；源码、工具、docs、验证证据、dist JAR纳入Git。
- 2026-12-20最初整理将1,913个原始文件（161,693,898字节）移入`others/`（SHA-256清单`others/MANIFEST.tsv`通过），588个原始活动文件保留；1.6.x所有更改都是后续任务要求的源码/资源/文档变更，`others/`备份本身未改。
