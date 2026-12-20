# Neon Chassis Ultra · 工作区指南

Minecraft **1.20.1 / Fabric** 的装机与家具模组 **Neon Chassis Ultra（霓虹机箱）** 活动项目根目录。2026-12-20 依次完成：工作区整理归档 → [1.6.0-Ultra](docs/CHANGELOG_1.6.0-Ultra.md) 的渲染/持久化/可选硬件修复 → [1.6.1](docs/CHANGELOG_1.6.1.md) 的图标缩放、TF 卡与逐主板插槽限制 → [1.6.2](docs/CHANGELOG_1.6.2.md) 的只读红行/板载硬件显示/NVMe 标签修正。**版本号自 1.6.1 起不带 `-Ultra` 后缀**；当前成品版本 `1.6.2`。旧 CHANGELOG/旧 JAR 保留历史，不改写已发布标签。

## 项目速览

| 项目 | 值 |
| --- | --- |
| 模组 | Neon Chassis Ultra，当前版本 `1.6.2`（无后缀），mod id `neonchassis` |
| 平台 | Minecraft 1.20.1、Fabric、Java 17+（JDK 21 编译到 `--release 17`） |
| 入口 | 主端 `dev.neonchassis.NeonChassis`；客户端 `dev.neonchassis.client.NeonClient` |
| 当前成品 | [neonchassis-1.20.1-1.6.2.jar](dist/neonchassis-1.20.1-1.6.2.jar)（1,661,571 字节） |
| 当前成品 SHA-256 | `c22f42651e0c4ca27013ecff1c04974f706663959e97888ea460e74259cb7879` |
| 保留的旧发行 | [1.6.1](dist/neonchassis-1.20.1-1.6.1.jar)（GitHub Release `V1.6.1`）；[1.6.0-Ultra](dist/neonchassis-1.20.1-1.6.0-Ultra.jar)（`V1.6.0-Ultra`）；[1.5.0-Ultra](dist/neonchassis-1.20.1-1.5.0-Ultra.jar) |
| 许可证 | 原创代码/美术为 MIT；第三方素材见 [THIRD_PARTY_LICENSES](THIRD_PARTY_LICENSES/) 与 [docs/ASSET_SOURCES.md](docs/ASSET_SOURCES.md) |

先读 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)：当前源码地图、组装/持久化数据流、NBT 契约、工具链和修 Bug 入口。当前版本改动、验证与边界见 [docs/CHANGELOG_1.6.2.md](docs/CHANGELOG_1.6.2.md)；TF/图标/逐主板限制见 [docs/CHANGELOG_1.6.1.md](docs/CHANGELOG_1.6.1.md)；主板资料见 [docs/BOARD_SLOTS.md](docs/BOARD_SLOTS.md)。

## 1.6.2 要点（当前版本）

用户修正要求：“不是不要显示，是变红无法点击”。完整细节见 [CHANGELOG_1.6.2](docs/CHANGELOG_1.6.2.md)。

- **左侧仍显示全部 10 行**，根据已装主板的 `BoardSlots` 将不存在的舱位显示为深红底、红字，只读不可点击：不聚焦、不弹取回、不安装。`CASE`/`BOARD` 永远可用；BOARD 为空时其他 8 行红色 `请先装主板`，服务器也要求先装 BOARD 再装其他件。
- **五款桌面主板**：CPU、COOLER、RAM、RAM2、GPU、NVMe、PSU 正常可交互；只有 `TF 卡` 红字 `不可用`。
- **Orange Pi 4 Pro**：CASE/BOARD/COOLER/NVMe/PSU/TF 正常可交互；其余四行红色只读但显示板上真实资源：`CPU → Allwinner A733`、`RAM → LPDDR5 12GB`、`RAM2 → 不可用`、`GPU → Imagination BXM-4-64`。不再显示灰色 `EMPTY`，但也不能插独立 CPU/DDR/GPU。Orange Pi 默认板载内存标签写入 `PartItem.Features.memoryName="LPDDR5 12GB"`，tooltip/右栏同步。
- **原 STORAGE 显示名改为 `NVMe`**（中英文）；内部 `PartType.STORAGE` / NBT `storage` 键不变以兼容旧存档。顶部已装计数分母改为当前主板实际可用且非 CASE 的舱位数：无主板 `1`、桌面 `8`、Orange Pi `5`。
- 1.6.1 的 **52 个非机箱硬件模型归一化**（最长轴16/中心8，CPU约×3.82、NVMe约×4.17、内存约×2.51，大机箱不动）、九种 TF 容量独立图标/模型/1W 游戏功耗、TF-only 可作 Orange Pi 存储、NVMe+TF 同时可装、逐主板 `install` 拒绝 + `inspect` 兜底、旧9槽 NBT 兼容全部保留。

