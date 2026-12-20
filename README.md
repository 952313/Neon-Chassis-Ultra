# Neon Chassis Ultra · 工作区指南

这是 Minecraft **1.20.1 / Fabric** 模组 **Neon Chassis Ultra（霓虹机箱）** 的活动项目根目录。2026-12-20 先归档整理了原朋友工作区（原 `neonchassis-work/` 已提升到这里），随后完成 **1.6.0-Ultra** 的渲染/组装台修复与可选硬件扩展。历史细节见 [docs/CHANGELOG_1.6.0-Ultra.md](docs/CHANGELOG_1.6.0-Ultra.md)。

## 项目速览

| 项目 | 值 |
| --- | --- |
| 模组 | Neon Chassis Ultra，当前版本 `1.6.0-Ultra`，mod id `neonchassis` |
| 平台 | Minecraft 1.20.1、Fabric、Java 17+（JDK 21 编译到 `--release 17`） |
| 入口 | 主端 `dev.neonchassis.NeonChassis`；客户端 `dev.neonchassis.client.NeonClient` |
| 当前成品 | [neonchassis-1.20.1-1.6.0-Ultra.jar](dist/neonchassis-1.20.1-1.6.0-Ultra.jar)（1,557,662 字节） |
| 成品 SHA-256 | `5c5943af696662c79f5a6ed392a1989d09b9fb7147faecabf3d174ec9583dbb1` |
| 上一版 | [neonchassis-1.20.1-1.5.0-Ultra.jar](dist/neonchassis-1.20.1-1.5.0-Ultra.jar)，1,530,053 字节，哈希 `c35c5d7c…f98162058`，保留用于回退/对照 |
| 许可证 | 原创代码/美术为 MIT；第三方素材许可见 [THIRD_PARTY_LICENSES](THIRD_PARTY_LICENSES/) 与 [docs/ASSET_SOURCES.md](docs/ASSET_SOURCES.md) |

先读 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)：源码文件地图、组装/持久化数据流、NBT 约定、构建与校验工具、按 Bug 类型找入口。本轮变更、规则表、Orange Pi 命名说明和验证证据在 [docs/CHANGELOG_1.6.0-Ultra.md](docs/CHANGELOG_1.6.0-Ultra.md)。

## 1.6.0-Ultra 做了什么

- **渲染异常**：`NeonBlocks.decor(...)` 统一 `.nonOpaque()`，非满格家具/机箱/组装台不再让区块剔除下方草方块顶面（截图里的整格纯蓝洞）。实机放置 `pc_case`、`assembly_bench`、`sofa` 复核地面完整。
- **组装台持久槽位**：新增 `AssemblyBenchBlockEntity`（9 槽，`Items` NBT 持久化）。点击背包兼容硬件只取 1 个放进对应槽；点击已装槽取回；CLEAR 返还全部；破坏组装台掉落全部；关闭界面/走开物品仍在台面，含机箱的半成品可空手重开。旧客户端“只记背包槽位号”的 `selected[]` 已删除，全部移动服务端校验。
- **3D 预览**：抵消 `DrawContext.drawItem` 的内部 +150 Z 平移，修复旋转时机箱横向甩出预览框扫过整个界面的问题；重新打开会聚焦已装部件。
- **可选规则**：单独 RAM1 + 空 RAM2 合法；所有当前 CPU 按实际 iGPU 标记，GPU 可选；Orange Pi 等带板载 LPDDR 的主板可省两条内存；没有 iGPU 的 CPU/主板仍需独显。散热、存储、电源、90% 电源余量仍必需，遥测与服务器共用 `AssemblyLogic.inspect`。
- **Orange Pi 4 Pro**：`neonchassis:orange_pi_4_pro`，作为集成 SoC 单板机占主板槽。产品名是 **Orange Pi 4 Pro**；**Allwinner A733** 是 SoC 型号；CPU 字段是 `2 × Cortex-A76 + 6 × Cortex-A55`；iGPU 是 `Imagination BXM-4-64`；NPU `3 TOPS`；板载 LPDDR5。无需另装 CPU，可省 GPU 和系统 RAM；有独立 3D 手持模型 + 128×128 原创建模图标。未编造功耗（额外 `watts=0`，基础 40W 规则仍生效）。
- **构建**：新增 `tools/build_mod.py` 一键离线编译/重映射/打包；`tools/package_jar.py` 从 `gradle.properties` 读版本；`tools/verify_npu.py` 更新为新规则/新类/新协议断言。

