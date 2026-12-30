# AI 参数化建模与 3D 打印实战工作流

**[AI 实战手册 · 8 套可复制提示词](AI_PROMPTS.md)** ｜ [Dell 3501 机箱](projects/dell3501-mini-pc/README.md) ｜ [水月雨 Pill 支架](projects/moondrop-pill-stand/README.md) ｜ [开源工具清单](tools/README.md)

## 最新旗舰 · Dell 3501 小主机机箱

**[v8 · A1 mini 17 盘企口版](projects/dell3501-mini-pc/v8_a1mini_refined/README.md)** 适合 180 mm 热床。**[v9 · R4 一体 37 件版](projects/dell3501-mini-pc/v9_unibody_standard/README.md)** 需要能放下 254 mm 大板的热床，可少装 32 颗 M3。两版都保留可拆挡板、侧抽硬盘托盘和可选 6015 后排风。

[![Dell 3501 两版整机、企口、风扇罩、内部硬件及仿真速览](docs/screenshots/dell3501_showcase_grid.png)](projects/dell3501-mini-pc/README.md)

[选版本与备料](projects/dell3501-mini-pc/README.md) · [v8 分盘文件](projects/dell3501-mini-pc/v8_a1mini_refined/plates/README_PLATES.md) · [v9 零件清单](projects/dell3501-mini-pc/v9_unibody_standard/parts/README_PARTS.md) · [热、风道与结构对比](projects/dell3501-mini-pc/v9_unibody_standard/simulation/README.md)

## 如何用 AI 改成自己的版本

打开 **[AI_PROMPTS.md](AI_PROMPTS.md)**，选一个模板，填入硬件尺寸、打印机和验收条件。第一次试装建议先打印孔位或企口试配条，把偏差交给 AI 调整。

[![拍照标定、填写提示词、生成校验、切片试装与反馈](docs/screenshots/ai_workflow_overview.png)](AI_PROMPTS.md)

## 支架案例与工具索引

这是一个结合 **AI 辅助参数化建模（Code-CAD）+ 拓竹 FDM 3D 打印实测迭代** 的开源工作流仓库，包含：

1. **完整实战案例**：[projects/moondrop-pill-stand](projects/moondrop-pill-stand/) —— 从零为**水月雨（Moondrop）Pill 音乐胶囊**设计并迭代至 v5 全免支撑无痕底面的桌面支架外壳，直接可用于拓竹 Bambu Studio 切片与 MakerWorld 发布。
2. **独立 AI-CAD 工具拉取清单**：[tools/](tools/) —— 精选 10 个无需依赖 FreeCAD / OpenSCAD / Blender / AutoCAD / SolidWorks 的独立开源 CAD / AI-CAD 仓库索引与一键浅克隆脚本（**本仓库不包含任何第三方仓库源码**，仅保留索引、出处与拉取脚本）。

> **开源出处声明**：本项目建模与工具脚本基于多个优秀开源项目构建，完整出处、作者与许可证详见 [ATTRIBUTION.md](ATTRIBUTION.md)。

## 实战案例亮点：水月雨 Pill 桌面支架

| 预览 | 说明 |
|---|---|
| ![多角度预览](projects/moondrop-pill-stand/preview_multi_angle.png) | **v5 全免支撑无痕底面版**：内腔 `Ø39.80 × 90.20 mm`、壁厚 `3.2 mm`、10° 后仰、后墙 45° 斜肩 USB-C + 指示灯宽开孔 |
| ![底面仰视](projects/moondrop-pill-stand/preview_bottom_view.png) | **腰圆贴床承托底裙**：将两端半球下缘 `>45° / >55°` 悬空面积降至 **`0.00 mm²`**，贴床面积 `3,505.97 mm²` |
| ![防割手圆角特写](projects/moondrop-pill-stand/preview_corner_closeup.png) | **v4 继承圆角细节**：前上 `R6.0` / 前下 `R5.0` 大圆弧切刀 + 开口内外沿 `R1.2` 防割手倒圆 |
| ![四档微调卡规](projects/moondrop-pill-stand/preview_fit_set.png) | **平躺快打试装卡规**：`39.4 / 39.6 / 39.8 / 40.0 mm` 刻字，`Z=0~6.00 mm`，`0%` 悬空，5 分钟锁死配合公差 |

### 真实迭代链路（AI + 实测闭环）

