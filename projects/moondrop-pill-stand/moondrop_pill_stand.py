"""水月雨 (Moondrop) Pill 音乐胶囊 桌面支架外壳 v5 —— 全参数化 build123d 建模脚本。

设计要点：
1. 采用纯解析 B-Rep 胶囊体（精确圆柱 + 半球 revolve），彻底消除非均匀缩放造成的微缝与非流形边，保证 100% 水密 (watertight)。
2. 开口侧面采用相切大圆弧，内外沿及支撑块外棱倒圆。
3. 腰圆底裙从热床托住两端半球下缘，保留上方圆润轮廓。
4. 标志性前低后高圆角支撑底座与胶囊前后缘严丝合缝过渡，后墙内嵌宽圆角 USB-C + 指示灯一体化开孔（放着即可充电）。
5. 同步生成平躺的 6 mm 厚单卡规和四档试装套件，先试中段松紧再打印整件。

坐标系：
- X：胶囊长度方向（左右对称，中心 X=0）
- Y：前后方向（-Y 朝向使用者/敞开窗，+Y 朝后/充电口）
- Z：竖直向上（Z=0 为桌面/打印热床）

尺寸来源与校准提醒：
- 初版卡规 39.2 mm 撑开、40.2 mm 偏松，沿用 v4 实测配合内径 39.80 mm。
- 长度独立留量，实物试装时另查 REVOLVE 端钮转动空间。
"""

from math import cos, radians, sin, sqrt, tan
from pathlib import Path
import struct

import lib3mf
from build123d import (
    Align,
    Axis,
    Box,
    BuildPart,
    BuildSketch,
    Circle,
    Compound,
    Cylinder,
    FontStyle,
    Location,
    Locations,
    Mesher,
    Mode,
    Plane,
    Rotation,
    Polygon,
    SlotOverall,
    Sphere,
    Text,
    Unit,
    chamfer,
    export_step,
    extrude,
    fillet,
)

# ==================== 1. 核心参数（单位：mm / 度） ====================
# 耳机仓包络尺寸（按胶囊圆柱近似：建议卡尺实测后修改）
CASE_TOTAL_LENGTH = 89.0     # 胶囊总长度（含一侧端帽/旋钮凸起）
CASE_DIAMETER = 39.3         # 中段建模基准，结合卡规试装选定

# 配合公差与壳体结构
FIT_CLEARANCE = 0.25         # 径向单边间隙
LENGTH_CLEARANCE = 0.6       # 两端各自留量，避让 REVOLVE 旋钮
GAUGE_INNER_DIAS = (39.4, 39.6, 39.8, 40.0)
GAUGE_HEIGHT = 6.0
GAUGE_WALL = 3.0
WALL_THICKNESS = 3.2         # 胶囊外包壳壁厚（PLA/PETG 刚性好、手感扎实）
BASE_BOTTOM_THICKNESS = 4.2  # 胶囊最低外缘到底面 Z=0 的最小支撑高度
TILT_DEG = 10.0              # 敞开正面略微后仰角度（既美观又便于单手取放）

# 标志性平直底座与前后圆角护翼（参考图 3 造型语言）
BASE_EXTRA_LENGTH = 4.0      # 底座比胶囊直线段每侧多延展 2 mm（保留半球端头优雅悬挑）
FRONT_FOOT_EXTRA_Y = 3.2     # 前挡唇相对外包壳前缘再向外探出距离
BACK_FOOT_EXTRA_Y = 2.8      # 后靠墙相对外包壳后缘再向外探出距离
FRONT_LIP_HEIGHT = 17.0      # 前挡唇高度（从 Z=0 起算，托住下半缘且不挡透明窗）
BACK_WALL_HEIGHT = 33.0      # 后靠支撑块高度（从 Z=0 起算，稳固防后翻）
FOOT_TOP_FILLET = 3.2        # 前后支撑块顶部圆角半径
RIM_RADIUS = 1.2             # 内外沿、前唇和支撑块左右立棱共用圆角
UPPER_RADIUS = 6.0           # 顶沿至斜侧沿
LOWER_RADIUS = 5.0           # 斜侧沿至前唇
BOTTOM_CHAMFER = 0.8         # 底面贴床边防象脚倒角高度
SKIRT_ANGLE = 48.0           # 从半球最低点量起，留 3° 余量覆盖交线处的网格离散误差

