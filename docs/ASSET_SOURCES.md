# 霓虹机箱 1.3.0：模型资源、装机台与功能总览

1.1.0 替换美术资源；1.2.0 新增 11 款 AI/Ultra 处理器与 NPU；1.3.0 重做背包选件装机台、3D 手持模型、真实家具比例、机箱优化及 NVIDIA 新显卡。本文件主要记录模型来源，**交互、比例、限制与完整验证请看 [`CHANGELOG_1.3.0.md`](CHANGELOG_1.3.0.md)**；CPU/NPU 取值见 [`CPU_NPU.md`](CPU_NPU.md)。目前共处理 **23 个方块、45 个电脑硬件/机箱/CPU/GPU 物品**；`os\_modifier` 不变。

## 做了什么

* **23 个可放置方块**：原先全部是 `minecraft:block/cube\_all` 的纯色立方体。现在每个方块都有独立的非立方体外形：透明材质使用原始在线模型渲染成 128×128 透明图标；实体使用 GLB/glTF 网格转换成原版 1.20.1 支持的无依赖 JSON 方块模型。
* **45 个电脑配件/机箱/CPU/GPU 物品**：全部有 128×128 透明渲染用于新版装机台，并由同一源模型的低面数体素版本生成真正的原版 3D `elements` 手持模型。当前含 15 款 CPU（4 旧 + AMD X100 六款 + Intel Ultra X 五款）和 11 款 GPU（8 款 RTX 50 桌面 + RTX PRO 6000 + 2 旧款）。
* **不增加运行时依赖**：世界里的家具模型是原版 JSON `elements`，不需要 GeckoLib、OBJ Loader 或额外模组，服务器和客户端都沿用现有 Fabric API。
* **保留原有行为**：家具仍是完整方块的碰撞箱；只改外观。显示器、机箱正面已对齐 `facing`；电竞桌拆成 `gaming\_desk\_foot` / `gaming\_desk\_head` 两个本地半区模型，避免两格重复成一模一样的桌子。
* **透明玻璃处理**：机箱、显卡等模型中的透明玻璃在图标渲染和体素化时省略，以便看到内部风扇/硬件；这是为 Minecraft 做的风格化处理。所有电脑硬件模型都是通用的独立美术模型，并不是华硕、微星、AMD 或 NVIDIA 的官方 CAD。

## 在线来源与许可

### Vinish.dev — CC BY 4.0（需要署名）