## 目录结构

```text
D:\MinecraftMod20261220\
├─ README.md                     本指南
├─ docs\                         项目文档与维护说明
│  ├─ ARCHITECTURE.md            当前架构、数据流、工具与修 Bug 入口
│  ├─ CHANGELOG_1.6.0-Ultra.md   本轮修复/功能/规则/验证（当前版本）
│  ├─ CHANGELOG_1.5.0-Ultra.md   旧版本历史记录（保留原文）
│  ├─ CHANGELOG_1.3.0.md / 1.4.0 / 1.4.1
│  ├─ CPU_NPU.md                 CPU/NPU 硬件表与历史说明
│  ├─ ASSET_SOURCES.md           第三方素材来源与 Orange Pi 原创美术说明
│  ├─ OPEN_SOURCE_README.md      原开源发布说明快照（旧布局）
│  └─ validation\1.6.0-Ultra\    本轮实机截图与 Fabric 自检输出
├─ src\main\java\dev\neonchassis\ 15 个 Java 源文件（编译为 27 个运行时 class）
├─ src\main\resources\            fabric.mod.json、语言、模型、贴图、数据表、资产署名
├─ tools\                         build_mod.py、package_jar.py、verify_npu.py、validate_assets.py、资源生成/测试脚本
│  ├─ generate_orange_pi_assets.py  Orange Pi 原创图标/3D 模型生成器
│  └─ vendor\                    资源生成用第三方 Python 库（trimesh 等）
├─ THIRD_PARTY_LICENSES\         第三方许可证原文/摘要
├─ build.gradle / gradle.properties / settings.gradle / LICENSE
├─ dist\                         当前 1.6.0-Ultra 成品 + 上一版 1.5.0-Ultra 成品（均纳入 Git）
├─ build\                        本地生成物：命名/重映射 JAR、当前 class（被 .gitignore 忽略）
├─ .build-libs\                  本地离线构建工具链与依赖（被忽略，勿删）
└─ others\                       整理时建立的本地备份归档（被忽略，不参与运行/打包/Git）
   ├─ README.md / MANIFEST.tsv   归档说明与 1,913 个文件的 SHA-256 清单
   ├─ source-release\            1.5.0-Ultra 开源发布包解压副本 + ZIP（与当时工作源码一致）
   ├─ research\model-research\   原始 3D 素材研究（只供重新生成美术）
   ├─ diagnostics\               2026-12-20 旧崩溃/启动日志与旧诊断脚手架
   ├─ release-history\           旧版本 JAR/旧预览
   ├─ runtime\                   旧隔离测试运行时
   ├─ build-history\             旧构建日志/旧 class/旧预览/旧字节码缓存
   └─ empty-leftovers\           空目录壳
```

### 构建与离线依赖

- `tools/build_mod.py` 使用本机 JDK、`.build-libs/minecraft-named.jar`、`.build-libs/remapped/*.jar`（Fabric API named 模块）、`.build-libs/compile-libs/*.jar`（Minecraft 的非原生 Java 依赖）与 `.build-libs/remapper/*.jar`（TinyRemapper 所需 ASM），输出 `build/classes/neonchassis-<version>-{named,intermediary}.jar` 并调用 `package_jar.py`。`package_jar.py` 仍读取 `build/libs/neonchassis-1.0.1.jar` 作为基线清单/旧资源模板，并验证 class 数、资源哈希与嵌入版本。
- `.build-libs/` 与 `build/` 均被 Git 忽略；重新克隆后需用标准 Gradle/Loom 或自行准备这些离线依赖。`build.gradle` 是标准 Fabric Loom 1.6.12 配置，但当前机器 PATH 无 `gradle`、项目无 Gradle Wrapper，本轮用 `build_mod.py` 构建。运行 `tools/build_mod.py` 前设置好 `JAVA_HOME`（JDK 21）并使用带 Pillow/numpy 的 Python 环境生成资源。
- `tools/build_assets.py` 重新烘焙全部第三方家具体素资源时仍需 `others/research/model-research`；3 个相关脚本的 `RESEARCH` 路径已指向归档处。`tools/generate_orange_pi_assets.py` 只生成 Orange Pi 的原创图标/模型，不依赖研究目录。
- `tools/runtime_smoke_test.py` 与 `tools/extract_compile_deps.py` 仍硬编码旧机器 `C:\Users\19901\...` 路径，未改；本轮隔离客户端测试在 `.work` 用独立临时脚本搭建，没有写回这两个历史脚本。

