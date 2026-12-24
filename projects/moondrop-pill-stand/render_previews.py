"""从导出的 STL 生成紧凑、清晰的多角度阴影渲染预览图（供肉眼验收与 MakerWorld 展示参考）。"""

from pathlib import Path
import numpy as np
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection


def render_view(ax, mesh, elev, azim, title, color=(0.95, 0.94, 0.91), zoom=0.39, engraving=False, focus=None):
    verts = mesh.vertices
    faces = mesh.faces
    tris = verts[faces]
    normals = mesh.face_normals
    ld1 = np.array([0.45, -0.75, 0.65], dtype=float)
    ld1 /= np.linalg.norm(ld1)
    ld2 = np.array([-0.55, 0.50, 0.45], dtype=float)
    if elev < 0:
        ld1[2], ld2[2] = -0.98, -0.65
    ld2 /= np.linalg.norm(ld2)
    diff1 = np.clip(normals @ ld1, 0.0, 1.0)
    diff2 = np.clip(normals @ ld2, 0.0, 1.0)
    shade = np.clip(0.30 + 0.55 * diff1 + 0.22 * diff2, 0.16, 1.0)
    if not engraving:
        # 正交视图仅绘制朝向镜头的面，减少背面遮挡。
        el, az = np.deg2rad([elev, azim])
        eye = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    if focus is not None:
        key = np.array([np.sign(focus[0]) * 0.68, -0.42, 0.7])
        half = eye + key / np.linalg.norm(key)
        highlight = np.clip(normals @ (half / np.linalg.norm(half)), 0, 1) ** 28
        shade = np.clip(0.24 + 0.51 * np.maximum(0, normals @ key) + 0.19 * diff2
                        + 0.25 * highlight, 0, 1)
    if not engraving:
        visible = normals @ eye > 0
        tris, shade = tris[visible], shade[visible]
    if engraving:
        # 加深凹刻底面的阴影，方便俯视辨认。
        shade[(normals[:, 2] > 0.99) & (mesh.triangles_center[:, 2] < mesh.bounds[1, 2] - 0.1)] *= 0.45
    face_colors = np.column_stack([
        shade * color[0],
        shade * color[1],
        shade * color[2],
        np.ones(len(shade)),
    ])
    poly = Poly3DCollection(tris, facecolors=face_colors, edgecolors="none", antialiaseds=False)
    ax.add_collection3d(poly)

    bmin, bmax = mesh.bounds
    center = (bmin + bmax) / 2.0 if focus is None else focus
    span = float(np.max(bmax - bmin)) * zoom
    ax.set_xlim(center[0] - span, center[0] + span)
    ax.set_ylim(center[1] - span, center[1] + span)
    ax.set_zlim(center[2] - span * 0.68, center[2] + span * 0.68)
    ax.set_box_aspect((1, 1, 0.68))
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    ax.set_title(title, fontsize=12, fontweight="bold", pad=2, color="#222222")