# 后部 Type-C 充电口 + 指示灯一体化圆角拱孔
USB_SLOT_WIDTH = 28.0        # 同时避让加厚 Type-C 插头护套与旁边指示灯
USB_SLOT_HEIGHT = 12.0       # 上下开口高度
USB_SLOT_OFFSET_X = -1.5     # 略向指示灯侧微调

# 前部敞开切口（控制抱持感与外观顺滑度）
FRONT_CUT_ANGLE_DEG = 20.0   # 正面开口倾角（相对水平略上仰，干净利落无脆弱尖角）
FRONT_CUT_LOWER_Z = -4.2     # 开口下缘相对胶囊中心的 Z 偏移（负数=露出更多前窗）
TOP_RETAIN_Z = 15.5          # 顶部后缘保留高度（相对胶囊中心，提供温和限位但不遮挡）

# 网格导出精度（高细分，曲面丝滑）
STL_LINEAR_TOL = 0.03
STL_ANGULAR_TOL = 0.10


# ==================== 2. 几何辅助函数 ====================
def _make_capsule(length: float, diameter: float):
    """生成沿 X 轴放置、中心在原点的纯解析 B-Rep 胶囊实体（圆柱 + 双半球）。"""
    r = diameter / 2.0
    straight_len = max(1.0, length - 2.0 * r)
    cyl = Location((0, 0, 0)) * Rotation(0, 90, 0) * Cylinder(
        radius=r,
        height=straight_len,
        align=(Align.CENTER, Align.CENTER, Align.CENTER),
    )
    left_s = Location((-straight_len / 2.0, 0, 0)) * Sphere(radius=r)
    right_s = Location((straight_len / 2.0, 0, 0)) * Sphere(radius=r)
    return cyl + left_s + right_s


def _write_binary_stl(shape, path: Path, linear_tol: float, angular_tol: float):
    """Python 二进制直写 STL，规避 Windows 中文路径导致的 OCCT 写盘问题。"""
    verts, tris = shape.tessellate(tolerance=linear_tol, angular_tolerance=angular_tol)
    # STL 存储单精度坐标，切点处不同的双精度顶点写盘后可能重合。
    point = struct.Struct("<3f")
    # 相邻曲面在刻字边界可能有数值微差，先共享同一坐标再转单精度。
    shared = {}
    coords = []
    for v in verts:
        key = (round(v.X, 5), round(v.Y, 5), round(v.Z, 5))
        coords.append(shared.setdefault(key, point.unpack(point.pack(v.X, v.Y, v.Z))))
    written = 0
    with open(path, "wb") as f:
        header = b"Moondrop Pill Desktop Stand v5 (build123d)"
        f.write(header.ljust(80, b" "))
        f.write(struct.pack("<I", 0))
        for i0, i1, i2 in tris:
            if i0 == i1 or i1 == i2 or i0 == i2:
                continue
            v0, v1, v2 = coords[i0], coords[i1], coords[i2]
            ux, uy, uz = (b - a for a, b in zip(v0, v1))
            vx, vy, vz = (b - a for a, b in zip(v0, v2))
            nx = uy * vz - uz * vy
            ny = uz * vx - ux * vz
            nz = ux * vy - uy * vx
            ln = (nx * nx + ny * ny + nz * nz) ** 0.5
            if ln < 1e-12:
                continue
            f.write(struct.pack("<12fH", nx / ln, ny / ln, nz / ln, *v0, *v1, *v2, 0))
            written += 1
        f.seek(80)
        f.write(struct.pack("<I", written))
    print(f"{path.name}: 写入 {written} 面，跳过 {len(tris) - written} 个退化三角形")