```text
参考外观与 Type-C 像素校准
  → v1/v2 参数化胶囊壳 + 单圈试装卡规
  → 实测卡规暴露竖立打印拉丝 → 升级平躺 0% 悬空 4 档卡规 (37/38/39/40)
  → 实测 feedback（40.2 偏松、39.2 撑开）→ v3 精调 Ø39.80 × 90.20 mm + 45° 孔顶
  → 切片特写发现沿口尖锐 → v4 圆润防割手（R6.0 / R5.0 / R1.2）
  → 实拍底面拆支撑留疤 → v5 腰圆承托底裙（两端半球 >45° 悬空 0.00 mm²）
  → Bambu Studio 保存含 Metadata 的打印配置（v5可提交.3mf）发布 MakerWorld
```

## 目录结构

```text
.
├── README.md                          # 本说明
├── AI_PROMPTS.md                      # 环境准备与 8 套 AI 实战模板
├── docs/screenshots/                  # Dell 全景与 AI 工作流程图
├── ATTRIBUTION.md                     # 第三方开源项目出处与许可证清单
├── tools/
│   ├── clone-repos.ps1                # 一键浅克隆 10 个独立开源 AI-CAD 仓库
│   ├── README.md                      # 10 个独立工具对比与试用建议
│   └── examples/
│       └── flange_demo_build123d.py   # build123d 参数化法兰盘入门示例
└── projects/
    ├── dell3501-mini-pc/
    │   ├── v8_a1mini_refined/         # 17 盘、共用 CAD 与回读校验
    │   └── v9_unibody_standard/       # 37 件、影棚渲染与两版仿真
    └── moondrop-pill-stand/
        ├── moondrop_pill_stand.py     # 全参数化建模源码（build123d 0.15）
        ├── render_previews.py         # 多角度渲染 + 水密与悬空占比诊断
        ├── v5可提交.3mf                # Bambu Studio 保存的 MakerWorld 打印配置
        ├── moondrop_pill_stand.*      # v5 通用 .3mf / .stl / .step
        ├── moondrop_pill_fit_gauge.*  # 单圈快打试装卡规（39.80 mm，平躺免支撑）
        ├── moondrop_pill_fit_set.*    # 四档微调试装卡规（39.4~40.0 mm，平躺免支撑）
        ├── moondrop_pill_stand_v4_bambu.3mf  # v4 拓竹工程备份
        ├── versions/                  # v4 / v5 独立版本归档快照
        ├── preview_*.png              # 多角度、圆角特写、底面与卡规预览图
        └── README.md                  # 打印参数与 MakerWorld 发布检查清单
```

## 快速复用 Pill 支架与工具

### 1. 安装独立 Python 建模环境

```powershell
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe build123d trimesh matplotlib pillow
```

### 2. 一键重建支架模型与预览图

```powershell
& .\.venv\Scripts\python.exe projects\moondrop-pill-stand\moondrop_pill_stand.py
& .\.venv\Scripts\python.exe projects\moondrop-pill-stand\render_previews.py
```

### 3. 拉取推荐的独立开源 AI-CAD 工具

详见 [tools/README.md](tools/README.md)，运行 `.\tools\clone-repos.ps1` 即可按 `--depth 1 --single-branch` 从各项目官方 GitHub 仓库拉取。

## 开源协议

- **原创脚本与代码**（`*.py`、`*.ps1`）：采用 **MIT License**（见 [LICENSE-MIT](LICENSE-MIT)）。
- **原创 3D 模型与渲染图**（`projects/moondrop-pill-stand/` 下的 `*.step`、`*.stl`、`*.3mf`、`*.png`）：采用 **CC BY-NC-SA 4.0**（署名-非商业性使用-相同方式共享，见 [LICENSE](LICENSE)）。
- **第三方工具与依赖**：各自遵循原仓库许可证，本仓库不包含第三方源码拷贝，详见 [ATTRIBUTION.md](ATTRIBUTION.md)。

## 说明与限制

- 本仓库**不包含**任何第三方开源工具的源码拷贝；使用相关工具时请遵守各上游仓库的开源许可证（详见 [ATTRIBUTION.md](ATTRIBUTION.md)）。
- 上传拓竹 MakerWorld 时：**「打印配置（Print Profile）」槽位必须使用 Bambu Studio 保存的 `.3mf`**（本仓库中为 `v5可提交.3mf`），Python 直接导出的通用 `.3mf` 仅适合作为原始模型附件。
- 水月雨 Pill 实物尺寸因批次与打印耗材收缩率可能存在微小差异，如配合偏紧/偏松，可直接修改 `moondrop_pill_stand.py` 顶部的 `CASE_DIAMETER`、`FIT_CLEARANCE` 与 `LENGTH_CLEARANCE` 重新导出。