## 已验证项（1.6.0-Ultra）

```powershell
python tools\validate_assets.py
# exit 0：VALIDATION_OK；23 方块模型、32,856 元素、74 个 128×128 图标、51 个 3D 手持模型

python tools\verify_npu.py
# exit 0：NEONCHASSIS_VERIFY_OK；43 PartItem + 8 命名机箱；规则/协议/持久化/预览/27 个重映射 class 断言
```

- Fabric 运行时自检（MC 1.20.1 + Fabric Loader 0.20.1 + Java 21，真实注册表和最终 JAR）：**54 项全部通过**，包括规则矩阵、Orange Pi 最小配置、NBT 往返恢复（[原始结果](docs/validation/1.6.0-Ultra/selftest.txt)）。
- 隔离实机客户端：启动并加载世界；放置机箱/组装台/沙发后地面完整无蓝洞（[截图](docs/validation/1.6.0-Ultra/placed-blocks-render-fixed.png)）；真实点击放入 Orange Pi、散热、NVMe、电源，Esc 关闭后空手重开仍在台面；拒绝在 Orange Pi 上另装 CPU；完成最小 Orange Pi 组装并读取成品 NBT（`npu:3, watts:54, assembled:1b, board:"orange_pi_4_pro", cooler:"rog_fans", storage:"nvme_2t", psu:"rog_strix850", case:"rog_hyperion"`，无 `cpu/gpu/ram/ram2`）；保存退出后用最终 JAR 重启并加入同一世界。
- 验证边界：修复后的 3D 预览 GUI 未重新截图（测试窗口最后被最小化）；EJECT/CLEAR 的鼠标路径未实机逐项点击；未测多人同时打开、光影/大型整合包兼容性。把成品放进自己的游戏前建议备份存档。

## Git 与历史归档

- 已初始化 Git 仓库 `main` 并推送到私有仓库 [952313/Neon-Chassis-Ultra](https://github.com/952313/Neon-Chassis-Ultra)。`.gitignore` 排除 `others/`、`.build-libs/`、`build/`、`.work/` 与缓存；源码、工具、文档和 `dist/` JAR 纳入版本控制。
- 整理时原始 **2,501 个文件**的去向：**1,913 个 → `others/`（161,693,898 字节）**，**588 个原始文件保留为活动项目**；归档清单逐一 SHA-256 校验通过。整理期间只改了 `tools/build_assets.py`、`tools/grab3d_download.py`、`tools/grab3d_meta.py` 的素材路径；后续 1.6.0-Ultra 的功能改造见 CHANGELOG，不影响 `others/` 归档完整性。
- `others/source-release/` 的 1.5.0-Ultra 快照与 ZIP 是整理前原样备份；不要把它和当前根源码混改。`others/diagnostics` 的崩溃是 1.4.0 历史问题，原始日志可能含旧机器路径/账号信息，不要公开上传。
- 本轮临时搭建的 `.work/`（约 781 MiB 的隔离运行时、测试世界、自检工具与日志）已经清理，不再残留也不提交；主要验证证据已保存在 `docs/validation/1.6.0-Ultra/`。`.gitignore` 仍保留 `/.work/` 以忽略将来的本地草稿。