def _export_3mf(shape, path: Path, part_name: str, title: str):
    m = Mesher(unit=Unit.MM)
    m.add_shape(
        shape,
        linear_deflection=STL_LINEAR_TOL,
        angular_deflection=STL_ANGULAR_TOL,
        part_number=part_name,
    )
    m.add_meta_data(
        name_space="MakerWorld",
        name="Title",
        value=title,
        metadata_type="xs:string",
        must_preserve=False,
    )
    m.write(str(path))

    model = lib3mf.get_wrapper().CreateModel()
    reader = model.QueryReader("3mf")
    reader.ReadFromFile(str(path))
    objects = model.GetMeshObjects()
    count = 0
    while objects.MoveNext():
        mesh = objects.GetCurrentMeshObject()
        if not mesh.IsValid() or not mesh.IsManifoldAndOriented():
            raise ValueError(f"{path.name}: 3MF 网格无效或非有向流形")
        count += 1
    if not count or reader.GetWarningCount():
        raise ValueError(f"{path.name}: 3MF 网格数 {count}，警告 {reader.GetWarningCount()}")
    print(f"{path.name}: lib3mf 回读通过，{count} 个有效有向流形网格，0 警告")


# ==================== 3. 主支架建模 ====================
def build_stand():
    """构建水月雨 Pill 桌面支架外壳 v5 实体。"""
    inner_d = CASE_DIAMETER + 2.0 * FIT_CLEARANCE
    inner_l = CASE_TOTAL_LENGTH + 2.0 * LENGTH_CLEARANCE
    outer_d = inner_d + 2.0 * WALL_THICKNESS
    outer_l = inner_l + 2.0 * WALL_THICKNESS

    r_out = outer_d / 2.0
    straight_len = max(12.0, inner_l - inner_d)
    base_len = straight_len + BASE_EXTRA_LENGTH

    # 胶囊中心 Z：保证外底高于热床，留足平整底板支撑
    case_z = r_out + (BASE_BOTTOM_THICKNESS - WALL_THICKNESS)
    case_loc = Location((0, 0, case_z)) * Rotation(-TILT_DEG, 0, 0)

    front_y = -(r_out + FRONT_FOOT_EXTRA_Y)
    back_y = +(r_out + BACK_FOOT_EXTRA_Y)
    base_depth = back_y - front_y
    base_yc = (front_y + back_y) / 2.0

    # 1) 完整平滑外胶囊壳（左右端头纯半球悬挑，对称无突兀管 stub）
    shell = case_loc * _make_capsule(outer_l, outer_d)

    # 2) 标志性平直底座（一体式平底 + 前低后高圆角支撑块）
    base_core_h = 11.0
    base = Location((0, base_yc, base_core_h / 2.0)) * Box(base_len, base_depth, base_core_h)

    # 前低支撑块（顶部前后棱圆角，呈现柔和注塑感）
    front_d = abs(front_y) - 6.0
    front_yc = front_y + front_d / 2.0
    front_block = Location((0, front_yc, FRONT_LIP_HEIGHT / 2.0)) * Box(base_len, front_d, FRONT_LIP_HEIGHT)
    top_fe = [
        e for e in front_block.edges()
        if abs(e.bounding_box().min.Z - FRONT_LIP_HEIGHT) < 0.05
        and abs(e.bounding_box().max.Z - FRONT_LIP_HEIGHT) < 0.05
        and abs(e.center().Y - front_y) < 0.5
    ]
    if top_fe:
        front_block = fillet(top_fe, radius=FOOT_TOP_FILLET)
    base = base + front_block

    # 后高支撑块（托稳胶囊背面，内含充电口区域）
    back_d = back_y - 4.0
    back_yc = back_y - back_d / 2.0
    back_block = Location((0, back_yc, BACK_WALL_HEIGHT / 2.0)) * Box(base_len, back_d, BACK_WALL_HEIGHT)
    top_be = [
        e for e in back_block.edges()
        if abs(e.bounding_box().min.Z - BACK_WALL_HEIGHT) < 0.05
        and abs(e.bounding_box().max.Z - BACK_WALL_HEIGHT) < 0.05
        and abs(e.center().Y - back_y) < 0.5
    ]
    if top_be:
        back_block = fillet(top_be, radius=FOOT_TOP_FILLET)
    base = base + back_block

    # 3) 在胶囊局部 YZ 平面还原原斜切线、侧边和顶沿的交点，圆弧相切后一次贯穿。
    angle = radians(FRONT_CUT_ANGLE_DEG)
    offset = 3.5
    lower_y = offset * cos(angle)
    lower_z = FRONT_CUT_LOWER_Z + offset * sin(angle)
    upper_y = (offset - (TOP_RETAIN_Z - FRONT_CUT_LOWER_Z) * sin(angle)) / cos(angle)
    reach = outer_d + 40.0
    with BuildSketch(Plane.YZ) as opening:
        Polygon((-reach, FRONT_CUT_LOWER_Z - reach * tan(angle)),
                (lower_y, lower_z), (upper_y, TOP_RETAIN_Z),
                (reach, TOP_RETAIN_Z), (reach, reach), (-reach, reach), align=None)
        fillet([v for v in opening.vertices() if abs(v.X - upper_y) < 1e-5], radius=UPPER_RADIUS)
        fillet([v for v in opening.vertices() if abs(v.X - lower_y) < 1e-5], radius=LOWER_RADIUS)
    cutter = case_loc * extrude(opening.sketch, amount=outer_l / 2 + 20, both=True)

    # 4) 用胶囊半径和切面共同定位沿口，排除圆弧间的相切接缝。
    def round_rim(part, radius, label):
        def on_rim(point):
            dx = max(0.0, abs(point.X) - straight_len / 2)
            distance = sqrt(dx**2 + point.Y**2 + (point.Z - case_z)**2)
            return abs(distance - radius) < 1e-4 and cutter.distance_to(point) < 1e-4

        edges = [e for e in part.edges() if on_rim(e @ 0.5)]
        # 顶、前直段各一条，两端各含五段（顶沿、上弧、斜边、下弧、前沿）。
        if len(edges) != 12:
            raise ValueError(f"{label}选边不完整，找到 {len(edges)} 条")
        rounded = fillet(edges, radius=RIM_RADIUS)
        print(f"{label}倒圆成功 {len(edges)} 条，R{RIM_RADIUS} mm")
        return rounded

    print(f"YZ 开口相切圆弧：上拐角 R{UPPER_RADIUS} mm，下拐角 R{LOWER_RADIUS} mm")
    # 在合并支撑块前保持外圈完整，使圆角连续通过两侧前唇交界。
    shell = round_rim(shell - cutter, r_out, "外沿")
    base = base - cutter
    # 前后底边倒角水平退让略小于高度，避免离散后出现超过 45° 的面片。
    bottom_edges = [e for e in base.edges().filter_by(Axis.X)
                    if abs(e.center().Z) < 1e-5]
    base = chamfer(bottom_edges, length=0.95 * BOTTOM_CHAMFER, length2=BOTTOM_CHAMFER,
                   reference=base.faces().sort_by(Axis.Z)[0])
    sides = [e for e in base.edges().filter_by(Axis.Z)
             if min(abs(e.center().Y - y) for y in (front_y, back_y)) < 0.01]
    lip = [e for e in base.edges() if e.center().Y < -r_out + WALL_THICKNESS
           and cutter.distance_to(e @ 0.5) < 1e-4]
    if len(sides) != 4 or len(lip) != 3:
        raise ValueError("支撑块竖棱或前唇选边不完整")
    base = fillet(sides + lip, radius=RIM_RADIUS)
    print(f"支撑块竖棱 {len(sides)} 条、前唇 {len(lip)} 条倒圆成功，R{RIM_RADIUS} mm")

    # 腰圆两端与半球同轴。顶面埋入外壳 0.5 mm，先并后挖，内腔不变。
    skirt_r = r_out * sin(radians(SKIRT_ANGLE))
    join_z = case_z - r_out * cos(radians(SKIRT_ANGLE))
    skirt = extrude(SlotOverall(straight_len + 2 * skirt_r, 2 * skirt_r), amount=join_z + 0.5)
    bed = skirt.faces().sort_by(Axis.Z)[0]
    skirt = chamfer(bed.edges(), length=0.4, length2=0.5, reference=bed)
    base = base + skirt
    print(f"底裙：直段 {straight_len:.2f} mm，端部 R{skirt_r:.3f} mm，交线 Z={join_z:.3f} mm")

    # 5) 扣除纯解析胶囊内腔后倒内沿，避免前唇填回圆角。
    cavity = case_loc * _make_capsule(inner_l, inner_d)
    body = round_rim((shell + base) - cavity, inner_d / 2, "内沿")

    # 6) 保持 28 × 12 外廓，减小底角补偿，让 45° 斜肩更早起坡。
    usb_plane = Plane.XZ.offset(-(outer_d + 30.0))
    r = 2.0
    h = USB_SLOT_HEIGHT / 2
    bottom = USB_SLOT_WIDTH / 2 + sqrt(2) * r
    top = bottom - USB_SLOT_HEIGHT
    with BuildPart() as usb_builder:
        with BuildSketch(usb_plane) as slot:
            with Locations((USB_SLOT_OFFSET_X, 0)):
                Polygon((-bottom, -h), (bottom, -h), (top, h), (-top, h))
            fillet([v for v in slot.vertices() if v.Y < 0], radius=r)
            fillet([v for v in slot.vertices() if v.Y > h - 0.01], radius=RIM_RADIUS)
        extrude(amount=outer_d + 60.0)
    body = body - (case_loc * usb_builder.part)

    return body, {
        "inner_l": inner_l,
        "inner_d": inner_d,
        "outer_l": outer_l,
        "outer_d": outer_d,
        "straight_len": straight_len,
        "base_len": base_len,
        "case_z": case_z,
    }


