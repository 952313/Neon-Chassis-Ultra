# Neon Chassis Ultra 1.5.0-Ultra

## 交付与开源命名

- 成品：`dist/neonchassis-1.20.1-1.5.0-Ultra.jar`，1,530,053 字节。
- SHA-256：`c35c5d7cf0f565a2c81d5150829481f8924e0205182328dfd375d81f98162058`。
- 模组显示名改为 **Neon Chassis Ultra**，版本号 `1.5.0-Ultra`，mod id 仍为 `neonchassis`，是 1.4.1 的修复增强分支。原 1.4.1 成品仍保存在 dist/backups，不被修改。
- 原始代码以 **MIT License** 开源；许可证同时写入 JAR `LICENSE` 和 `fabric.mod.json`。第三方模型许可与署名保留在 `THIRD_PARTY_LICENSES/`、`ASSET_SOURCES.md` 和 JAR 内 `ASSET_CREDITS.txt`；MIT 不覆盖第三方素材。
- 公开源码副本与源码压缩包位于工作区 `neonchassis-1.5.0-Ultra-open-source/`（详见其 README.md）。

## 修复“完成组装”点击无反应

### 真正原因

1.4.0/1.4.1 的 UI 有 `RAM` 和可选的 `RAM2` 两个内存槽。只安装一条内存是最常见的合法配置；UI 会把 `RAM2` 发送为 `-1`，但服务端 `AssemblyLogic.assemble` 对所有非机箱槽统一执行：

```java
if (index < 0 || ...) return Text.literal("请为每个槽选择不同的物品");
```

因此单内存配置被服务端拒绝，永远不进入消耗/输出流程。之前又只用 `player.sendMessage(result, true)` 把错误写进动作栏；它被打开的 GUI 挡住，所以玩家看到的就是“点完成组装没反应”。两个内存都装满时不会触发该分支。

### 修复

- `AssemblyLogic`：非强制槽 `RAM2` 的 `-1` 明确跳过；第一槽至少一条内存仍是必要条件。两条内存都装也仍然支持。
- 引入 `AssemblyLogic.Result(success, message)`，不再用文本推测成功/失败。
- 服务端把 `success + message` 通过新 S2C 包 `neonchassis:assembly_result` 发回客户端；成功时 GUI 自动关闭并在聊天栏给出“组装完成 …W | NPU … TOPS”，失败时 GUI 保留并在顶部显示红色原因。
- 点击后 UI 进入 `awaiting` 状态，按钮暂时变灰并显示“正在组装…”，防止重复包导致二次提交；收到失败结果后恢复可点击。
- 核对过 Yarn 1.20.1 `HandledScreen.render`：`drawForeground` 收到的是绝对鼠标坐标，和 `mouseClicked` 同一坐标空间，因此按钮命中区域的 `mouseX - this.x` 换算原本正确。这次没有把坐标问题误当归因。

## 组装台 3D 电脑预览

- 装机台右上角新增 **3D BUILD PREVIEW** 展示框。它不再只显示一张静态高分辨率图标，而是用当前手持的命名机箱/通用机箱真正的 3D 物品模型进行实时旋转展示：围绕 Y 轴缓慢摆动，使用 `MatrixStack` + JOML `Quaternionf.rotationY`，缩放至约 57 GUI 像素。
- 预览框实时显示“已装 n/8 · 3D”；会随 RAM、GPU 等选择增减。右侧仍保留当前聚焦配件的名称、接口、W、NPU 详细读数；左侧舱位实时显示所选实际物品。
- 预览使用所持机箱本身的模型（对应当前持有的 9 种机箱物品之一），不会把别的机箱冒充当前机箱；成品后消耗/输出仍走正常服务端校验。
- **预览边界说明：** 这是把已选机箱的完整 3D 模型放在 GUI 3D 转台上旋转，并实时显示已安装计数/遥测；它没有在预览框内把每个已选 CPU、GPU、RAM、散热器的网格重新装配进机箱内部做逐件物理拼装，也没有风扇旋转。后者和之前说明的“放置后机箱内部动态外观”一样仍属于后续动态渲染工作。

## 验证与安装

- `tools/validate_assets.py` 通过：23 个方块模型、50 个 3D 手持物品模型、73 个 128×128 图标，所有方块元素在本格0..16内。
- `tools/verify_npu.py` 退出码0：42个普通 PartItem + 8个命名机箱、CPU/GPU表、可选 RAM2 的 `-1` 分支、结果包字段、客户端接收器、3D 预览调用、JAR 24个重映射类及 `AssemblyLogic$Result` 均通过静态/字节码断言。
- 最终 Ultra JAR 在隔离 **Minecraft1.20.1/Fabric Loader0.20.1/Java17** 实际启动，日志列出 `neonchassis 1.5.0-Ultra`，强制构建创造栏 `main=66`、`cases=8`，到达 `Sound engine started`，未缺模型/贴图、未崩溃。日志 `build/runtime-smoke-Ultra.log`。
- 自动测试没有真人鼠标点按；坐标路径已由原版字节码核对，单内存拒绝分支和回执链路由源码/字节码校验，建议在备份存档实际完成一次单 RAM 组装后确认 GUI 自动关闭和背包成品。
- 仍未实现的旧项：放置机箱内部按部件动态外观、真正的 GPU 风扇旋转、电脑—显示器自动导线；本轮不把它们标记为已完成。

## 保留的上一版修复

1.4.1 的创造栏拆分（主标签66、机箱标签8，独立翻译键）和单格家具修复全部保留；统一家具比例7.2单位/米，电竞桌单格化，全部家具模型严格在自身方块范围。
