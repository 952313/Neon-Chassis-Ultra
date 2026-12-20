# 霓虹机箱 1.3.0：装机交互、3D 手持、真实比例与新款 RTX

## 交付

- 成品：`dist/neonchassis-1.20.1-1.3.0.jar`
- 大小：1,429,994 字节
- SHA-256：`b7c335b4085314ed2894ef60a26684ca79c479e5b98f108219171ce7b25b72b0`
- 适用：Minecraft 1.20.1 / Fabric Loader >= 0.15.0 / Java >= 17 / Fabric API；无新增运行时模组依赖。

## 1. 手持机箱右键打开新版装机台

- 三个命名机箱物品 `rog_hyperion`、`rog_helios`、`rog_mesh` 和可放置的 `pc_case` 物品都接入了右键动作。主手持有时右键空气即由服务端打开 `AssemblyScreenHandler`。
- `pc_case` 仍继承 `BlockItem`：右键对着方块时先走 `useOnBlock` 正常放置；右键空气才打开装机台。旧版放置/破坏保留 NBT、掉落成品机箱的逻辑未改。
- 新版装机台是原创建模的 420×240 暗色霓虹界面：左侧 8 个配件舱位，上方大图标与原模型渲染预览，右下实时遥测，底部显示玩家完整的 36 格背包/快捷栏。
- 直接点击背包中的合法配件即可装入对应舱位；再次点击同一格取消；点击舱位可查看该配件的接口/功耗/NPU。`清空` 只清空所选部件，保留手持机箱。
- 界面实时显示：总估耗与电源额定功率、90% 电源余量线进度条、NPU 总 TOPS、主板/CPU 插槽匹配。
- 点击 `完成组装` 后服务器重新校验：手持机箱仍在原快捷栏、每个槽位物品类型正确且不能重复、插槽匹配、电源余量足够。成功后消耗手持机箱与各配件，输出带完整 NBT 的可放置 `pc_case`。
- 成品 NBT 包含各部件路径、`watts`、`npu` 以及 `case`（使用的是哪款命名机箱）。旧版缺少 `npu` 的机箱仍按 0 TOPS 读取。
- UI 参考了 TaCZ 改枪界面的“分类舱位 → 背包选件 → 实时数值反馈”信息架构，但所有布局代码与背景贴图 `textures/gui/assembly.png` 均为本项目原创生成，没有复制 TaCZ 素材或代码。

## 2. 配件在手中的 3D 渲染

- 全部 **45 个** `PartItem`（3 个命名机箱、5 主板、15 CPU、3 散热、3 内存、11 显卡、3 电源、2 SSD）已从 2D `item/generated` 贴图图标切换为原版 JSON `elements` 的立体模型；父模型为 `minecraft:block/block`，原版第一/第三人称变换会直接生效。
- 3D 模型由许可明确的 GLB 网格体素化并按部件配色生成，存于 `models/item/<id>.json`；3D 调色板贴图存于 `textures/item/<id>_3d.png`，因此会被物品图集正确加载。128×128 透明渲染仍保存在 `textures/item/<id>.png`，供新版装机台和文档预览使用。
- 45 个 3D 物品模型共 10,886 个面，最大 661 面（`rog_hyperion` 机箱）；比给每件物品使用原始数万三角面的 GLB 更适合逐个手持渲染。
- 预览：[`build/asset-previews/items3d-overview.png`](build/asset-previews/items3d-overview.png) 与成品目录 `dist/preview-items3d.png`。

### 显卡风扇转动：未实现真正机械动画

当前显卡在手中是**静态 3D 体素模型**；没有实现真正的逐帧旋转转子。原版 JSON 不能旋转子网格，要真正让显卡三风扇转动需要额外的客户端动态物品渲染器（Fabric `BuiltinItemRendererRegistry.DynamicItemRenderer`）或方块实体渲染器，并对风扇材质/转子单独建模、逐帧提交矩阵变换。本次评估后没有加入半成品式的闪灯贴图来冒充旋转，因此此项仍是后续工作；既有的以及新增的所有显卡均同样为静态 3D 手持。