def build_fit_gauge(inner_d=None):
    """在 XY 平面绘制 C 环，整片平底贴床，开口朝 -Y。"""
    if inner_d is None:
        inner_d = CASE_DIAMETER + 2.0 * FIT_CLEARANCE
    outer_d = inner_d + 2.0 * GAUGE_WALL
    with BuildPart() as g:
        with BuildSketch(Plane.XY):
            Circle(radius=outer_d / 2.0)
            Circle(radius=inner_d / 2.0, mode=Mode.SUBTRACT)
        extrude(amount=GAUGE_HEIGHT)
        with Locations((0, -outer_d / 2, GAUGE_HEIGHT / 2)):
            Box(inner_d * 0.76, outer_d * 0.72, GAUGE_HEIGHT + 2, mode=Mode.SUBTRACT)
    return g.part


def _marked_gauge(inner_d):
    # 标记台从床面起，避开内圆。顶面下刻 0.6 mm（0.2 mm 层高的三层）。
    y = inner_d / 2 + 3.7
    gauge = build_fit_gauge(inner_d) + Location((0, y, GAUGE_HEIGHT / 2)) * Box(16, 7, GAUGE_HEIGHT)
    label = Text(f"{inner_d:.1f}", font_size=7, font="Arial", font_style=FontStyle.BOLD)
    bb = label.bounding_box()
    if len(label.faces()) != 4 or bb.size.X > 15 or bb.size.Y > 6:
        raise ValueError(f"{inner_d:.1f} mm 刻字不完整或超出标记台")
    mark_loc = Location((-bb.center().X, y - bb.center().Y, GAUGE_HEIGHT - 0.6))
    marked = gauge - mark_loc * extrude(label, amount=1)
    if not marked.is_valid or marked.volume >= gauge.volume:
        raise ValueError(f"{inner_d:.1f} mm 卡规刻字失败")
    return marked


