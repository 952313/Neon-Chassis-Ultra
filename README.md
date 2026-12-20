# Neon Chassis Ultra · 工作区指南

Minecraft **1.20.1 / Fabric** 的装机与家具模组 **Neon Chassis Ultra（霓虹机箱）** 活动项目根目录。2026-12-20 依次完成了：工作区整理归档 → [1.6.0-Ultra](docs/CHANGELOG_1.6.0-Ultra.md) 的渲染/持久化/可选硬件修复 → [1.6.1](docs/CHANGELOG_1.6.1.md) 的图标缩放、TF 卡与逐主板插槽限制。**从 1.6.1 起版本号不再带 `-Ultra` 后缀**；成品内版本为 `1.6.1`。更早 CHANGELOG 保留历史原文。

## 项目速览

| 项目 | 值 |
| --- | --- |
| 模组 | Neon Chassis Ultra，当前版本 `1.6.1`（无后缀），mod id `neonchassis` |
| 平台 | Minecraft 1.20.1、Fabric、Java 17+（JDK 21 编译到 `--release 17`） |
| 入口 | 主端 `dev.neonchassis.NeonChassis`；客户端 `dev.neonchassis.client.NeonClient` |
| 当前成品 | [neonchassis-1.20.1-1.6.1.jar](dist/neonchassis-1.20.1-1.6.1.jar)（1,660,116 字节） |
| 成品 SHA-256 | `67d7b3d1e7a6e0f6ad3827b7c1e35fd80404f78c64e7b9782972b21f7a6e8330` |
| 保留的旧发行 | [1.6.0-Ultra](dist/neonchassis-1.20.1-1.6.0-Ultra.jar)（GitHub Release `V1.6.0-Ultra`）；[1.5.0-Ultra](dist/neonchassis-1.20.1-1.5.0-Ultra.jar)（历史） |
| 许可证 | 原创代码/美术为 MIT；第三方素材见 [THIRD_PARTY_LICENSES](THIRD_PARTY_LICENSES/) 与 [docs/ASSET_SOURCES.md](docs/ASSET_SOURCES.md) |

先读 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)：当前源码地图、组装/持久化数据流、NBT 契约、工具链和修 Bug 入口。1.6.1 的改动、验证证据与边界见 [docs/CHANGELOG_1.6.1.md](docs/CHANGELOG_1.6.1.md)；各主板插槽的调查依据见 [docs/BOARD_SLOTS.md](docs/BOARD_SLOTS.md)。

## 1.6.1 要点（当前版本）

- **物品栏图标太小**：`tools/normalize_item_models.py` 把全部 **52 个非命名机箱硬件模型**等比缩放并居中到最长轴 16 模型单位、中心 `(8,8,8)`；CPU ×3.8172、NVMe ×4.1667、内存 ×2.5063，大件水冷略缩 ×0.9403，8 个命名机箱保持原样。实机快捷栏图标明显变大、可区分。
- **TF 卡九档**：`tf_8g/tf_16g/tf_32g/tf_64g/tf_128g/tf_256g/tf_512g/tf_1024g/tf_2048g` → 中文 `TF 卡 8GB…2048GB` / `TF Card 8GB…2048GB`。新独立 `PartType.TF` 舱位追加在枚举末尾（ordinal 9），旧 9 槽存档兼容；新十槽 BE/NBT/ScreenHandler、`/9` 计数、新图标+3D 微卡模型+容量 tooltip；每张 1W（游戏估值）。TF 只能进 TF 舱，NVMe 只能进 `STORAGE`；Orange Pi 可用 TF 作为唯一存储（最小例 49W），也可同时装 NVMe+TF（例 55W，输出 NBT 同时有 `storage` 与 `tf`）。
- **逐主板插槽配置**：新增 `BoardSlots`，`AssemblyLogic.install` 禁止插入物理上没有的槽并将已暂存的不兼容件写入 `inspect` 最终拒绝；主板 tooltip 列可用插槽。Orange Pi 4 Pro 现只允许 `COOLER / STORAGE / PSU / TF`，**拒绝 DDR RAM1、RAM2、独显与独立 CPU**；五款桌面主板允许 CPU/散热/RAM1/RAM2/GPU/NVMe/PSU，但**全部拒绝 TF 卡**（官方规格均无 microSD/TF 槽）。Orange Pi 官方 TF 标称最高128GB，但按用户指定的九档容量全部接受，这是明确的设计选择。
- `V1.6.0-Ultra` 已发布为 GitHub Release 并附 JAR；当前仓库随后提交 1.6.1。1.6.0 与 1.6.1 两端协议不兼容，需同步升级。

