# 用 AI 改机箱与设计外壳

[返回首页](README.md) · [Dell 3501 选型与装配](projects/dell3501-mini-pc/README.md) · [Pill 试配卡规](projects/moondrop-pill-stand/README.md)

**第一次改件**，从模板 1、2、3 或 6 选一段，将每个 `【填空】` 替换为实测值或要求，未知项写“待测”。把模板 8 一起发给有本地文件权限的 AI。修改完成后用模板 4 验收，模板 5 做展示与比较，模板 7 准备发布。网页版 GPT、Claude 或 Gemini 无法直接读本地目录时，附上相关源码和脱敏尺寸表，要求它返回补丁与复验命令。

![从标定、指定版本到校验和试装的四步流程](docs/screenshots/ai_workflow_overview.png)

## 使用前先跑通基线

准备 Git、uv 和 PowerShell。在放项目的目录运行以下命令。已有仓库可以从 `uv venv` 开始，已有环境则先检查版本。

```powershell
git clone https://github.com/ignorance444/ai-cad-modeling-kit.git
cd ai-cad-modeling-kit
uv venv --python 3.12 .venv
$py = '.\.venv\Scripts\python.exe'
uv pip install --python $py "build123d==0.15.0" "nanocct==8.0.2.2" "lib3mf==2.5.0" "trimesh==5.2.6" numpy scipy matplotlib pillow
& $py -B -c "import build123d, nanocct, lib3mf, trimesh, numpy, scipy, matplotlib, PIL"
$case = 'projects\dell3501-mini-pc'
& $py -B "$case\v8_a1mini_refined\verify_exports.py"
& $py -B "$case\v9_unibody_standard\verify_exports.py"
```

- **先定边界**。让 AI 读取根目录和目标目录已有的 `AGENTS.md`（若存在）、[项目说明](projects/dell3501-mini-pc/README.md) 和 `git status --short`。没有 `AGENTS.md` 时，直接在对话指定可写目录、只读基线和验收标准。禁止上传私照、序列号、密钥和本机绝对路径。
- **先留副本**。新建一个未占用的父目录，例如在仓库根执行 `Copy-Item -LiteralPath $case -Destination 'projects\dell3501-fit01' -Recurse`。先确认目标不存在。保留里面两个版本的原目录名与同级关系，[共用 chassis.py](projects/dell3501-mini-pc/v8_a1mini_refined/chassis.py) 根据入口目录名切换参数。单独把 v9 改名会让分支选择失效。
- **分清验证范围**。默认回读预期为 v8 的 17 对、v9 的 37 对 STL + 3MF。缺少大装配 STEP 时 v9 会输出一条 SKIP。普通回读核查已有 CAD 记录，改几何后要在副本中用 `--rebuild` 重算。保留 Python 断言，勿用 `-O`。以下命令会重写副本内的导出物。

```powershell
$work = 'projects\dell3501-fit01'
& $py -B "$work\v8_a1mini_refined\verify_exports.py" --rebuild
if ($LASTEXITCODE -ne 0) { throw 'v8 校验失败，先检查第一处错误' }
& $py -B "$work\v9_unibody_standard\verify_exports.py" --rebuild
if ($LASTEXITCODE -ne 0) { throw 'v9 校验失败，暂不切片' }
```

**填写示例**。若显卡实测长 242 mm，请写“从挡板安装面到散热器最远端 242 mm，尾部另留 5 mm，供电插头朝上”。当前参考上限 236 mm，先让 AI 解释至少 6 mm 的长度差和另需的余量，再决定移动尾撑或加长外壳。

## 1 · 改显卡、电源或风扇兼容性

```text
在 projects/dell3501-mini-pc 的双版本副本【填空】中工作，主目标【填空：v8 或 v9】。
显卡从挡板基准量长×高×厚【填空】mm，槽数【填空】，供电方向与插头净空【填空】。
电源【填空：Flex ATX 1U / SFX】，外形、孔距、出线端和弯折余量【填空】。
风扇外框、厚度、孔距、排风方向【填空】，机身外尺寸上限【填空】mm。
先读 v8 的 hardware.py、chassis.py、features.py 和两版 verification.json。
以左前下角为原点，列出现有包络、目标包络、最小净空和冲突对，区分实测与推定。
如需扩大箱体，先给出最小增量和受影响的打印盘，未经确认不要缩放整机或移动主板基准。
联动修正尾撑、挡板、转接架、线缆路径、风道和风口统计。保留 SATA 抽出空间。
更新生成逻辑与对应断言，禁止只改 GPU_max 或生成后的 JSON。回报改动前后尺寸及复验结果。
```