## 验证状态（1.6.2）

- 最终成品 `validate_assets.py` exit 0：`VALIDATION_OK`，23 方块模型/32,856 元素、83 图标、60 个 3D 手持模型、52 个非机箱硬件归一化通过。
- 最终成品 `verify_npu.py` exit 0：`NEONCHASSIS_VERIFY_OK`，版本 `1.6.2`、31 个重映射 class、52 PartItems（43普通+9TF）与8命名机箱；静态锁定动态红行、板载值、NVMe 标签、先装主板、完整 GPU 名称显示宽度及全部1.6.1规则。
- **最终 1.6.2 JAR 的 Fabric 1.20.1 运行时自检 19/19 通过**：Orange Pi 的 `Allwinner A733` / `Imagination BXM-4-64` / `LPDDR5 12GB` 元数据、可用舱位/拒绝说明、五款桌面与 TF 拒绝、Orange Pi + TF128 仍 49W/3TOPS、输出 NBT 不变；原始输出 [docs/validation/1.6.2/selftest.txt](docs/validation/1.6.2/selftest.txt)。
- **实机边界：** 1.6.2 隔离客户端成功加载、进入新世界；继续发放物品时测试窗口被外部操作最小化，按桌面交互规则停止操作该窗口，因此这次**没有完成打开组装台后的红色只读 UI 实拍确认**。不把旧版或代码推断冒充 1.6.2 实机截图。恢复窗口后应核对：无主板红行/先装主板、Orange Pi 四行板载信息与 GPU 全名、桌面只 TF 红、点击红行不变焦点、NVMe 标签与动态分母。其余 UI/规则仍由编译、静态断言和运行时测试覆盖。

## 1.6.1 及更早版本要点

- **1.6.1**：52 个非命名机箱硬件模型等比缩放/居中到最长轴16；九种 TF（8/16/32/64/128/256/512/1024/2048GB）有原创图标、3D模型、鲜明标签色和容量 tooltip；独立 `PartType.TF` 追加 ordinal 9，旧槽兼容；TF 只能进 TF 舱、NVMe 只能进 `STORAGE`；Orange Pi 可 TF-only 存储或 NVMe+TF 双存储并分别写 `storage`/`tf`。五款桌面拒绝 TF（官方无 microSD 槽）；Orange Pi 只允许散热/NVMe/电源/TF，拒绝额外 RAM/RAM2/独立GPU/CPU。Orange Pi 官方标称 TF 最高128GB，模组九档全部接受是明确设计选择。完整来源/代表型号 [BOARD_SLOTS](docs/BOARD_SLOTS.md)。1.6.1 实机截图见 [docs/validation/1.6.1/](docs/validation/1.6.1/)。
- **1.6.0-Ultra**：[渲染/持久化修复](docs/CHANGELOG_1.6.0-Ultra.md)：`.nonOpaque()` 修地面蓝洞；3D 预览 `-150Z` 补偿；真实9(现10)槽 BE/NBT、服务端 `AssemblyLogic` 权威操作、空手/持机箱打开逻辑、掉落返还；iGPU/LPDDR 可选规则与 Orange Pi 初版；1.6.0 自检54项与截图在 [docs/validation/1.6.0-Ultra/](docs/validation/1.6.0-Ultra/)。
- **1.5.0-Ultra / 1.4.x / 1.3.0**：见 `docs/CHANGELOG_*.md` 历史原文。`others/` 是整理时原始备份，不参与运行/打包/Git。

## 目录结构

```text
D:\MinecraftMod20261220\
├─ README.md                     本指南
├─ docs\
│  ├─ ARCHITECTURE.md            当前架构、数据流、工具与修 Bug 入口（含1.6.2）
│  ├─ CHANGELOG_1.6.2.md         当前版本：红行只读/板载硬件/NVMe/内存标签
│  ├─ CHANGELOG_1.6.1.md         模型缩放、TF九档、主板插槽
│  ├─ CHANGELOG_1.6.0-Ultra.md   渲染、持久化、可选硬件、Orange Pi
│  ├─ CHANGELOG_1.5.0-Ultra.md / 1.4.1 / 1.4.0 / 1.3.0  历史原文
│  ├─ BOARD_SLOTS.md             六款主板官方规格来源与逐舱配置
│  ├─ CPU_NPU.md                 CPU/NPU 数值表历史说明
│  ├─ ASSET_SOURCES.md           第三方素材 + Orange Pi/TF 原创美术说明
│  ├─ OPEN_SOURCE_README.md      原开源发布说明快照（旧布局）
│  └─ validation\
│     ├─ 1.6.2\                  最终JAR的19项Fabric运行时自检
│     ├─ 1.6.1\                  selftest.txt + 图标/十舱位/TF 实机截图 + TF 图标总览
│     └─ 1.6.0-Ultra\            1.6.0 自检与渲染截图
├─ src\main\java\dev\neonchassis\ 17 个 Java 源文件（编译为 31 个运行时 class）
├─ src\main\resources\            fabric.mod.json、语言、模型、贴图、数据表、资产署名
├─ tools\                         build_mod.py、package_jar.py、verify_npu.py、validate_assets.py、normalize_item_models.py、generate_orange_pi_assets.py、generate_tf_assets.py 等
├─ THIRD_PARTY_LICENSES\         第三方许可证原文/摘要
├─ build.gradle / gradle.properties / settings.gradle / LICENSE
├─ dist\                         当前 1.6.2 + 保留的 1.6.1、1.6.0-Ultra、1.5.0-Ultra JAR（纳入 Git）
├─ build\                        本地命名/重映射 JAR、当前 class（.gitignore 忽略）
├─ .build-libs\                  离线构建库/映射/依赖缓存（忽略，勿删）
└─ others\                       整理时的本地备份归档（忽略，不参与运行/打包/Git）
```