来源目录：[Computers](https://vinish.dev/free-3d-models/computers/) 与 [PC Parts](https://vinish.dev/free-3d-models/pc-parts/)。许可：[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。原始 `LICENSE.txt`、`CREDITS.txt` 与完整法律文本保存在 [`THIRD\_PARTY\_LICENSES`](THIRD_PARTY_LICENSES/)。

|原模型|模组中的物品|改动|
|-|-|-|
|Gaming PC|ROG Hyperion 机箱|透明图标渲染|
|Panoramic Gaming PC|ROG Strix Helios 机箱|渲染；强调色重着色为红色系|
|Workstation|ROG 网孔机箱|透明图标渲染|
|Motherboard|ROG Z890、ROG X870E、MSI Z890、MSI B650、MSI Z790|同一通用主板网格按型号改为深红/品红/蓝/绿/橙的强调色|
|Graphics Card|RTX 5090、RTX 4080 SUPER、RX 7900 XTX|三风扇模型分别加绿色、青绿、红色强调色|
|RAM Kit|DDR5-6000、DDR5-7200、DDR5-5600|RGB 导光条改为青、洋红、翠绿|
|AIO Liquid Cooler|ROG RYUJIN 360、ROG STRIX LC 280|冷排/水泵灯环分别改为红、紫|
|RGB Case Fan|ROG 散热风扇组|灯环重着色为红色|
|Power Supply|ROG THOR 1200W、ROG STRIX 850W、MSI MEG 1300W|中性金属分别调成暖铜、冷钢、玫红铜色调|
|NVMe SSD|NVMe 4TB、NVMe 2TB|PCB/散热片配色改为紫、蓝|
|PC Case|功能方块 `pc\_case`|转成体素方块模型；透明侧板省略、暗部提亮；物品图标由原模型透明渲染|

### Grab3D — CC0 1.0（无需署名，仍主动记录）

来源：[grab3d.com](https://grab3d.com/)。API 返回的每个模型记录均为 `"license": "CC0-1.0"`，许可文本：[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)。以下为实际用到的 22 个模型，其中除 CPU 用来生成物品图标外，其余都生成了体素方块模型和对应的透明物品图标：

|用途 / 模组资源|Grab3D 模型|页面|
|-|-|-|
|`assembly\_bench` 组装台|Workbench|[https://grab3d.com/models/tools/workbench/](https://grab3d.com/models/tools/workbench/)|
|`gaming\_desk` 电竞桌|Office Desk|[https://grab3d.com/models/furniture/office-desk/](https://grab3d.com/models/furniture/office-desk/)|
|`monitor` 显示器|Computer Monitor|[https://grab3d.com/models/electronics/computer-monitor/](https://grab3d.com/models/electronics/computer-monitor/)|
|`sofa` 沙发|Chesterfield Sofa|[https://grab3d.com/models/furniture/chesterfield-sofa/](https://grab3d.com/models/furniture/chesterfield-sofa/)|
|`bed` 床|Double Bed|[https://grab3d.com/models/furniture/bed/](https://grab3d.com/models/furniture/bed/)|
|`bookshelf` 书柜|Bookshelf|[https://grab3d.com/models/furniture/bookshelf/](https://grab3d.com/models/furniture/bookshelf/)|
|`floor\_lamp` 落地灯|Floor Lamp|[https://grab3d.com/models/furniture/floor-lamp/](https://grab3d.com/models/furniture/floor-lamp/)|
|`rug` 地毯|Area Rug|[https://grab3d.com/models/furniture/rug/](https://grab3d.com/models/furniture/rug/)|
|`chair` 餐椅|Dining Chair|[https://grab3d.com/models/furniture/dining-chair/](https://grab3d.com/models/furniture/dining-chair/)|
|`dining\_table` 餐桌|Dining Table|[https://grab3d.com/models/furniture/dining-table/](https://grab3d.com/models/furniture/dining-table/)|
|`wardrobe` 衣柜|Old Wardrobe|[https://grab3d.com/models/furniture/old-wardrobe/](https://grab3d.com/models/furniture/old-wardrobe/)|
|`wall\_clock` 挂钟|Wall Clock|[https://grab3d.com/models/furniture/wall-clock/](https://grab3d.com/models/furniture/wall-clock/)|
|`fridge` 冰箱|Refrigerator|[https://grab3d.com/models/food/refrigerator/](https://grab3d.com/models/food/refrigerator/)|
|`tv` 电视|Television|[https://grab3d.com/models/electronics/television/](https://grab3d.com/models/electronics/television/)|
|`microwave` 微波炉|Microwave|[https://grab3d.com/models/food/microwave/](https://grab3d.com/models/food/microwave/)|
|`washer` 洗衣机|Washing Machine|[https://grab3d.com/models/electronics/washing-machine/](https://grab3d.com/models/electronics/washing-machine/)|
|`coffee\_machine` 咖啡机|Coffee Machine|[https://grab3d.com/models/food/coffee-machine/](https://grab3d.com/models/food/coffee-machine/)|
|`air\_conditioner` 空调|Wall AC Unit|[https://grab3d.com/models/city/wall-ac-unit/](https://grab3d.com/models/city/wall-ac-unit/)|
|`keyboard` 机械键盘|Mechanical Keyboard|[https://grab3d.com/models/electronics/keyboard/](https://grab3d.com/models/electronics/keyboard/)|
|`mouse` 电竞鼠标|Computer Mouse|[https://grab3d.com/models/electronics/computer-mouse/](https://grab3d.com/models/electronics/computer-mouse/)|
|`headset` 耳机|Headphones|[https://grab3d.com/models/electronics/headphones/](https://grab3d.com/models/electronics/headphones/)|
|15 款 CPU 图标与 3D 手持模型|CPU Processor|[https://grab3d.com/models/electronics/cpu/](https://grab3d.com/models/electronics/cpu/)|

### KayKit Furniture Bits 1.0 — CC0 1.0

`plant` 盆栽使用 Kay Lousberg 的 **cactus\_medium\_A**，来自官方仓库 [KayKit-Game-Assets/KayKit-Furniture-Bits-1.0](https://github.com/KayKit-Game-Assets/KayKit-Furniture-Bits-1.0)。原始 `LICENSE.txt` 保存在 `THIRD\_PARTY\_LICENSES/KayKit-Furniture-Bits-LICENSE.txt`。原本试用了 Grab3D 的 Houseplant Set，但多盆植物缩小成单方块后轮廓杂乱，所以换成更清晰的多肉/仙人掌盆栽。

模组 JAR 内也自带 `assets/neonchassis/ASSET\_CREDITS.txt` 及 `assets/neonchassis/licenses/`，随资源一起分发。

## 生成方式与可复现性

所有源 GLB/glTF 保留在项目外层的 `../model-research/`，不打进游戏 JAR。生成脚本在 [`tools`](tools/)：

* `build\_assets.py`：完整清单、每项源文件/配色/渲染参数，一键重建。
* `mesh\_render.py`：解析纹理、UV、材质，用软件光栅化渲染带透明通道的 128×128 图标（3× 超采样）。
* `voxelize.py`：把三角面保守光栅化为颜色体素；封闭细椅腿、灯杆、风扇叶片等易断细节。
* `minecraft\_models.py`：颜色量化成带 16×16 实色块的 256×256 调色板（为 mipmap 留出防串色余量），再做贪心面合并，生成原版 `elements/faces/uv` JSON。
* `recolors.py`：按色相/金属色调生成不同型号的配色；不改变网格。
* `validate\_assets.py`：验证 JSON、坐标范围、UV、贴图、物品模型、blockstate 引用。
* `build/asset-generation-report.json`：136 条逐项记录（23 方块模型 + 23 方块图标 + 45 物品渲染图标 + 45 物品 3D 体素模型）。

最终 23 个逻辑方块共有 **32,922 个四边形面**（最大是 `plant` 的 2,031 面；`pc_case` 在 1.3.0 从 3,152 面优化到 1,811 面）；模型面和调色板均为静态资源，烘焙后进入区块网格，不产生方块实体逐帧渲染开销。家具比例、手持模型与功能取舍详见 `CHANGELOG_1.3.0.md`。

验证输出：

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

另外用**隔离的客户端目录**做了真实启动冒烟测试：Minecraft 1.20.1、Fabric Loader 0.20.1、Java 17.0.21.1，只放 Fabric API 0.92.12+1.20.1 与本模组 1.3.0（不复制用户的 177 个模组、存档或设置）。客户端成功执行主入口、注册新物品、完成资源重载并到达 `Sound engine started`，日志包含 `- neonchassis 1.3.0`，没有入口异常、类加载错误、缺失模型或 `Missing textures in model`。测试使用离线占位账号的 401 认证警告与模组无关。最终日志保存在 [`build/runtime-smoke-console-v1.3.0.log`](build/runtime-smoke-console-v1.3.0.log)。自动测试没有进入世界手动点开组装台；交互、比例、性能、限制及验证摘要见 [`CHANGELOG_1.3.0.md`](CHANGELOG_1.3.0.md)。

最终交付 JAR：`dist/neonchassis-1.20.1-1.3.0.jar`，1,429,994 字节，SHA-256：

```text
b7c335b4085314ed2894ef60a26684ca79c479e5b98f108219171ce7b25b72b0
```

预览图在 [`build/asset-previews`](build/asset-previews/)：`blocks-overview.png` 是重新转换后的游戏内方块造型，`items-overview.png` 是原模型的透明背包渲染；二者字体仅为说明拼图，不属于模组资源。

## 1.6.0-Ultra 新增：Orange Pi 4 Pro 原创美术（本项目 MIT）

Orange Pi 4 Pro 的 128×128 图标、256×256 3D 手持模型调色板和方块元素 JSON 不是从 Grab3D、Vinish 或 KayKit 素材重着色/重烘焙而来，也没有使用厂商 CAD。它们由 `tools/generate_orange_pi_assets.py` 程序化绘制原始橙色单板机造型（GPIO、金属接口、SoC、内存颗粒、指示灯等），按本项目 MIT 许可提供。生成输出：

- `src/main/resources/assets/neonchassis/textures/item/orange_pi_4_pro.png`
- `src/main/resources/assets/neonchassis/textures/item/orange_pi_4_pro_3d.png`
- `src/main/resources/assets/neonchassis/models/item/orange_pi_4_pro.json`

运行示例（需要 Pillow、numpy，以及 `tools/vendor` 中已有依赖）：`python tools/generate_orange_pi_assets.py`。脚本会覆盖上述三个生成文件；不会修改旧有第三方资产。Orange Pi、Allwinner A733 等名称仅用于硬件兼容性说明，模组与厂商无隶属关系。

## 1.6.1 新增：TF / microSD 卡九容量原创美术（本项目 MIT）

九种 TF 卡（8GB/16GB/32GB/64GB/128GB/256GB/512GB/1024GB/2048GB）的 128×128 透明图标、3D 手持体素模型 JSON 与 256×256 调色板贴图由 `tools/generate_tf_assets.py` 程序化生成：共用 microSD 外形、金属触点与防滑缺口，按容量配不同标签色与清晰的容量字样；全部为原创示意美术，不是任何存储品牌的产品图。输出位于 `src/main/resources/assets/neonchassis/textures/item/tf_*g.png`、`tf_*g_3d.png` 与 `models/item/tf_*g.json`。运行示例：`python tools/generate_tf_assets.py && python tools/normalize_item_models.py`（后者会把所有非命名机箱硬件统一到 16 单位显示尺寸）。

## 1.6.3 放置家具的后处理（来源/许可不变）

`tools/build_assets.py` 烘焙的 23 个 placed-block 调色板贴图及原始体素素材来源/许可不变；1.6.3 只对已烘焙的 `models/block/*.json` 做几何放大与宽家具分半，由 `tools/resize_placed_models.py` 完成，完全原创的变换代码属本项目 MIT。它不重新发布 GLB，也不改原 GLB/贴图/图标。四款宽家具的新 `_left/_right.json` 是从对应已授权源的既有模型坐标切分出的衍生几何，沿原许可；4 个旧单格兼容模型亦为原模型缩放版。若重建资源，需在 `tools/build_assets.py` 之后运行 `python tools/resize_placed_models.py`；当前成品的模型/状态及许可署名都以本仓库文件为准。
