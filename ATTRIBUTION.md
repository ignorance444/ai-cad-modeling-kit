# 第三方开源项目出处与许可证说明（Attribution & Third-Party Notices）

本仓库仅包含作者自己的参数化建模脚本、生成模型、预览图、工作流说明与工具拉取索引。**以下所有上游开源项目均为独立仓库，版权归原作者及对应开源社区所有；本仓库未拷贝、再分发它们的源码。**

## 一、本案例建模与验证直接使用的运行库

| 开源库 | 用途 | 许可证（以官方仓库为准） | 出处 / 链接 |
|---|---|---|---|
| **build123d** (`0.15.0`) | Python 参数化 B-Rep 3D CAD 建模与 STEP 导出 | Apache-2.0 | <https://github.com/build123d/build123d> |
| **nanocct** (`8.0.2.2`) | OpenCASCADE (OCCT) 几何内核绑定（由 `build123d` 自动依赖） | LGPL-2.1 / 见上游 | <https://pypi.org/project/nanocct/> |
| **lib3mf** (`2.5.0`) | 通用 `.3mf` 文件读写与有效性校验（由 `build123d` 调用） | BSD-2-Clause | <https://github.com/3MFConsortium/lib3mf> |
| **trimesh** (`5.2.6`) | STL 水密性、边拓扑、体积与悬空面积检测 | MIT | <https://github.com/mikedh/trimesh> |
| **matplotlib** (`3.11.2`) | 多角度正交/等轴测阴影预览图渲染 | PSF-based | <https://github.com/matplotlib/matplotlib> |
| **numpy / pillow** | 像素比例校准与图像处理 | BSD-3-Clause / MIT-CMU | <https://numpy.org/> · <https://python-pillow.org/> |
| **uv** | Python 3.12 环境与依赖管理 | Apache-2.0 / MIT | <https://github.com/astral-sh/uv> |

## 二、`tools/clone-repos.ps1` 索引的 10 个独立开源 AI-CAD / CAD 项目

这些项目均通过 `tools/clone-repos.ps1` 直接从各自官方 GitHub 仓库浅克隆到本地试用：

| 目录名 | 上游仓库 | 协议 | 定位 |
|---|---|---|---|
| `chili3d` | <https://github.com/xiangechen/chili3d> | AGPL-3.0 | 浏览器端参数化 + 直接建模 + AI 辅助 CAD（OCCT WASM + Three.js） |
| `cadam` | <https://github.com/Adam-CAD/CADAM> | GPL-3.0 | 开源 Web Text-to-CAD（浏览器内 OpenSCAD WASM） |
| `text-to-cad` | <https://github.com/earthtojake/text-to-cad> | MIT | AI 设计实体产品/机械零件工具链（build123d / OCCT + 本地预览） |
| `cadquery` | <https://github.com/CadQuery/cadquery> | Apache-2.0 | 老牌 Python 参数化机械 CAD 框架（OCCT 内核） |
| `cq-editor` | <https://github.com/CadQuery/CQ-editor> | Apache-2.0 | CadQuery 官方独立 PyQt 桌面 GUI 编辑器 |
| `build123d` | <https://github.com/build123d/build123d> | Apache-2.0 | 现代 Python 参数化 B-Rep 机械 CAD 库 |
| `build123d-mcp` | <https://github.com/pzfreo/build123d-mcp> | Apache-2.0 | 独立 `build123d` MCP 工具服务器（测量、壁厚/孔识别与渲染） |
| `agentcad` | <https://github.com/jdilla1277/agentcad> | Apache-2.0 | 面向 AI Agent 的本地 CAD CLI + MCP 服务 |
| `cascade-studio` | <https://github.com/zalo/CascadeStudio> | MIT | 浏览器端实时脚本 3D CAD（OCCT WASM） |
| `build123d-studio` | <https://github.com/bernhard-42/build123d-studio> | Apache-2.0 | `build123d` 独立桌面 IDE（编辑器 + 3D 视口 + 封装 Python） |

> 注：许可证与仓库信息以检索日（2026-12-23）各官方 GitHub 仓库标注为准；后续如上游变更，请以对应官方仓库 `LICENSE` 文件为准。

## 三、本仓库说明与品牌声明

- 「水月雨 / MOONDROP」、「PILL」、「拓竹 / Bambu Lab」、「MakerWorld」等商标及产品名称归各自权利人所有。
- 本案例中的桌面支架为个人原创参数化配件设计，**与水月雨或拓竹官方无隶属或背书关系**。
