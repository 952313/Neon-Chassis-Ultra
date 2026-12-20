# Neon Chassis Ultra · 工作区指南

这是 Minecraft **1.20.1 / Fabric** 模组 **Neon Chassis Ultra（霓虹机箱）1.5.0-Ultra** 的工作区。本目录现在就是活动项目根目录：原 `neonchassis-work/` 中修 Bug 所需的源码、资源、工具和当前成品已提升到这里；不需要的历史资料、重复副本、缓存和旧版本已完整归档到 `others/`。

本次整理日期：2026-12-20。**只调整了目录、归档文件并新增说明；没有修改模组逻辑、模型、贴图、翻译、许可证或已验证的成品 JAR。** 唯一的内容改动是让 3 个资源脚本继续指向归档后的研究素材目录，详见下文。

## 项目速览

| 项目 | 值 |
| --- | --- |
| 模组 | Neon Chassis Ultra，版本 `1.5.0-Ultra`，mod id `neonchassis` |
| 平台 | Minecraft 1.20.1、Fabric、Java 17+（构建用 JDK 21 编译到 `--release 17`） |
| 入口 | 主端 `dev.neonchassis.NeonChassis`；客户端 `dev.neonchassis.client.NeonClient` |
| 当前成品 | [neonchassis-1.20.1-1.5.0-Ultra.jar](dist/neonchassis-1.20.1-1.5.0-Ultra.jar)（1,530,053 字节） |
| 成品 SHA-256 | `c35c5d7cf0f565a2c81d5150829481f8924e0205182328dfd375d81f98162058`，与发布记录一致 |
| 许可证 | 原创代码/美术为 MIT；第三方素材许可见 [THIRD_PARTY_LICENSES](THIRD_PARTY_LICENSES/) 与 [docs/ASSET_SOURCES.md](docs/ASSET_SOURCES.md) |

先读 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)：里面有源码文件地图、组装数据流、NBT 约定、构建/校验工具说明，以及按 Bug 类型查找入口的索引。

## 目录结构

```text
D:\MinecraftMod20261220\
├─ README.md                     本指南（整理后新增）
├─ docs\                         项目文档与后续维护说明
│  ├─ ARCHITECTURE.md            架构、数据流、修 Bug 入口（整理后新增）
│  ├─ CHANGELOG_1.3.0.md         历史版本的改动与验证记录（只读历史，不再改）
│  ├─ CHANGELOG_1.4.0.md
│  ├─ CHANGELOG_1.4.1.md
│  ├─ CHANGELOG_1.5.0-Ultra.md   当前版本的变动、边界与验证
│  ├─ CPU_NPU.md                 CPU / NPU 数值说明
│  ├─ ASSET_SOURCES.md           第三方素材来源与署名
│  └─ OPEN_SOURCE_README.md      原开源发布说明的快照（其中 release/ 等为旧布局）
├─ src\main\java\dev\neonchassis\ 14 个 Java 源文件（入口、注册、逻辑、方块、物品、客户端 UI）
├─ src\main\resources\            fabric.mod.json、语言、模型、贴图、数据表、资产署名
├─ tools\                        打包、资源生成、静态校验、客户端冒烟测试脚本
│  └─ vendor\                    资源生成用的第三方 Python 库（trimesh 等）
├─ THIRD_PARTY_LICENSES\         第三方许可证原文/摘要
├─ build.gradle                  标准 Fabric Loom 1.6.12 构建配置
├─ gradle.properties             版本、映射与依赖坐标
├─ settings.gradle               Gradle 仓库与项目名
├─ LICENSE                       MIT 许可证（本项目原创部分）
├─ dist\                         仅保留当前已验证成品 JAR
├─ build\                        仅保留当前打包/重映射仍直接使用的少量产物（见下）
├─ .build-libs\                  离线编译/重映射用的库、映射和依赖缓存（保留，勿当垃圾删）
└─ others\                       所有非必需文件的备份归档
   ├─ README.md                  归档说明、来源→位置对照、恢复/校验方法
   ├─ MANIFEST.tsv               1,913 个归档文件的 SHA-256 / 大小 / 原路径 / 现路径
   ├─ source-release\            开源发布包解压副本 + 原始 ZIP（与当时工作副本内容一致）
   ├─ research\model-research\   原始 3D 素材研究资料（仅重新生成美术资源时需要）
   ├─ diagnostics\               12 月 20 日崩溃/启动日志与旧诊断脚手架
   ├─ release-history\           旧版本 JAR、旧备份、旧预览图
   ├─ runtime\                   隔离运行测试的游戏目录、运行库副本与日志
   ├─ build-history\             旧构建日志、旧 class 产物、资源预览、Python 字节码缓存
   └─ empty-leftovers\           空 `.tmp` 与空的根级 `tools` 目录壳
```

### 为什么 `build/` 和 `.build-libs/` 没全部归档

当前版本同时保留两套构建线索：

