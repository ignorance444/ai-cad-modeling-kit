# Dell 3501 小主机机箱

把 Inspiron 3501 主板、蓝色 I/O 小板、独显和 Flex ATX 1U 电源装进 **254 × 186 × 132 mm** 的三层机箱。用 A1 mini 选 **v8**。能稳定打印 254 mm 宽的大板，想少装 32 颗螺丝，选 **v9**。

[逐盘下载 v8](v8_a1mini_refined/plates/README_PLATES.md) · [逐件下载 v9](v9_unibody_standard/parts/README_PARTS.md) · [查看仿真](v9_unibody_standard/simulation/README.md) · [复制 AI 魔改提示词](../../AI_PROMPTS.md)

![白黄工业风机箱，左为 v8 企口版，右为 v9 一体版](v9_unibody_standard/renders/render_v9_vs_v8_comparison.png)

## 按可用热床选版本

| 项目 | [v8 · A1 mini 企口版](v8_a1mini_refined/README.md) | [v9 · R4 一体版](v9_unibody_standard/README.md) |
|---|---|---|
| 打印文件 | 17 盘，54 个设计，装机 53 件 | 37 件独立导出，装机 36 件 |
| 可用空间 | 180 × 180 mm，最大轴长 176 mm | 底壳 254 × 186 × 128.8 mm，256 mm 床左右各余 1 mm |
| 结构 | 六道阶梯企口，四层大板搭接 13.9 mm，凸榫定位 | 底板、四柱、隔墙一体，四角 R4，取消六道拼缝 |
| 圆柱头 M3×8 / 扁平头 M3×12 / 沉头 M3×12 | 20 / 81 / 20，共 121 颗 | 12 / 70 / 7，共 89 颗 |
| M3 薄螺母 | 226 颗 | 162 颗 |
| 参考装配 | [纯壳 GLB](v8_a1mini_refined/reference_models/a1mini_shell_only.glb) · [带硬件 GLB](v8_a1mini_refined/reference_models/a1mini_with_hardware.glb) | [纯壳 GLB](v9_unibody_standard/reference_models/unibody_shell_only.glb) · [带硬件 GLB](v9_unibody_standard/reference_models/unibody_with_hardware.glb) |

两版外尺寸均不含脚垫、罩和外露螺头。左前下为原点，X 向右、Y 向后、Z 向上。先按 100% 比例切片，核对清洁线、禁印区和实际床面，避免外扩裙边。先试打企口、柱端螺母槽和硬盘固定孔，再打印大板。

| [v8 企口与两款风扇罩](v8_a1mini_refined/renders/render_v8_seam_and_fan_detail.png) | [v9 内部硬件与走线示意](v9_unibody_standard/renders/render_v9_cutaway_realview.png) |
|---|---|
| ![定位键和罩板细节](v8_a1mini_refined/renders/render_v8_seam_and_fan_detail.png) | ![显卡、主板和储存仓剖视](v9_unibody_standard/renders/render_v9_cutaway_realview.png) |

## 买什么，打印什么

- **硬件自备**。参考包络含双槽显卡（最大 236 × 120 × 44 mm）、NVMe 转 PCIe x16 与 100 mm 排线、Flex ATX 1U、YRDD6 和 2.5 英寸 SATA。GLB 中 `BUY_` 为外购参考模型，`M3_` 为五金。换硬件前实测孔位、插头和线缆弯折空间。
- **主动排风**。另购 6015 风扇（60 × 60 × 15 mm，按供电选择 12 V 或 5 V USB 型）。打印 `rear_6015`、蜂窝罩 `fan_6015_grille` 和压紧件（v8 第 15、16 盘的两根压条，v9 的 `fan_clamp`）。四颗扁平头穿过罩耳和后板，夹住风扇边框，无需贯穿风扇。确认叶轮能自由转动。
- **省去附加风扇**。保留后板与压紧件，换用细缝盲盖 `fan_6015_blank_cover`。盲盖仍通风，CPU、GPU、电源自带风扇照常工作。两罩二选一，v8 [第 17 盘](v8_a1mini_refined/plates/17_fan_6015_grille.3mf) 可在对象列表移除不用的罩。
- **统一 M3**。非原厂孔用两颗对边 5.5、厚 1.8 mm 的薄螺母，先同杆对齐再装入 4.2 mm 共槽。硬盘和电源原厂孔用 M3×8，名义旋入 3 mm，先核实允许孔深和 PCB 余量。断电并断开电池、盘线后，拆左下通风板和前耳螺丝，沿 −X 抽出托盘。