## 2 · 用现货螺丝，防止顶穿硬盘 PCB

```text
在副本【填空】复用 v7 的五金适配思路。现货螺纹与长度【填空】，头型、头径、头高【填空】，
螺母对边和厚度【填空】，硬盘与电源原厂孔允许旋入深度【填空】mm，最小剩余壁厚【填空】。
读 fasteners.py 和 verification.json 的 joints/BOM，先按头型统一计长基准，沉头计入头部。
逐孔计算有效旋入量 = 头下可用长度 − 压紧路径厚度，计入垫片、沉孔与尺寸公差。
原厂盲孔单列最坏情况，核对末端到 PCB 距离。孔深未知就列为待测，禁止默认加深沉孔。
过长优先换短螺丝或加垫。仅在啮合不足且底壁够厚时加深沉孔，再算一次穿透风险。
非原厂孔按双薄螺母同杆对齐设计共槽，参考 2×1.8 mm、槽深 4.2 mm，留足侧装通道。
输出逐孔 ID、头型、长度、啮合、余量和采购汇总，先导出一个最薄壁孔位试块。
```

## 3 · 把大板拆到 A1 mini 的 180 × 180 mm 热床

```text
只改【填空】副本，将【填空：零件名与尺寸】分盘。可用热床【填空】mm，喷嘴、层高和材料【填空】。
参照 v8 的 chassis.py、exporting.py 与 plates/README_PLATES.md，禁止简单一刀切后胶粘。
按 180×180 床每边留 2 mm、件间至少 4 mm 起算，逐盘检查旋转后的真实范围与禁印区。
避开孔中心、卡扣、热区和高载荷点。大板采用阶梯企口 + 定位凸榫，保留可拆整片挡板。
可从搭接 13.9 mm、键 4×8×3.2 mm、键槽每侧放 0.20 mm 试起，检查滑合方向和锁紧空间。
先给三档企口试条与装配顺序。确认后按颜色分盘，标注朝上轴、包络、桥接和局部支撑。
输出每盘同名 STL/3MF，验证所有设计恰好覆盖一次，并标明蜂窝罩和盲盖二选一。
```

## 4 · 跑全量工程校验

```text
目标为【填空：双版本副本路径】，新增禁入区【填空】，悬挑阈值【填空：如 45° / 55°】。
保存改前基线，依次运行 v8、v9 的 verify_exports.py --rebuild，保留完整日志与退出码。
回读每对 STL/3MF，检查单位、轴向、贴床、数量、正体积、水密性和法线绕向。
开放边、非流形边、零长边、退化面、lib3mf 严格读取警告均须为 0，核对 GLB 与五金数。
主动排风和盲盖分开计算，包围盒初筛后对候选实体布尔求交，最大交量目标 0.0 mm³。
拆左下挡板和前耳锁紧件后，沿 −X 连续扫掠含盘、托盘、耳和底部螺头的包络，目标 0.0 mm³。
另做悬挑检测，按打印朝向排除首层，角度从竖直壁算起，按阈值报告面积、位置及桥接跨度。
逐项列实测值、阈值、证据文件与失败对象。现有脚本未覆盖的项目另写检查或标记未运行。
禁止用旧 JSON 冒充重算结果、放宽精度或删除断言来通过。失败时给最小复现命令。
```

## 5 · 做白黄影棚图，比较热、风道与薄板变形

