# 霓虹机箱 1.4.1：创造栏崩溃与放置后地板虚空修复

## 交付

- `dist/neonchassis-1.20.1-1.4.1.jar`，1,526,371 字节。
- SHA-256：`26160da63427644199788e7f8b6a8868dd5b5c91ab9ab6350e7ebf56727e656e`。
- 面向 1.4.0 用户；1.4.1 是缺陷修复版，没有撤回 1.4.0 已实现的组装台限定、双 RAM 槽、配置提示和可放置命名机箱。

## 1. 修复打开创造物品栏崩溃

### 根因

1.4.0 将 8 个命名机箱改成共用 `pc_case` 方块的 `PcCaseItem`，但主创造标签同时添加通用 `pc_case`、其他物品和命名机箱。原版 `ItemGroup.EntriesImpl` 的 `ItemStackSet` 在添加到最后一项 `cooler_master_nr200p` 时判定重复并抛出：

```text
IllegalStateException: Accidentally adding the same item stack twice [...] to a Creative Mode Tab
```

### 修复

- 主标签只保留通用 `pc_case`、家具和普通配件。
- 新增独立创造标签 `neonchassis:cases`，中文名“霓虹机箱 · 机箱”，专门列 8 个命名机箱。命名机箱不再和主标签中的共享方块 `BlockItem` 同批注册。
- `PcCaseItem.getTranslationKey()` 重写为 `item.neonchassis.<caseId>`，8 款机箱各自显示自己的本地化名称，不再全部借用“机箱”。
- 增加仅供隔离测试的 JVM 属性 `-Dneonchassis.verifyCreative=true`：客户端首个 tick 真正调用两个 `ItemGroup.updateEntries(...)`。1.4.1 最终成品构建出主标签 **66** 条、机箱标签 **8** 条，无异常；1.4.0 代码在相同测试下可稳定复现原崩溃。此前只测到主菜单/声音启动，无法发现延迟到打开创造栏才执行的 entries 回调，现已补上。

## 2. 修复放置模组物品后地板异常/虚空观感

### 根因与修复策略

- 1.3/1.4 为追求“1 方块≈1 米”，将 Grab3D 家具直接按16单位/米烘焙，生成大量超出自身格子 `[0,16]` 的几何：沙发宽约33.6、床深34.3、电视宽24、衣柜底部坐标约-1.02；旧电竞桌 head 分片偏移达到 `-12.8`，超出一格并向相邻位置延伸。原版 JSON 虽允许扩展坐标范围，但超界部分会越过当前方块/区块网格的本地空间，与其他优化渲染器组合时会出现地板被覆盖、撕裂或像虚空一样的观感。这类资源 1.4.0 仍沿用。
- 1.4.1 将全部 Grab3D 普通家具统一为 **7.2 模型单位/米**：保持不同家具之间的现实相对大小，同时最宽的真实物件（双人床约2.145m）仍小于一格16单位。每个模型按其实际包围盒居中在 `[0,16]`，底部Y从0起。
- 电竞桌不再拆成 foot/head 两个放置块：改为单个自包含方块、单个 `block/gaming_desk.json` 模型。删除了旧的 `gaming_desk_foot.json`、`gaming_desk_head.json` 及引用它们的 blockstate 映射。Java 端保留旧 `PART` 属性只为兼容已保存世界里的旧状态；新放置只产生一个 FOOT 桌面，不额外生成另一半，移除时也只清理遗留的 HEAD，不会误删旁边的独立桌子。
- `tools/validate_assets.py` 现在严格断言 **每个已放置方块模型的每个 element 坐标都在0..16内**，不再只检查原版宽松的 -16..32。最终23个方块模型、32,856个元素全部通过，最小坐标0、最大16。

### 修复后的现实相对尺寸（模型单位，16单位=一米）

| 家具 | 宽×高×深 | 约合现实比例 |
| --- | --- | --- |
| 沙发 | 15.12×5.40×6.48 | 2.10×0.75×0.90m，统一缩尺 |
| 双人床 | 13.24×8.27×15.44 | 1.84×1.15×2.15m，统一缩尺 |
| 冰箱 | 4.32×10.80×5.04 | 0.60×1.50×0.70m，统一缩尺 |
| 衣柜 | 9.02×14.86×5.31 | 1.25×2.06×0.74m，不再有负Y |
| 餐桌 | 11.60×5.41×6.57 | 1.61×0.75×0.91m |
| 微波炉 | 3.32×1.91×2.81 | 0.46×0.27×0.39m |
| 电竞桌 | 11.52×5.40×5.76 | 1.60×0.75×0.80m，单格自包含 |

统一缩至7.2单位/米是为了所有单格模型不再越界；硬件手持模型仍保持上一轮统一48单位/米的相互比例。机箱与仙人掌保持原有归一化单格。

## 验证

```text
VALIDATION_OK
  block models: 23 files (23 logical blocks)
  voxel elements: 32856, faces: 32856, max per model: 2031
  blockstate files: 23
  128x128 rendered inventory icons: 73
  3D vanilla hand models: 50 (max 688 faces)
  original console background: (420, 240)
  256x256 mip-safe voxel palette textures: 23
  os_modifier left untouched (16x16 placeholder)
```

- `tools/verify_npu.py` exit 0（45个硬件相关物品结构、42普通PartItem + 8命名机箱、CPU/GPU/NPU、组装台入口、双RAM、提示源码/字节码）。
- 最终 JAR 实际隔离启动 Minecraft1.20.1/Fabric Loader0.20.1/Java17；日志出现 `neonchassis 1.4.1`、`NEONCHASSIS_CREATIVE_VERIFY main=66`、`cases=8`、`Sound engine started`；无重复条目异常、缺失模型/贴图或入口错误。日志 `build/runtime-smoke-console-v1.4.1.log`。
- 声明限制：未实际进入一个存档逐件放置后人工观察地板；坐标越界是静态确定的资源缺陷并已从结构上消除，创造栏崩溃已在真实客户端tick路径复现并验证修复。1.4.0遗留的机箱内部动态外观、扇叶旋转、自动导线仍未实现，不属于本次缺陷修复范围。旧版本已放置的家具会自动使用新模型；旧电竞桌可能留下历史HEAD半块，新代码不会生成新的双块桌。
