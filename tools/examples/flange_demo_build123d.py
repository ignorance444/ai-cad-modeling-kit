"""参数化法兰盘示例。所有长度单位均为 mm。"""

from pathlib import Path

from build123d import (
    BuildPart, Cylinder, GeomType, Hole, PolarLocations,
    chamfer, export_step, export_stl, fillet,
)


def make_flange(
    outer_diameter=120.0,
    thickness=16.0,
    bore_diameter=40.0,
    bolt_circle_diameter=90.0,
    bolt_hole_diameter=9.0,
    bolt_count=6,
    rim_radius=2.0,
    bore_chamfer=1.0,
):
    """外缘圆角、中心孔双面倒角，螺栓通孔沿分度圆均布。"""
    with BuildPart() as flange:
        Cylinder(radius=outer_diameter / 2, height=thickness)
        fillet(flange.edges().filter_by(GeomType.CIRCLE), radius=rim_radius)

        Hole(radius=bore_diameter / 2)
        bore_edges = [
            edge for edge in flange.edges().filter_by(GeomType.CIRCLE)
            if abs(edge.radius - bore_diameter / 2) < 1e-6
        ]
        chamfer(bore_edges, length=bore_chamfer)

        with PolarLocations(radius=bolt_circle_diameter / 2, count=bolt_count):
            Hole(radius=bolt_hole_diameter / 2)

    return flange.part


if __name__ == "__main__":
    part = make_flange()
    script = Path(__file__)
    export_step(part, str(script.with_suffix(".step")))
    export_stl(part, str(script.with_suffix(".stl")))