- `build.gradle` 是标准的 Fabric Loom 配置，但目录里没有 Gradle Wrapper，当前环境 PATH 中也没有 `gradle`，所以本次没有运行 Gradle 构建。
- 朋友发布 1.5.0-Ultra 用的是自定义流程：`javac --release 17` → TinyRemapper（intermediary）→ `tools/package_jar.py`。这个流程目前没有一条完整的脚本入口，`tools/package_jar.py` 会直接读取下面两项，因此它们被保留：
  - `build/libs/neonchassis-1.0.1.jar`：打包脚本用作基线 JAR（只借它的清单与基础结构）；
  - `build/classes/neonchassis-1.5.0-Ultra-intermediary.jar`：1.5.0-Ultra 已编译并重映射的 24 个 class。
  - 同时保留 `build/classes/neonchassis-1.5.0-Ultra-named.jar` 与 `build/classes/java/main-1.5.0-Ultra/`，供后续重新编译/重映射时参考。
- `.build-libs/` 是离线编译与重映射所需的依赖/映射缓存（约 38 MB），不是运行期内容。是否迁移到正式依赖管理可以等修 Bug 流程稳定后再决定。

**归档区 `others/` 不参与运行和打包。** 需要重新生成美术资源时，3 个脚本现在直接指向 `others/research/model-research`（见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)）。如果以后搬走 `others/`，请同步调整这些路径。

## 整理结果

- 整理前有 **2,501 个原始文件（212,674,700 字节）**；逐文件 SHA-256 扫描后只做同一工作区内的移动。最终：**1,913 个文件进入 `others/`（161,693,898 字节）**，**588 个原始文件保留为活动项目**（含 3 个仅改路径的资源脚本），全部原始文件有着落，无丢失、无内容变化。
- `others/MANIFEST.tsv` 对每个归档文件记录归档时 SHA-256、字节数、原路径、现路径；整理后重新校验 **1,913/1,913 通过**。
- 移除了 `tools/` 及其 vendored trimesh 中上一环境留下的 Python 字节码缓存（`.pyc`，共 111 个文件），保留全部第三方源码与许可证。
- 原来难以分辨的两个 `neonchassis` 目录已合并为一个活动源码树：`neonchassis-1.5.0-Ultra-open-source` 是 `neonchassis-work` 的发布快照（当时 315 个 `src` 文件逐一哈希相同），现整体留在 `others/source-release/`；其 ZIP 解压内容与解压目录 605 个文件完全一致。`neonchassis-work/src` 与发布包源码相同，后续只维护根目录的 `src/`，不要再同时改两份。
- `model-research`、崩溃日志、旧 `mod-diagnosis` 脚手架、旧版本与测试运行时不属于源代码或运行依赖，已全部移入 `others/`。

详细的归档分类、数量与恢复方法见 [others/README.md](others/README.md)。

## 整理后已运行的检查

```powershell
python tools\validate_assets.py
# exit 0：VALIDATION_OK；23 个方块模型、32,856 个元素、73 个 128×128 图标、50 个 3D 手持模型

python tools\verify_npu.py
# exit 0：NPU_AND_CPU_VERIFY_OK；CPU/GPU/NPU 表、可选 RAM2、结果包与成品 JAR 字节码断言
```

此外已核对：当前 [dist 成品 JAR](dist/neonchassis-1.20.1-1.5.0-Ultra.jar) SHA-256 与发布文档/发布包一致；活动 `src/` 与整理前快照哈希一致。**本次整理没有启动 Minecraft，也没有重新打包覆盖已验证成品**；原发布记录中的实际客户端启动验证属于 1.5.0-Ultra 的历史证据，归档在 `others/build-history/build/`。

## 开始修 Bug 前需要知道的环境现状

- 已初始化本地 Git 仓库（`main` 分支）并推送到私有 GitHub 仓库 [952313/Neon-Chassis-Ultra](https://github.com/952313/Neon-Chassis-Ultra)。`.gitignore` 不提交 `others/`、`.build-libs/`、`build/`、`runtime-test/`、`logs/` 等本地备份或产物；源码、工具、文档与 `dist/` 中已验证的当前 JAR 纳入版本控制。初始基线之后的改动请从新分支开始，并保留 `others/source-release/` 作为整理前快照。
- 当前机器能找到 Java 21（`javac`/`java`），默认 Python 3.11；资源校验需要的 Pillow 在随环境的 Python 运行时可用。没有发现 Gradle 可执行文件，项目也没有 `gradlew`。
- [tools/runtime_smoke_test.py](tools/runtime_smoke_test.py) 与 [tools/extract_compile_deps.py](tools/extract_compile_deps.py) 里**硬编码了朋友旧机器的路径** `C:\Users\19901\...`，本机不存在这些目录；本次未改这两个脚本，它们的用途是隔离客户端冒烟测试与旧依赖提取，需要适配真实游戏目录后才能运行。
- 归档里 `diagnostics` 的崩溃报告是 **neonchassis 1.4.0** 的创造栏重复条目崩溃，1.4.1/1.5.0 已改动相关注册与创造栏拆分；这些旧日志不能直接当作当前 Ultra 的 Bug 复现证据。原始日志可能包含本机路径/账号信息，不要公开上传。
- 真正修改代码、模型或版本号后，应按 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) 的构建/验证说明重新生成产物，并更新新的变更记录；历史 CHANGELOG 不应回写。
