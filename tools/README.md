# 独立 AI 与参数化 CAD 工具

这里的“独立”指无需安装 FreeCAD、OpenSCAD、Blender、AutoCAD、SolidWorks、Fusion 或 VS Code 作为宿主。按项目准备浏览器、Python 或 Node.js 等通用环境和项目依赖即可。MCP 服务还需配合支持 MCP 的客户端。

这里按机械零件建模和导出判断。cadam 在浏览器内运行 OpenSCAD WASM，无需安装 OpenSCAD。text-to-cad 的建模和本地预览无需 Blender，可选的写实渲染功能会用到 Blender。

## 项目对比

星标和协议沿用筛选清单。免费指源码可按相应开源协议免费使用，云服务和模型调用可能收费。

| 目录 | 形态 | 星标 | 协议 | 前置运行环境 | 免费 | 机械零件场景 | AI 接管方式 |
|---|---|---:|---|---|---|---|---|
| chili3d | Web 参数化与直接建模 | 5,109 | AGPL-3.0 | 浏览器，本地构建用 Node.js | 是 | 支架、壳体交互改形 | 内置 AI 辅助 |
| cadam | Web 文本建模 | 5,534 | GPL-3.0 | 浏览器、Node.js，可能需 Supabase | 是 | 快速生成夹具、外壳草案 | 自然语言描述形状和尺寸 |
| text-to-cad | AI 建模工具链与本地预览 | 29,261 | MIT | Python、uv、build123d、浏览器 | 是 | 零件迭代，导出 STEP、STL、3MF、DXF | Agent 编写并运行建模脚本 |
| cadquery | Python 参数化库 | 6,382 | Apache-2.0 | Python、CadQuery | 是 | 法兰、轴套、系列件 | AI 生成或修改 Python 代码 |
| cq-editor | PyQt 桌面编辑器 | 1,284 | Apache-2.0 | 桌面版或 Python、PyQt、CadQuery | 是 | 逐步检查孔位和装配 | 运行 AI 生成的 CadQuery 脚本 |
| build123d | Python 实体建模库 | 4,251 | Apache-2.0 | Python、build123d | 是 | 孔阵列、圆角、精确实体 | AI 修改参数并重建模型 |
| build123d-mcp | MCP 服务 | 210 | Apache-2.0 | Python、build123d、MCP 客户端 | 是 | 测量尺寸、检查壁厚和孔 | Agent 调用测量与渲染工具 |
| agentcad | CLI 与 MCP 服务 | 259 | Apache-2.0 | Python、build123d 或 CadQuery | 是 | 对比零件版本、本地预览 | Agent 调用 CLI 或 MCP |
| cascade-studio | Web 实时脚本建模 | 1,522 | MIT | 浏览器，本地构建用 Node.js | 是 | 轮廓拉伸、切孔、布尔运算 | 运行 AI 生成的 JavaScript |
| build123d-studio | 桌面 IDE 与 3D 视口 | 32 | Apache-2.0 | 桌面应用，首次启动联网配置 Python | 是 | 调试参数和检查实体 | 运行 AI 生成的 build123d 脚本 |

**模型密钥**　chili3d 的内置助手需要自备 LLM API Key。自部署 cadam 可能需要配置模型密钥和 Supabase。text-to-cad 的 Agent 以及连接 build123d-mcp、agentcad 的客户端若使用云模型，也可能需要配置密钥。运行下方纯 Python 示例无需模型密钥。

## 拉取与试用

在宿主机本目录打开 Windows PowerShell 5.1，确保 Git 可用，执行 `.\clone-repos.ps1`。脚本只拉取默认分支最近一次提交，跳过已有目录，不安装依赖。text-to-cad 较大，浅克隆仍需容纳工作树。每次运行重新生成 `clone-report.csv`，控制台显示含隐藏文件的各目录大小、合计 MiB 和 D 盘余量。跳过不代表仓库完整，失败后请先检查残留目录。

1. 先用 chili3d 体验浏览器交互建模，偏好脚本可试 cascade-studio。
2. 在已安装 build123d 的 Python 环境执行 `python .\examples\flange_demo_build123d.py`。同目录生成同名 STEP 与 STL。默认外径 120、厚 16、中心孔直径 40，直径 90 的分度圆上均布 6 个直径 9 的通孔，单位均为毫米。可用 build123d-studio 调参，或用 CadQuery 搭配 CQ-editor 尝试另一套 Python 工作流。
3. 试用 text-to-cad 或 cadam 做文本建模，再按需用 agentcad 比较版本、用 build123d-mcp 做几何检查。

## 不拉取的项目

- freecad-mcp 依赖 FreeCAD，openscad-mcp 和 OpenSCAD-MCP-Server 依赖 OpenSCAD，mcp-for-blender 依赖 Blender。
- Autocad-MCP 主要面向 AutoCAD。SolidWorks-MCP、fusion-cad-mcp 和 onshape-mcp 依赖商业软件或订阅服务。