def build_fit_gauge_set():
    """从左到右、从上到下排列独立卡规，共用 Z=0 床面。"""
    pitch = max(GAUGE_INNER_DIAS) + 2 * GAUGE_WALL + 8
    return Compound(children=[
        Location(((i % 2 - 0.5) * pitch, (0.5 - i // 2) * pitch, 0)) * _marked_gauge(d)
        for i, d in enumerate(GAUGE_INNER_DIAS)
    ])


def main():
    out_dir = Path(__file__).resolve().parent
    stand, meta = build_stand()
    bb = stand.bounding_box()
    # OCCT 的曲面包围盒含公差余量，贴床高度取实际最低顶点。
    bed_z = stand.vertices().sort_by(Axis.Z)[0].Z
    if not stand.is_valid or len(stand.solids()) != 1 or abs(bb.min.Z) > 1e-5:
        raise ValueError("主支架必须是底面位于 Z=0 的单个有效实体")

    print("=== 水月雨 Pill 桌面支架外壳 v5 建模完成 ===")
    print(f"默认包络尺寸: 总长 {CASE_TOTAL_LENGTH} × 直径 {CASE_DIAMETER} mm (单边间隙 {FIT_CLEARANCE} mm)")
    print(f"内腔尺寸: 长 {meta['inner_l']:.2f} × 直径 {meta['inner_d']:.2f} mm | 壁厚 {WALL_THICKNESS} mm | 后仰 {TILT_DEG}°")
    print(f"支架包围盒: X={bb.size.X:.2f} × Y={bb.size.Y:.2f} × Z={bb.size.Z:.2f} mm | Z_min={bed_z:.4f} mm")
    print(f"实体体积: {stand.volume / 1000.0:.2f} cm³ | B-Rep 有效性: {stand.is_valid}")
    print(f"预计 PLA 重量(20% 填充约 0.55 系数估): ~{stand.volume / 1000.0 * 1.24 * 0.55:.1f} g")

    stand_step = out_dir / "moondrop_pill_stand.step"
    stand_stl = out_dir / "moondrop_pill_stand.stl"
    stand_3mf = out_dir / "moondrop_pill_stand.3mf"
    export_step(stand, str(stand_step))
    _write_binary_stl(stand, stand_stl, STL_LINEAR_TOL, STL_ANGULAR_TOL)
    _export_3mf(stand, stand_3mf, "moondrop_pill_stand", "Moondrop Pill Desktop Stand v5")
    print(f"已导出: {stand_step.name}, {stand_stl.name}, {stand_3mf.name}")

    for name, gauge, title in (
        ("moondrop_pill_fit_gauge", build_fit_gauge(), "Moondrop Pill Fit Gauge (6mm)"),
        ("moondrop_pill_fit_set", build_fit_gauge_set(), "Moondrop Pill Fit Gauge Set"),
    ):
        gbb = gauge.bounding_box()
        print(f"{name}: X={gbb.size.X:.2f} × Y={gbb.size.Y:.2f} × Z={gbb.size.Z:.2f} mm | Z_min={gbb.min.Z:.4f} mm | 体积={gauge.volume / 1000.0:.2f} cm³ | 有效性={gauge.is_valid}")
        export_step(gauge, str(out_dir / f"{name}.step"))
        _write_binary_stl(gauge, out_dir / f"{name}.stl", STL_LINEAR_TOL, STL_ANGULAR_TOL)
        _export_3mf(gauge, out_dir / f"{name}.3mf", name, title)
        print(f"已导出: {name}.step, {name}.stl, {name}.3mf")


if __name__ == "__main__":
    main()
