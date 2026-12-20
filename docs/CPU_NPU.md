# 霓虹机箱 1.2.0：新款 AI CPU 与 NPU 属性

## NPU 属性

`PartItem` 新增 `npu` 字段，单位为 **TOPS**（NPU Peak TOPS，INT8；即每秒万亿次运算）。所有普通配件默认 `npu = 0`，无 NPU 的普通电脑组装后总值为 **0 TOPS**。

- 每个 CPU 物品的悬浮提示显示 `NPU: X TOPS`（中文为 `NPU：X TOPS`）。
- 组装台界面实时累加已选配件的 `npu`，显示 `NPU: X TOPS`。
- 成功组装后，总 NPU 写入机箱物品 NBT：`npu`（整数）。
- 组装完成的机箱物品悬浮提示读取并显示 `NPU: X TOPS`；旧版机箱 NBT 没有 `npu` 字段时按 `0` 显示，保持向后兼容。
- 组装完成的聊天提示同时显示 `NPU: X TOPS`。
- 其他电脑配件、旧款无 NPU 处理器及未组装的空机箱均为 0；不增加耗电字段，NPU 是 CPU 内的属性。

### 现有 CPU 的取值

| 模组物品 | NPU（TOPS） | 依据 |
| --- | ---: | --- |
| `amd_9950x` | 0 | Ryzen 9000 桌面 CPU 无内置 NPU |
| `amd_9800x3d` | 0 | Ryzen 9000X3D 桌面 CPU 无内置 NPU |
| `intel_285k` | 13 | [Intel Core Ultra 9 285K 官方规格](https://www.intel.com/content/www/us/en/products/sku/241060/intel-core-ultra-9-processor-285k-36m-cache-up-to-5-70-ghz/specifications.html)：NPU Peak TOPS (Int8) = 13；它不是无 NPU 的普通电脑，所以如实计入 |
| `intel_14900k` | 0 | Raptor Lake 无独立 NPU |

> 这里按用户要求把“普通电脑”处理为 0；Intel Core Ultra 9 285K 本身确实带 13 TOPS NPU，因此没有把它错误归零。如果你希望把 285K 也强制按 0 处理，只需把 `NeonRegistries` 中该行的最后一个参数 `13` 改为 `0`。

## 新增处理器

### AMD Ryzen AI Embedded X100 系列（6 款全加）

官方来源：

- [AMD Ryzen AI Embedded X100 Series 产品页](https://www.amd.com/en/products/embedded/ryzen-ai/x100-series.html)（规格表嵌入页面的 `items[].elements`，本轮读取的官方页面副本保存在 `../model-research/cpu-specs/amd-x100-family.html`）
- [AMD 2026-07-23 新闻稿：AAI 2026: AMD Delivers Leadership Heterogeneous Compute for Physical AI](https://newsroom.amd.com/news/aai-2026-ryzen-ai-embedded-x100/)

官方产品表六款均标注 **NPU TOPS = 50**、**TDP = 55 W**，差别在 CPU 核心数、频率、GPU 计算单元与温度范围：

| 模组物品 ID | 中文/英文显示名 | CPU 核心 | 最高频率 | GPU CU | NPU TOPS | 模组 `watts` | 模组 `socket` |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `amd_x199i` | AMD Ryzen AI Embedded X199i | 16 | 5.1 GHz | 40 | 50 | 55 | AM5 |
| `amd_x199` | AMD Ryzen AI Embedded X199 | 16 | 5.1 GHz | 40 | 50 | 55 | AM5 |
| `amd_x188i` | AMD Ryzen AI Embedded X188i | 12 | 5.0 GHz | 32 | 50 | 55 | AM5 |
| `amd_x188` | AMD Ryzen AI Embedded X188 | 12 | 5.0 GHz | 32 | 50 | 55 | AM5 |
| `amd_x168i` | AMD Ryzen AI Embedded X168i | 8 | 5.0 GHz | 32 | 50 | 55 | AM5 |
| `amd_x168` | AMD Ryzen AI Embedded X168 | 8 | 5.0 GHz | 32 | 50 | 55 | AM5 |

### Intel Core Ultra X（X9 / X7，共 5 款，当前所有 X SKU 均加入）

Intel 官方 2026-04-09 产品简报列出首发 X 系列 `X9 388H`、`X7 368H`、`X7 358H`，之后加入 `X9 378H` 与 `X7 358HR`。以下所有型号官方 `NPU Peak TOPS (Int8)` 均为 **50**。

| 模组物品 ID | 显示名 | CPU 核心 | 最高频率 | NPU TOPS | 模组 `watts` | 官方页面 |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| `intel_ultra_x9_388h` | Intel Core Ultra X9 388H | 16 | 5.1 GHz | 50 | 80（Maximum Turbo Power） | <https://www.intel.com/content/www/us/en/products/sku/245526/> |
| `intel_ultra_x9_378h` | Intel Core Ultra X9 378H | 16 | 5.0 GHz | 50 | 80（Maximum Turbo Power） | <https://www.intel.com/content/www/us/en/products/sku/246128/> |
| `intel_ultra_x7_368h` | Intel Core Ultra X7 368H | 16 | 5.0 GHz | 50 | 80（Maximum Turbo Power） | <https://www.intel.com/content/www/us/en/products/sku/245523/> |
| `intel_ultra_x7_358h` | Intel Core Ultra X7 358H | 16 | 4.8 GHz | 50 | 80（Maximum Turbo Power） | <https://www.intel.com/content/www/us/en/products/sku/245527/> |
| `intel_ultra_x7_358hr` | Intel Core Ultra X7 358HR | 16 | 4.8 GHz | 50 | 45（Configurable TDP-up） | <https://www.intel.com/content/www/us/en/products/sku/245998/> |

Intel 公开证据：

- [Core Ultra Series 3 官方产品简报（页面含完整 SKU 与 NPU PTOPS 表）](https://www.intel.com/content/www/us/en/content-details/871378/intel-core-ultra-series-3-processors-product-brief.html)
- 各 SKU 的 ARK 规格页（上表链接）：“NPU Peak TOPS (Int8) = 50”。
- 358HR 的官方页说明其基板功耗形式为 TDP 25 W、Configurable TDP-up 45 W、Configurable TDP-down 12 W；模组取最高可配置 45 W，和原有 Intel CPU 取上限的耗电口径一致。

## 游戏内兼容性说明

现实里 AMD Ryzen AI Embedded X100 是嵌入式 BGA SoC，Intel Ultra X H/HR 也是移动 BGA 封装，**并非物理 AM5 / LGA1851 插槽 CPU**。为了不新增整套主板型号、并让玩家能在现有组装台上实际使用这些新 CPU 触发 NPU 总值，本模组按品牌平台作游戏化映射：

- AMD X100 六款的 `socket` 设为 `AM5`，可配现有 `rog_x870e`、`msi_b650` 主板。
- Intel Ultra X 五款的 `socket` 设为 `LGA1851`，可配现有 `rog_z890`、`msi_z890` 主板。

这是明确标注的模组兼容性简化，不代表现实插槽兼容。功耗字段取官方公开的规格上限，目的是让现有电源余量判定能正常接受它们；不是持续功耗实测值。

## 图标

11 款新 CPU 全部复用已获 CC0 许可的 Grab3D `CPU Processor` 模型，渲染为独立 128×128 透明图标。为避免 15 款 CPU 图标难以区分，采用不同底色的配色变体：AMD 六款偏暖色（绯红、朱橙、洋红、琥珀、紫、金），Intel 五款偏冷色（钴蓝、靛蓝、蔚蓝、青、紫罗兰）。它们仍是通用 CPU 示意图，不是厂商官方芯片照片或 CAD。
