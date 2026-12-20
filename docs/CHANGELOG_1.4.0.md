# 霓虹机箱 1.4.0

## 交付

- `dist/neonchassis-1.20.1-1.4.0.jar`，1,525,640 字节。
- SHA-256：`b6fa4a3e5194469b865e0c733b4a1c038913e74c3d44ed5059f2779a1cb43f10`。
- 本版是对 1.3.0 的交互/资产修正版；以下明确区分已实现与未实现，不能把后者当作完成。

## 本次已完成

### 必须用组装台组装

- 取消了“手持机箱右键空气直接开 UI”的 1.3.0 行为。
- 现在主手必须拿着一个机箱物品，**面对组装台方块右键**才会打开装机台；未拿机箱右键只会收到提示。
- 客户端只能通过 `AssemblyBenchBlock.onUse` → `AssemblyOpener.open` 打开 `AssemblyScreenHandler`；完成按钮仍由服务端校验当前屏幕处理器、手持槽位、部件类型/去重、插槽及电源，校验成功才消耗物品并给成品。
- 手持机箱对地面右键仍是正常 `BlockItem.useOnBlock`：直接放置空机箱，不会打开 UI。

### 所有机箱都是完整可放置物品

- 3 个原有命名机箱 `rog_hyperion`、`rog_helios`、`rog_mesh` 全部从单纯 `PartItem` 改为 `PcCaseItem extends BlockItem`，和通用 `pc_case` 使用同一套完整注册。
- 新增 5 款命名机箱，总计 **8 个命名机箱 + 1 个通用 pc_case**：
  - `corsair_4000d` 海盗船 4000D Airflow
  - `lian_li_o11d` 联力 O11 Dynamic
  - `fractal_north` 分形工艺 North
  - `nzxt_h5_flow` NZXT H5 Flow
  - `cooler_master_nr200p` 酷冷至尊 NR200P
- 全部 9 个机箱物品都是同一个 `PcCaseItem` 类：可右键地面放置空壳、可在组装台作机箱、可被组装消耗、成品保留原机箱物品类型、可再次放置、破坏或选取时恢复为对应机箱物品及 NBT。
- 命名机箱是独立物品 ID；空壳/成品共用一个 `pc_case` 方块及方块实体，放置需要把所选机箱型号记入 `case` NBT。
- 美术是通用许可示意图配不同配色，不代表对应厂商的精确 CAD 开模。

### 成品配置提示、铁砧命名

- `PcCaseItem.appendTooltip` 读取机箱 NBT：显示 `NPU: X TOPS`、整机功耗；已组装时逐项显示 Case/Board/CPU/Cooler/RAM/RAM2/GPU/Storage/PSU 所安装的具体物品名称；空机箱显示“空机箱 · 在组装台旁组装”。
- 所有机箱、配件均为标准物品堆叠，NBT `display.Name` 可承受原版铁砧重命名；重命名不改变物品 ID 或组装识别。成品配置提示仍会保留。
- 没有单独重写铁砧逻辑；原版铁砧本来就允许给任意物品重命名。

### 两个内存槽，第二槽可选

- `PartType` 新增 `RAM2`。机型台现在有 9 个舱位，其中两个独立内存槽 `RAM` 与 `RAM2`。
- 点击背包中的 DDR5 会先填第一槽，再点另一条可填第二槽；再次点击已选槽位取消。
- 服务端允许 `RAM2` 使用 `PartType.RAM` 物品。第一槽仍必须有内存；第二槽可留空仍能成功组装。
- 两条内存均写入 NBT：`ram`、`ram2`，配置提示会分别显示；耗电分别相加；旧版只有 `ram` 的成品兼容。

### 配件按同一现实尺度缩放

- 所有硬件 3D 手持模型现在以统一 **48 模型单位/米**缩放，不再把 CPU、显卡、机箱都单独放大到同样大小。
- 例：RTX 5090 长边约 **15.70 单位**（真实 309 mm），ROG Z890 主板宽约 **14.64 单位**（305 mm），Ryzen/Ultra CPU 约 **4.19 单位**（87 mm 封装），内存条约 **6.38 单位**（133 mm），RTX 电源约 **13.26 单位**（276 mm），ROG Hyperion 机箱高约 **22.56 单位**（470 mm）。
- 因此 3D 手持外观现在能直接体现 CPU 小、显卡长、主板扁平、机箱高的相对比例；它们仍是同源模型转换的立方体素风格近似，不是 1:1 的原厂 CAD 外壳。
- 3D 物品模型数为 **50**（9 个机箱物品 + 41 个其余配件），最大 688 面；所有图标仍为 128×128 高分辨率渲染，共 73 个（23 个方块物品 + 50 个硬件）。

## 本次仍未实现（重要）

1. **在机箱内部按真实已装部件动态展示不同外观：未实现。** `pc_case` 已停止为静态空壳数据丢失模型，但视觉上所有成品仍共用同一台优化后的 `block/pc_case` 模型；NBT 会记录配置，但不能在放置后的玻璃侧面逐件显示你实际安装的 GPU/水冷/内存/主板，也不会随不同配件改变内部颜色/灯光。这个需要逐方块实体的动态几何渲染，当前没有加入。
2. **显卡风扇旋转：未实现。** 手中以及放置机箱内均无旋转扇叶动画；显卡是静态 3D 体素物品模型，方块 `pc_case` 是静态烘焙模型。没有用假闪灯冒充机械旋转。
3. **机箱与旁邻显示器自动导线：未实现。** 未添加连接状态属性或中间线缆渲染；现有 `WireLinker` 的旧红石线逻辑仍是 1.3 及以前版本，不是本次要求的 1 格自动视觉导线。
4. 家具的物理碰撞/多格占地仍未改（仍是单格完整碰撞，只是视觉比例真实化）；机箱内部部件展示和真实导线是下一步最大工作项。

## 验证

```text
VALIDATION_OK
  block models: 24 files (23 logical blocks)
  voxel elements: 32922, faces: 32922, max per model: 2031
  blockstate files: 23
  128x128 rendered inventory icons: 73
  3D vanilla hand models: 50 (max 688 faces)
  original console background: (420, 240)
  256x256 mip-safe voxel palette textures: 23
  os_modifier left untouched (16x16 placeholder)
```

- `tools/verify_npu.py`：45 个旧配件规模变为 **42 个非机箱 PartItem + 8 个命名 PcCaseItem**；CPU/GPU 数据、NPU默认0、全机箱同类型、只能从组装台打开、输出原机箱物品、双内存槽和提示源码断言通过。JAR 23 个重映射运行时类无命名空间错误。
- 隔离客户端 Minecraft 1.20.1 / Fabric Loader 0.20.1 / Java 17 实际启动成功，含 `- neonchassis 1.4.0`，完成资源重载到 `Sound engine started`，无缺失模型/贴图、无入口异常。最终日志：`build/runtime-smoke-console-v1.4.0.log`。
- 未实际进入存档手动完成组装、铁砧命名或放置成品机箱；也未对未实现的机箱内部动画/导线作虚假验证。升级前建议备份存档，旧 1.3.0 命名机箱物品注册类型发生变化，旧成品 NBT 仍可被通用 `pc_case` 读取，但旧世界里的命名机箱堆叠可能不适合继续沿用，建议测试世界先验证。