## 构建与校验

```powershell
$env:JAVA_HOME = 'C:\Program Files\Amazon Corretto\jdk21.0.13_0'
python tools\build_mod.py       # javac --release17 -> TinyRemapper named->intermediary -> package_jar.py；读 gradle.properties 的 mod_version
python tools\validate_assets.py # 资源/模型归一化/图标尺寸校验
python tools\verify_npu.py      # 规则/主板配置/TF/1.6.2动态UI/资源/重映射成品 JAR 断言
```

- `tools/build_mod.py` 是 1.6.0 新增的离线一键构建；`package_jar.py` 从 `gradle.properties` 读取版本（现 `1.6.2`），输出 `dist/neonchassis-1.20.1-<version>.jar`，断言嵌入版本/资源哈希/class 集。它需要 `.build-libs/` 下已有离线依赖（`minecraft-named.jar`、`annotations`、`remapped/*.jar`、`compile-libs/*.jar`、`remapper/*.jar`、`tiny-remapper.jar`、`mapping-io-*.jar`、`yarn-mappings.tiny`）；这些均被 Git 忽略。标准 `build.gradle` Fabric Loom 配置保留，但当前机器没有 Gradle 可执行/Wrapper，未用 Gradle 构建。
- 历史验证：1.6.1 的 `validate_assets`/`verify_npu` 通过、Fabric 自检88/88、真实客户端截图与点击见 [CHANGELOG_1.6.1](docs/CHANGELOG_1.6.1.md)。本轮最终1.6.2验证见上方“验证状态”。历史临时运行时与自检脚本在 `.work/`（忽略，结束清理），结果已复制到 docs；历史辅助工具旧机路径未改，非本轮运行入口。
- 正式使用前仍建议备份存档。协议：1.6.0→1.6.1 槽位数变化两端不兼容；1.6.1→1.6.2 槽位编号/NBT/协议包结构未变，但为保证规则一致建议两端同版本。

## Git / 发布 / 归档

- 私有仓库：[952313/Neon-Chassis-Ultra](https://github.com/952313/Neon-Chassis-Ultra)。**Release `V1.6.0-Ultra`** 正式发布，commit `11ebaf7`，附件 SHA-256 `5c5943af…3dbb1`。**Release `V1.6.1`** 正式发布：<https://github.com/952313/Neon-Chassis-Ultra/releases/tag/V1.6.1>，tag/构建提交 `7e987c31a168f4e276a7b40133c259947f91817d`，附件 `neonchassis-1.20.1-1.6.1.jar` 1,660,116 字节，SHA-256 `67d7b3d1…6e8330`（github digest一致）。1.6.1 源码在 main 的后续纯文档提交 `125f7af`。
- **Release `V1.6.2`** 已发布（正式、非草稿、非预发布、最新）：<https://github.com/952313/Neon-Chassis-Ultra/releases/tag/V1.6.2>，标签/构建提交 `94ff03b6335be1b7d0feecbe311288ff46e9ca5b`，附件 `neonchassis-1.20.1-1.6.2.jar` 1,661,571 字节，GitHub digest 与本地 SHA-256 均为 `c22f4265…9cb7879`。`.gitignore` 排除 `others/`、`.build-libs/`、`build/`、`.work/` 与缓存；源码、工具、docs、验证证据与 dist JAR 纳入 Git。
- 2026-12-20 最初整理将 **1,913 个原始文件（161,693,898 字节）**移入 `others/`（SHA-256 清单 `others/MANIFEST.tsv` 全部通过），588 个原始活动文件保留；1.6.x 的所有更改都是后续任务明确要求的源码/资源/文档变更，`others/` 备份本身未改。旧崩溃日志是 neonchassis 1.4.0 的历史证据，不应误当当前 Bug。