## 3. 家具按现实比例放置

- 21 个 Grab3D 家具/家电模型使用来源元数据的现实尺寸，统一以 **16 模型单位 ≈ 1 米、1 方块 ≈ 1 米** 映射（不再把每件最大边都放大到 15 单位填满一个方块）。
- 模型在世界中的近似尺寸（X 宽 × Y 高 × Z 深，单位：Minecraft 像素/模型单位，除以 16 即米）：

| 物品 | 重新生成后的世界尺寸 | 约合现实尺寸 |
| --- | --- | --- |
| 沙发 `sofa` | 33.60 × 12.00 × 14.40 | 2.10 × 0.75 × 0.90 m |
| 双人床 `bed` | 29.41 × 18.38 × 34.32 | 1.84 × 1.15 × 2.15 m |
| 冰箱 `fridge` | 9.60 × 24.00 × 11.20 | 0.60 × 1.50 × 0.70 m |
| 旧衣柜 `wardrobe` | 20.05 × 33.02 × 11.79 | 1.25 × 2.06 × 0.74 m |
| 餐桌 `dining_table` | 25.77 × 12.02 × 14.60 | 1.61 × 0.75 × 0.91 m |
| 书柜 `bookshelf` | 13.37 × 28.80 × 5.14 | 0.84 × 1.80 × 0.32 m |
| 微波炉 `microwave` | 7.37 × 4.25 × 6.24 | 0.46 × 0.27 × 0.39 m |
| 洗衣机 `washer` | 9.52 × 13.60 × 10.43 | 0.60 × 0.85 × 0.65 m |
| 咖啡机 `coffee_machine` | 3.91 × 5.52 × 6.43 | 0.24 × 0.34 × 0.40 m |
| 电竞桌 `gaming_desk` | 25.60 × 12.00 × 12.80 | 1.60 × 0.75 × 0.80 m，保持两格占地 |

- 完整 23 个方块的尺寸、体素栅格、面数在 `build/asset-generation-report.json` 的 `world_size_units` / `world_origin_y`。
- 高衣柜高度为 33.02 单位，超过原版 `elements` 的 Y 上限 32；实际采用 `origin_y = -1.023`，底部轻微沉入地面 1.02 单位，顶部到 32，保持宽深比例。地毯等超薄件受体素最小一像素影响，渲染厚度约 1.23 单位（远厚于现实的 1.2 cm），属于体素近似误差。
- **碰撞与占地限制**：本次按需求只调整放置后的外观比例，原 Java 方块碰撞箱仍是原来的单个完整方块。宽于 16 单位的沙发、床、餐桌、电视、书柜等会视觉上伸入相邻方块，仍只有原方块位置有碰撞/挖掘判定。真正多格家具需要另做多方块状态、掉落、朝向与碰撞，本次未展开。
- `plant` 的 KayKit 仙人掌没有米制现实尺寸，继续归一化；`pc_case` 为让机箱继续适配单格，也保留归一化尺度。

## 4. 机箱放置与性能

- `pc_case` 继续是可放置方块并有 `PcCaseBlockEntity`；右键地面仍正常放置，右键空气打开装机台，已组装 NBT 原样保留。
- 放置机箱体素分辨率由 28 降为 22，重新优化调色板后静态模型从 **3,152 面降至 1,811 面**，减少约 **42.6%**；不再以原先高密度网格渲染主机外壳。
- 机箱仍是静态烘焙到区块的原版 JSON，不增加逐帧方块实体渲染器；这是目前较稳的性能取舍。

## 5. NVIDIA 当前桌面 RTX 50 系与 RTX PRO 6000