## 1.6.0-Ultra 已包含的修复

- `NeonBlocks.decor(...)` 统一 `.nonOpaque()`：非满格放置方块不再剔除下方地面（截图蓝洞修复）。
- `AssemblyBenchBlockEntity` 持久 9 槽（1.6.1 后 10 槽）：点击背包只取 1 个进对应舱，点击已装舱取回，CLEAR 返还，退出保留，破坏掉落全部；服务端 `AssemblyLogic` 权威校验。
- 3D 预览 `drawItem` 的内部 `+150 Z` 已在缩放/旋转矩阵中抵消，机箱预览固定在框内；1.6.1 实机截图再次确认。
- iGPU 可省独显、板载 LPDDR 可省内存、RAM2 可选规则；Orange Pi 4 Pro 集成 SoC/CPU/iGPU/NPU 3 TOPS/LPDDR5。

## 目录结构

```text
D:\MinecraftMod20261220\
├─ README.md                     本指南
├─ docs\
│  ├─ ARCHITECTURE.md            当前架构、数据流、工具与修 Bug 入口
│  ├─ CHANGELOG_1.6.1.md         当前版本：图标/TF/主板插槽/验证
│  ├─ CHANGELOG_1.6.0-Ultra.md   上一版本（渲染、持久化、可选硬件、Orange Pi）
│  ├─ CHANGELOG_1.5.0-Ultra.md / 1.4.1 / 1.4.0 / 1.3.0  历史原文
│  ├─ BOARD_SLOTS.md             六款主板官方规格来源与逐舱配置
│  ├─ CPU_NPU.md                 CPU/NPU 数值表历史说明
│  ├─ ASSET_SOURCES.md           第三方素材 + Orange Pi/TF 原创美术说明
│  ├─ OPEN_SOURCE_README.md      原开源发布说明快照（旧布局）
│  └─ validation\
│     ├─ 1.6.1\                  selftest.txt + 图标/十舱位/TF 实机截图 + TF 图标总览
│     └─ 1.6.0-Ultra\            1.6.0 自检与渲染截图
├─ src\main\java\dev\neonchassis\ 17 个 Java 源文件（编译为 31 个运行时 class）
├─ src\main\resources\            fabric.mod.json、语言、模型、贴图、数据表、资产署名
├─ tools\                         build_mod.py、package_jar.py、verify_npu.py、validate_assets.py、normalize_item_models.py、generate_orange_pi_assets.py、generate_tf_assets.py 等
├─ THIRD_PARTY_LICENSES\         第三方许可证原文/摘要
├─ build.gradle / gradle.properties / settings.gradle / LICENSE
├─ dist\                         当前 1.6.1 + 保留的 1.6.0-Ultra、1.5.0-Ultra JAR（纳入 Git）
├─ build\                        本地命名/重映射 JAR、当前 class（.gitignore 忽略）
├─ .build-libs\                  离线构建库/映射/依赖缓存（忽略，勿删）
└─ others\                       整理时的本地备份归档（忽略，不参与运行/打包/Git）
```

## 构建与校验

```powershell
$env:JAVA_HOME = 'C:\Program Files\Amazon Corretto\jdk21.0.13_0'
python tools\build_mod.py       # javac --release17 -> TinyRemapper named->intermediary -> package_jar.py；读 gradle.properties 的 mod_version
python tools\validate_assets.py # 资源/模型归一化/图标尺寸校验
python tools\verify_npu.py      # 规则/主板配置/TF/资源/重映射成品 JAR 断言
```