## 该装 6015 吗

25 °C 环境下的降阶估计如下。两版净风口相同，模型忽略拼缝漏风，热与风量结果相同。额定自由风量与装机后罩流量分列。

| 总损耗 / 方案 | 后罩 / 整机新风 (CFM) | GPU 仓空气 | 壳体热点 |
|---|---:|---:|---:|
| 85 W · 盲盖 | 0.82 / 16.08 | 41.01 °C | 42.46 °C |
| 85 W · 额定 14 CFM | 5.86 / 20.27 | 34.48 °C | 37.98 °C |
| 145 W · 盲盖 | 0.82 / 16.08 | 54.00 °C | 56.67 °C |
| 145 W · 额定 18 CFM | 7.49 / 21.50 | 40.34 °C | 47.30 °C |

持续 145 W 建议装 6015 配蜂窝罩并实测，模型中 GPU 仓降温约 13.7 °C。**本机箱禁用普通 PLA**。常规负载考虑 PETG，持续高负载优先有耐热数据的 ABS / ASA。建议 0.2 mm 层高，承力区 5–6 道墙。核对耗材数据表与设备限值，分级加载测温，仓温不能代表芯片、电芯或硬盘温度。

**显卡层板**按 0.85 kg × 1.5 倍重力载荷计算。PETG 最大挠度从 v8 的 0.3644 降至 v9 的 0.3314 mm，等效刚度提高 9.97%。`sim_structural_fea.py` 采用简支薄板有限差分法，未建模孔口、层间各向异性和热蠕变。各工况独立求解，仅供比较，不能替代实测或认证。

[热与风道图](v9_unibody_standard/simulation/sim_thermal_airflow.png) · [结构图](v9_unibody_standard/simulation/sim_structural_comparison.png) · [工况、假设和复算命令](v9_unibody_standard/simulation/README.md) · [结果 JSON](v9_unibody_standard/simulation/simulation_results.json)

## 回读、重建与发布

保持两版同级。按 [环境准备](../../AI_PROMPTS.md) 安装依赖，在仓库根目录用 PowerShell 运行。默认回读网格、装配和已有校验记录。若要重新计算 CAD 干涉，先在副本中给两条校验命令依次加 `--rebuild`，会覆盖导出文件。

```powershell
$py = '.\.venv\Scripts\python.exe'
$case = 'projects\dell3501-mini-pc'
& $py -B "$case\v8_a1mini_refined\verify_exports.py"
& $py -B "$case\v9_unibody_standard\verify_exports.py"
```

[v8 记录](v8_a1mini_refined/verification.json) 和 [v9 记录](v9_unibody_standard/verification.json) 中，两种罩板工况的最大布尔交量和 SATA 连续抽盘扫掠最大交量均为 **0.0 mm³**。记录针对名义几何，实际还要检查公差、工具空间和柔性线束。

**为保持仓库轻量，已排除 `53.5 MB` 的 `.step` 装配文件，可运行 `build.py` 本地一键重建**。在上述环境中运行 `& $py -B "$case\v9_unibody_standard\build.py"`。该 [脚本](v9_unibody_standard/build.py) 会同时重写本版导出物和校验记录，请在副本运行。生成的 `reference_models/unibody_assembly.step` 仅留本地。

**MakerWorld** 的打印配置需用 Bambu Studio 打开通用 3MF，设置机型、喷嘴、材料和支撑，逐盘切片检查，再另存为 `*_bambu可提交.3mf`。原始几何文件不含完整切片元数据。

本项目为 pinuocao 的个人开源设计，与 Dell 官方无隶属、授权或背书关系。硬件参考模型仅供装配定位。详见 [署名与依赖](../../ATTRIBUTION.md) 和 [许可范围](../../LICENSE)。