范围为 **NVIDIA 当前公开的桌面 GeForce RTX 50 型号**（不包含笔记本移动版、中国特供 D 后缀或传闻/取消的 SUPER）。RTX 5060 Ti 的两个显存版本分别建物品。

| 模组物品 ID | 型号 | 功耗字段（W，显卡总功耗口径） | 状态 |
| --- | --- | ---: | --- |
| `nvidia_5090` | GeForce RTX 5090 | 575 | 已有 |
| `nvidia_5080` | GeForce RTX 5080 | 360 | 新增 |
| `nvidia_5070_ti` | GeForce RTX 5070 Ti | 300 | 新增 |
| `nvidia_5070` | GeForce RTX 5070 | 250 | 新增 |
| `nvidia_5060_ti_16g` | GeForce RTX 5060 Ti 16GB | 180 | 新增 |
| `nvidia_5060_ti_8g` | GeForce RTX 5060 Ti 8GB | 180 | 新增 |
| `nvidia_5060` | GeForce RTX 5060 | 145 | 新增 |
| `nvidia_5050` | GeForce RTX 5050 | 130 | 新增 |
| `nvidia_rtx_pro_6000` | NVIDIA RTX PRO 6000 Blackwell Workstation Edition | 600 | 新增 |

所有显卡均为 `PartType.GPU`、NPU=0、可装入任意现有主板的 GPU 槽、参与 40W 基础功耗 + 各配件功耗 ≤ PSU 额定×90% 的现有规则，并一样拥有独立配色图标、3D 手持模型和新版装机台选件功能。现有 `nvidia_4080s` 和 `amd_7900xtx` 保留，因此 GPU 总数 11。

官方参考：

- [NVIDIA GeForce RTX 50 Series](https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/) 与 [GPU 规格比较](https://www.nvidia.com/en-us/geforce/graphics-cards/compare/)：列出 5080、5070 Ti、5070、5060 Ti、5060、5050；显卡总功耗 575/360/300/250/180/145/130W。
- [NVIDIA RTX PRO 6000 Blackwell Workstation Edition](https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-6000/)：96GB GDDR7 ECC、600W、双槽工作站显卡。

## 验证记录

```text
VALIDATION_OK
  block models: 24 files (23 logical blocks)
  voxel elements: 32922, faces: 32922, max per model: 2031
  blockstate files: 23
  128x128 rendered inventory icons: 68
  3D vanilla hand models: 45 (max 661 faces)
  original console background: (420, 240)
  256x256 mip-safe voxel palette textures: 23
  os_modifier left untouched (16x16 placeholder)
```

- `tools/verify_npu.py`：45 个 `PartItem` 中的 CPU、GPU、NPU、功耗表与源码断言、右键交互源码断言、JAR 中 23 个已重映射运行时类与工具提示字节码检查均通过。
- 最终 JAR 在隔离的 Minecraft 1.20.1 / Fabric Loader 0.20.1 / Java 17.0.21.1 客户端实际启动，日志包含 `- neonchassis 1.3.0`，完成资源重载并到达 `Sound engine started`；无入口异常、无缺失模型、无 `Missing textures in model`、无类加载错误。最终日志：`build/runtime-smoke-console-v1.3.0.log`。
- 首次启动验证曾发现 3D 物品调色板放在 `textures/item3d` 不会被物品图集收集；已修正为 `textures/item/<id>_3d.png` 并重新打包/启动，最终日志无缺失贴图。
- **未自动完成**的交互实测：进入存档手动右键、点击 UI 按钮完成一次组装、实际观察第一/第三人称手中模型和背包图标、逐项核验放置后的成品机箱外观。这些由编译/字节码/资源/启动校验支持，但仍建议进游戏人工试装一次。
- **明确未实现**：真正的 GPU 风扇机械旋转；家具多格碰撞/多格结构；机箱基于所选命名型号的外观切换（NBT 记录 `case`，放置方块目前仍共用同一台优化后的机箱外观）。
