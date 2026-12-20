# Neon Chassis Ultra · 1.5.0-Ultra

面向 Minecraft **1.20.1 / Fabric** 的开源电脑装机与家具模组。本仓库是 1.4.1 的修复分支：新增组装台旋转 3D 预览，修复单条内存无法完成组装、失败原因不可见的问题，并保留 1.4.1 的创造栏/家具边界修复。

## 直接使用

- 游戏：Minecraft 1.20.1，Java 17+，Fabric Loader 0.15.0+，Fabric API。
- 将 `release/neonchassis-1.20.1-1.5.0-Ultra.jar` 放入 `.minecraft/mods`。
- 不要同时启用其他 `neonchassis` 版本，同一 mod id 重复会冲突。
- 发布 JAR SHA-256：`c35c5d7cf0f565a2c81d5150829481f8924e0205182328dfd375d81f98162058`。
- 建议先备份存档并在测试世界确认。会改变旧命名机箱的物品注册类型，1.4 起的存档请先备份。

## 操作

1. 在创造模式“霓虹机箱 · 机箱”标签获得机箱，或从“霓虹机箱”标签获得通用 `pc_case` 与配件。
2. 主手拿任意机箱，**面对组装台右键**打开装机台。空手右键只提示；直接右键地面会放置空机箱而不是打开 UI。
3. 在左侧九个舱位中查看需求，点击下方 36 格背包里的兼容配件：主板、CPU、散热、至少一条内存（第二条 RAM2 可选）、GPU、存储、电源。选件依据物品真实类型，不从创造物品栏直接拖入 UI。
4. 右上角展示所持机箱的旋转 3D 模型和已装计数，中央遥测显示耗电、电源、NPU、插槽是否匹配。
5. 点击右下角“完成组装”：服务端验证后消耗机箱与所选配件，把带 NBT 的成品放回玩家背包；成功会关闭界面并在聊天栏给出功耗/NPU，失败留在界面顶部显示红色原因。
6. 成品机箱可以放置/破坏取回，鼠标悬停会显示实际配置；所有设备可用原版铁砧重命名。设备内容不因重命名而改变。

## 当前内容

- 家具/家电/显示器等23个放置方块；家具视觉按统一现实相对比例并限制在自身单格内。
- 8个命名机箱 + 通用 pc_case，全部为同一可放置、可组装、可保留 NBT 的 PcCaseItem。
- 11款GPU：8款 RTX 50系桌面型号 + RTX PRO 6000 Blackwell + RTX 4080 SUPER、Radeon RX 7900 XTX。
- 15款CPU、5款主板、内存、风冷/水冷、3款电源、2款NVMe等，共50个带原版元素几何的3D手持物品模型和73个128×128图标。
- 双内存槽（第二槽可选）、实时遥测、成品配置提示、创造标签、组装台入口限制等。

## 明确限制

- 放置后的机箱内部没有按实际已安装部件逐件动态渲染；所有成品仍共用同一静态放置模型，配置显示在悬停提示。
- 显卡扇叶没有机械旋转动画；本轮3D预览是所选机箱的旋转展示，不是逐组件拼装模拟。
- 组装电脑与相邻显示器之间的自动导线仍未实现。
- 家具是多格视觉比例的统一单格方块，碰撞仍为单格；电竞桌不再生成两个方块。

## 源码结构

```text
src/main/java/dev/neonchassis/           Java源文件（23个旧类 + AssemblyLogic.Result，共24个运行时class）
src/main/resources/                     fabric.mod.json、lang、模型、贴图、资产署名
tools/                                  资源生成、校验、重映射后打包、隔离客户端测试脚本
THIRD_PARTY_LICENSES/                   第三方许可全文/摘要
release/                                可直接安装的已验证 JAR
docs/                                   各版本变更说明、资产来源与CPU/NPU表
LICENSE                                 MIT（本项目原创代码与原创美术）
```

本发布使用自定义工具链编译（JDK21 javac `--release 17` → TinyRemapper intermediary → tools/package_jar.py）。也保留了 `build.gradle`/`gradle.properties` 的标准 Fabric Loom 配置，方便开源社区用 Gradle 构建。`tools/build_assets.py` 重新生成体素资源需要另行下载公开授权的 GLB 源模型（清单与 URL 见 docs/ASSET_SOURCES.md）；下载的第三方模型本体不包含在本源码发布中。已烘焙生成的模组资源随源码与 JAR 提供。

## 许可证

- 本项目原创 Java 代码、GUI背景、编排/文档：**MIT**，见 `LICENSE`。
- Grab3D 模型：CC0；KayKit：CC0；Vinish.dev 模型：CC-BY-4.0，来源署名见 `src/main/resources/assets/neonchassis/ASSET_CREDITS.txt` 与 `docs/ASSET_SOURCES.md`。
- 第三方素材的许可全文与来源摘要保存在 `THIRD_PARTY_LICENSES/`。MIT 不覆盖第三方素材，复制或分发时请保留本目录署名。
- 名称/型号仅用于兼容性描述；本项目不隶属于 NVIDIA、AMD、Intel、ASUS、MSI、Corsair、Lian Li、Fractal、NZXT 或 Cooler Master，也不包含其原厂 CAD。

## 验证

`docs/CHANGELOG_1.5.0-Ultra.md` 记录了本版修复、边界、最终哈希和实际隔离启动结果。源码副本内的 `VALIDATION.txt` 给出校验/运行证据以及环境限制。