def check_stand_overhangs(mesh, above_bed):
    """按默认支架的中段边界、球心高度及后孔局部坐标分区，跨度取面片顶点投影。"""
    x, y, z = mesh.triangles_center.T
    ends = (np.abs(x) > 27.2) & (z < 24.1)
    tilt = np.deg2rad(10.0)
    slot_z = y * np.sin(tilt) + (z - 24.1) * np.cos(tilt)
    roof = (np.abs(x + 1.5) <= 14) & (y > 17) & (slot_z > 0) & (slot_z <= 6.00001)
    flat = roof & (np.abs(slot_z - 6) < 1e-5)
    regions = (("左半球下缘", ends & (x < 0)), ("右半球下缘", ends & (x > 0)),
               ("孔顶直桥", flat), ("孔顶左过渡", roof & ~flat & (x < -1.5)),
               ("孔顶右过渡", roof & ~flat & (x >= -1.5)), ("其他", ~(ends | roof)))
    bed = np.max(np.abs(mesh.triangles[:, :, 2]), axis=1) < 1e-5
    contact = mesh.submesh([bed], append=True)
    if contact.body_count != 1:
        raise ValueError("主支架贴床面不连续")
    angles = np.degrees(np.arcsin(np.clip(-mesh.face_normals[:, 2], -1, 1)))
    print(f"连续贴床面积 {contact.area:.2f} mm²，端部下缘最大悬空角 {angles[ends & above_bed].max():.3f}°")
    for limit in (45, 55):
        over = above_bed & (angles > limit)
        for name, region in regions:
            mask = region & over
            detail = ""
            if mask.any():
                pts = mesh.triangles[mask].reshape(-1, 3)
                detail = (f"，角度 {angles[mask].min():.3f}~{angles[mask].max():.3f}°，"
                          f"XYZ {pts.min(axis=0).round(3)} 至 {pts.max(axis=0).round(3)}，"
                          f"X 跨度 {np.ptp(pts[:, 0]):.3f} mm")
            print(f"{name} >{limit}°: {mesh.area_faces[mask].sum():.2f} mm²{detail}")
        print(f"孔顶合计 >{limit}°: {mesh.area_faces[over & roof].sum():.2f} mm²")
        if limit == 55 and np.any(over & ends):
            raise ValueError("两端下缘仍有超过 55° 的悬空")


def check_stl(path):
    with open(path, "rb") as f:
        mesh = trimesh.load(f, file_type="stl")
    print(
        f"{path.name}: watertight={mesh.is_watertight}, "
        f"winding_consistent={mesh.is_winding_consistent}, "
        f"faces={len(mesh.faces)}, extents={np.round(mesh.extents, 2)}, "
        f"bounds_z={np.round(mesh.bounds[:, 2], 4)}"
    )

    # 验证非流形/开放边数量
    edges_sorted = np.sort(mesh.edges, axis=1)
    _, counts = np.unique(edges_sorted, axis=0, return_counts=True)
    open_edges = int(np.sum(counts == 1))
    nonmanifold_edges = int(np.sum(counts > 2))
    zero_edges = np.count_nonzero(edges_sorted[:, 0] == edges_sorted[:, 1])
    degenerate = np.count_nonzero(2 * mesh.area_faces < 1e-12)
    print(f"网格边检查: open_edges={open_edges}, nonmanifold_edges={nonmanifold_edges}, "
          f"zero_length_edges={zero_edges}, degenerate_faces={degenerate}")

    if (not mesh.is_watertight or not mesh.is_winding_consistent or abs(mesh.bounds[0, 2]) > 1e-5
            or open_edges or nonmanifold_edges or zero_edges or degenerate):
        raise ValueError(f"{path.name} 网格或贴床检查失败")

    # 按面片重心排除首层。悬空角从竖直壁起算，水平向下为 90°。
    above_bed = mesh.triangles_center[:, 2] > 0.2
    for angle in (45, 55):
        mask = above_bed & (mesh.face_normals[:, 2] < -np.cos(np.deg2rad(90 - angle)))
        area = mesh.area_faces[mask].sum()
        print(f"悬空 >{angle}°: {area:.2f} mm²，占总面积 {area / mesh.area:.3%}，"
              f"面片 {mask.sum()}/{len(mask)} ({mask.mean():.2%})")
    if path.stem == "moondrop_pill_stand":
        check_stand_overhangs(mesh, above_bed)
    return mesh