- `tools/build_mod.py` 是 1.6.0 新增的离线一键构建；`package_jar.py` 从 `gradle.properties` 读取版本（现 `1.6.1`），输出 `dist/neonchassis-1.20.1-<version>.jar`，断言嵌入版本/资源哈希/class 集。它需要 `.build-libs/` 下已有离线依赖（`minecraft-named.jar`、`annotations`、`remapped/*.jar`、`compile-libs/*.jar`、`remapper/*.jar`、`tiny-remapper.jar`、`mapping-io-*.jar`、`yarn-mappings.tiny`）；这些均被 Git 忽略。标准 `build.gradle` Fabric Loom 配置保留，但当前机器没有 Gradle 可执行/Wrapper，未用 Gradle 构建。
- 1.6.1 校验结果：`validate_assets.py` exit 0（`VALIDATION_OK`：23 方块模型/32,856 元素不变、**83** 个 128×128 图标、**60** 个 3D 手持模型、52 个非机箱硬件归一化）；`verify_npu.py` exit 0（`NEONCHASSIS_VERIFY_OK`：52 PartItem = 43普通 + 9 TF，8 命名机箱，31 class，版本 `1.6.1`）。
- Fabric 运行时自检（MC 1.20.1 + Fabric Loader 0.20.1 + Java 21，真实注册表、最终 1.6.1 JAR，无窗口）：**88/88 通过**；含全部主板槽位矩阵、九档 TF 兼容与输出、NVMe+TF 并存、拒绝不存在槽位的 inspect 校验、10 槽 NBT 往返；原始输出 [docs/validation/1.6.1/selftest.txt](docs/validation/1.6.1/selftest.txt)。
- 1.6.1 实机：隔离创造世界实际打开 10 舱位组装台；热栏图标放大可辨、3D 预览固定框内（[10舱位截图](docs/validation/1.6.1/ten-bays-preview-and-icons.png)）；真实点击 Orange Pi 后点 RAM/GPU 被红字拒绝；TF 128GB 成功装入 TF 舱并显示容量/1W，遥测 41W；CLEAR 正常返还；装 ROG X870E 后点 TF 被拒绝。截图与细节见 [CHANGELOG_1.6.1.md](docs/CHANGELOG_1.6.1.md)。
- 边界：本轮未再次实机完成整机成功组装/退出重开全链路（由运行时自检和 1.6.0 实机覆盖）；`EJECT` 鼠标路径仍未逐项实机点击；未测多人并发/光影/大型整合包。正式使用前备份存档。
- 历史辅助脚本 `tools/runtime_smoke_test.py`/`extract_compile_deps.py` 仍有旧机 `C:\Users\19901\...` 路径未改；本轮临时隔离运行时与自检模组位于 `.work/`（忽略，任务结束清理），自检证据已复制到 docs。

## Git / 发布 / 归档

- 私有仓库：[952313/Neon-Chassis-Ultra](https://github.com/952313/Neon-Chassis-Ultra)。**Release `V1.6.0-Ultra`** 已发布并上传 `neonchassis-1.20.1-1.6.0-Ultra.jar`（SHA-256 `5c5943af…3dbb1`）；1.6.0 版本提交 `11ebaf7`。
- **Release `V1.6.1`** 已发布（正式版、非草稿、非预发布、最新）：<https://github.com/952313/Neon-Chassis-Ultra/releases/tag/V1.6.1>，标签/构建提交 `7e987c31a168f4e276a7b40133c259947f91817d`，附件 `neonchassis-1.20.1-1.6.1.jar` 1,660,116 字节，GitHub digest 与本地 SHA-256 均为 `67d7b3d1…6e8330`。1.6.1 的提交已推送到 `origin/main`。
- `.gitignore` 排除 `others/`、`.build-libs/`、`build/`、`.work/` 与缓存；源码、工具、docs、验证证据与 dist JAR 纳入 Git。
- 2026-12-20 最初整理将 **1,913 个原始文件（161,693,898 字节）**移入 `others/`（SHA-256 清单 `others/MANIFEST.tsv` 全部通过），588 个原始活动文件保留；整理未丢文件。1.6.x 的所有更改都是后续任务明确要求的源码/资源/文档变更，`others/` 备份本身未改。旧崩溃日志是 neonchassis 1.4.0 的历史证据，不应误当当前 Bug。