```text
输入【填空：两版副本目录】，室温【填空】°C，CPU/GPU/PSU 损耗【填空】W，
风扇压流曲线或额定风量【填空】，显卡质量与载荷系数【填空】，材料和厚度【填空】。
用各版 reference_models 中带硬件的 GLB，统一相机、尺度和灯光，输出整机、企口、爆炸图与剖视。
PBR 材质用暖白主体和黄色功能件，粗糙度从 0.60 / 0.52 起试，三点布光、柔影，标明示意线束。
先检查 render_studio.py 的 v6 依赖。本仓库未附旧 studio.py、硬件场景和贴图。
缺失时用现有 GLB 和可用渲染器另写独立入口，注明外观差异，不抓取外部素材或冒充原图。
在副本运行 simulation/sim_structural_fea.py 和 sim_thermal_airflow.py，保留原始对照组。
输出盲盖与主动排风的仓温、壳温、后罩流量、整机新风、压降，以及两版层板挠度和应力。
检查能量平衡、网格收敛与接缝折减敏感性。列出输入、单位、图和 JSON 的相对路径。
区分简支薄板有限差分与真正的 FEA，注明缺少实测的边界条件，禁止把仓温写成芯片结温。
```

## 6 · 从零给另一台设备做外壳

```text
为【填空：设备型号】创建独立项目 projects/【填空】，不可覆盖 Dell 或 Pill。
附件有正视、侧视和接口照片，同平面标尺【填空】mm，卡尺复核尺寸【填空】，需避让区域【填空】。
先列测量表，用已知长度 ÷ 对应像素数计算 mm/px。每个平面独立标定，用第二个已知尺寸复核。
透视严重就要求补拍，孔深与背面结构必须实测。图中序列号、人脸和背景先脱敏，照片不入库。
建立基准面和孔中心坐标，区分净尺寸、单侧间隙和打印补偿。先导出带刻字的局部试配条。
用同批材料、朝向和切片参数试装。记录偏紧下界【填空】和偏松上界【填空】mm，
取中点打印，偏紧就抬高下界，偏松就降低上界，直到区间小于【填空】mm 或手感合适。
给出下一轮尺寸和参数差异，确认插线、散热与拆装后再生成整壳及校验报告。
```

## 7 · 准备 MakerWorld 打印配置与二创署名

```text
源几何【填空】，机型和喷嘴【填空】，材料与切片参数【填空】，原作者、作品链接和许可【填空】。
先对几何做严格回读。Python 导出的 3MF/STL 仅作原始模型，不得靠改名或伪造元数据提交。
用 Bambu Studio 打开，确认方向、机型、喷嘴、耗材、层高、墙层、填充、支撑与 Brim，
逐盘切片并检查预览，另存项目为【填空】_bambu可提交.3mf，保留原始几何与旧工程。
只读检查压缩包的 Metadata/project_settings.config、model_settings.config、slice_info.config、
plate_1.png 和 3D/3dmodel.model 内 Application、BambuStudio:3mfVersion，报告缺项。
若不能操作 Bambu Studio，明确哪些步骤需人工完成，禁止宣称已切片、已获审核或自行上传。
先确认再发布许可。二创选 Remix，附原作者、原链接、修改说明和许可，遵守非商用与相同方式共享等适用条件。
```

## 8 · 附在任一任务末尾的避坑约束

```text
唯一可写目录【填空】，只读基线【填空】，必须保留的接口和文件【填空】，交付上限【填空】MB。
先读适用的 AGENTS.md 和 README，检查工作区，保留已有改动。不覆盖历史版本，不提交、不推送。
保留双版本同级目录。先找生成器再改参数，联动检查布局、孔位、BOM、断言与说明，勿手改校验结果。
Windows 中文路径用 pathlib 与 rb/wb、read_bytes/write_bytes，3MF 用 ReadFromBuffer/WriteToBuffer。
文本显式 UTF-8。本项目 build123d 0.15 环境用 nanocct，无 OCP，勿照搬旧版 OCP 导入。
不要向仓库写入私照、缓存、密钥、绝对路径或大型装配 STEP。Dell 机箱禁用普通 PLA。
所有尺寸用 mm，体积用 mm³，说明公差是单侧还是总量。缺测量就标待测，不猜硬件安全限值。
最后列改动文件、命令、退出码、校验值、未运行项与下一次最小试打方案。
```

依赖与作品署名见 [ATTRIBUTION.md](ATTRIBUTION.md)。发布前分开核对 [脚本许可](LICENSE-MIT) 和 [模型许可范围](LICENSE)。