def main():
    d = Path(__file__).resolve().parent
    mesh = check_stl(d / "moondrop_pill_stand.stl")

    fig = plt.figure(figsize=(13, 8.2), facecolor="#eceff3")
    views = [
        (22, -52, "Front-3/4 Isometric (Hero View)"),
        (8, -90,  "Front View (Open Window)"),
        (14, 90,  "Rear View (USB-C + LED Slot)"),
        (8, 0,    "Right Side View (End Profile)"),
    ]
    for i, (elev, azim, title) in enumerate(views, 1):
        ax = fig.add_subplot(2, 2, i, projection="3d", facecolor="#eceff3")
        ax.set_proj_type("ortho")
        render_view(ax, mesh, elev, azim, title, zoom=0.34)

    fig.suptitle("Moondrop Pill Desktop Stand v5 — Multi-Angle CAD Preview", fontsize=14, fontweight="bold", y=0.97)
    plt.subplots_adjust(left=0.02, right=0.98, top=0.92, bottom=0.02, wspace=0.04, hspace=0.08)
    out_png = d / "preview_multi_angle.png"
    fig.savefig(out_png, dpi=150, facecolor="#eceff3")
    plt.close(fig)
    print(f"已保存预览图: {out_png}")

    fig, axes = plt.subplots(1, 2, figsize=(12, 6.5), subplot_kw={"projection": "3d"},
                             facecolor="#e8edf2")
    for ax, sign, title in zip(axes, (-1, 1), ("Left corner", "Right corner")):
        ax.set_facecolor("#e8edf2")
        ax.set_proj_type("ortho")
        render_view(ax, mesh, 21, -90 - sign * 38, title, color=(0.86, 0.92, 0.97),
                    zoom=0.145, focus=(sign * 44, 2, 25))
    fig.suptitle("Moondrop Pill v5  /  Opening detail", fontsize=16, fontweight="bold", y=0.98)
    fig.subplots_adjust(left=0.015, right=0.985, top=0.87, bottom=0.02, wspace=0.02)
    out_detail = d / "preview_corner_closeup.png"
    fig.savefig(out_detail, dpi=150)
    plt.close(fig)
    print(f"已保存开口特写: {out_detail}")

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.6), subplot_kw={"projection": "3d"},
                             facecolor="#e8edf2")
    for ax, (elev, azim, title) in zip(axes, (
        (-90, -90, "Bottom view  /  Continuous bed contact"),
        (-32, -58, "Underside  /  Skirt and end profile"),
    )):
        ax.set_facecolor("#e8edf2")
        ax.set_proj_type("ortho")
        render_view(ax, mesh, elev, azim, title, color=(0.42, 0.74, 0.98), zoom=0.365)
    fig.suptitle("Moondrop Pill v5  /  Flat base", fontsize=16, fontweight="bold", y=0.97)
    fig.subplots_adjust(left=0, right=1, top=0.85, bottom=0, wspace=0)
    out_bottom = d / "preview_bottom_view.png"
    fig.savefig(out_bottom, dpi=150)
    plt.close(fig)
    print(f"已保存底面预览: {out_bottom}")

    for name, elev, title in (
        ("fit_gauge", 54, "Single Fit Gauge v5  /  Ø39.80 mm  /  Flat on bed  /  6 mm"),
        ("fit_set", 90, "Fit Set v5  /  Inner diameters  39.4 · 39.6 · 39.8 · 40.0 mm"),
    ):
        gmesh = check_stl(d / f"moondrop_pill_{name}.stl")
        fig2 = plt.figure(figsize=(8, 8 if name == "fit_set" else 6), facecolor="#eceff3")
        ax2 = fig2.add_subplot(1, 1, 1, projection="3d", facecolor="#eceff3")
        ax2.set_proj_type("ortho")
        render_view(ax2, gmesh, elev, -90, title, color=(0.76, 0.90, 0.84),
                    zoom=0.37, engraving=name == "fit_set")
        fig2.subplots_adjust(left=0, right=1, top=0.92, bottom=0.01)
        out_g = d / f"preview_{name}.png"
        fig2.savefig(out_g, dpi=140, facecolor="#eceff3")
        plt.close(fig2)
        print(f"已保存卡规预览: {out_g}")


if __name__ == "__main__":
    main()
