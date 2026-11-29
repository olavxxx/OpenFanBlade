"""Shared CAD, airfoil, lofting, and watertight manifold3d export helpers for Noctua A12x25 fan rotors."""

from __future__ import annotations

import json
from pathlib import Path
import manifold3d
import numpy as np
import trimesh

from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeSolid, BRepBuilderAPI_Sewing
from OCP.BRepLib import BRepLib
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.Geom import Geom_CylindricalSurface
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.gp import gp_Ax3, gp_Dir, gp_Pnt
from OCP.ShapeFix import ShapeFix_Face, ShapeFix_Solid
from OCP.TopoDS import TopoDS

from build123d import (
    Align,
    Axis,
    Cylinder,
    Face,
    Shape,
    Solid,
    Spline,
    Vector,
    Wire,
    export_step,
    export_stl,
    import_step,
)


ROOT = Path(__file__).resolve().parent.parent
STEP_PATH = ROOT / "MajorHardware_src_files" / "files" / "A12x25_Fan.STEP"
BUILD_DIR = ROOT / "build"
OUTPUT_DIR = ROOT / "output"


def load_hub_analysis() -> dict:
    path = BUILD_DIR / "hub_analysis.json"
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}. Run scripts/analyze_original.py first.")
    return json.loads(path.read_text(encoding="utf-8"))


def extract_canonical_hub(hub_info: dict) -> tuple[Solid, float, float]:
    """Import A12x25_Fan.STEP, align to canonical frame, and extract exact hub sleeve."""
    step_shape = import_step(STEP_PATH)

    # Compare STEP tessellated bbox extents against STL extents (BRepBndLib pads NURBS poles)
    tess_pts, _ = step_shape.tessellate(0.05)
    pts_arr = np.array([[p.X, p.Y, p.Z] for p in tess_pts])
    step_ext = np.sort(pts_arr.max(axis=0) - pts_arr.min(axis=0))
    stl_h = float(hub_info["total_height_mm"])
    stl_d_tip = 2.0 * float(hub_info["original_tip_radius_mm"])
    if abs(step_ext[0] - stl_h) > 0.05 or abs(step_ext[2] - stl_d_tip) > 0.15:
        raise RuntimeError(
            f"STEP extents {step_ext} do not match STL (h={stl_h:.2f}, D={stl_d_tip:.2f})"
        )
    bb_step = step_shape.bounding_box()

    cx, cz = hub_info["hub_center_stl_xz"]
    if abs(bb_step.size.Y - stl_h) < 0.1:
        step_center_x = 0.5 * (bb_step.min.X + bb_step.max.X)
        step_center_z = 0.5 * (bb_step.min.Z + bb_step.max.Z)
        if abs(step_center_x - cx) < 1.0 and abs(step_center_z - cz) < 1.0:
            tx, ty, tz = -cx, -bb_step.min.Y, -cz
        else:
            tx, ty, tz = -step_center_x, -bb_step.min.Y, -step_center_z
        canon_shape = step_shape.translate((tx, ty, tz)).rotate(Axis.X, 90.0)
    elif abs(bb_step.size.Z - stl_h) < 0.1:
        step_center_x = 0.5 * (bb_step.min.X + bb_step.max.X)
        step_center_y = 0.5 * (bb_step.min.Y + bb_step.max.Y)
        canon_shape = step_shape.translate((-step_center_x, -step_center_y, -bb_step.min.Z))
    else:
        raise RuntimeError(f"Unexpected STEP orientation, bbox size={bb_step.size}")

    best_face = None
    best_area = -1.0
    best_cyl = None
    for face in canon_shape.faces():
        adaptor = BRepAdaptor_Surface(face.wrapped)
        if adaptor.GetType() == GeomAbs_Cylinder:
            cyl = adaptor.Cylinder()
            rad = cyl.Radius()
            if 25.7 <= rad <= 26.1:
                area = face.area
                if area > best_area:
                    best_area = area
                    best_face = face
                    best_cyl = cyl

    if best_face is None or best_cyl is None:
        raise RuntimeError("No outer cylindrical hub face found near r=25.9 mm in STEP.")

    r_hub_out = float(best_cyl.Radius())
    loc = best_cyl.Location()
    if abs(loc.X()) > 1e-5 or abs(loc.Y()) > 1e-5:
        canon_shape = canon_shape.translate((-loc.X(), -loc.Y(), 0.0))

    bb_canon = canon_shape.bounding_box()
    z_top = float(bb_canon.max.Z)
    if abs(bb_canon.min.Z) > 1e-4:
        canon_shape = canon_shape.translate((0.0, 0.0, -bb_canon.min.Z))
        z_top = float(canon_shape.bounding_box().max.Z)

    cut_cyl = Cylinder(
        radius=r_hub_out,
        height=22.0,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    ).translate((0.0, 0.0, -2.0))

    algo = BRepAlgoAPI_Common(canon_shape.wrapped, cut_cyl.wrapped)
    algo.SetFuzzyValue(1e-4)
    algo.Build()
    if not algo.IsDone():
        raise RuntimeError("BRepAlgoAPI_Common failed while isolating hub.")

    hub_shape = Shape.cast(algo.Shape())
    hub_solids = hub_shape.solids()
    bb_hub = hub_shape.bounding_box()
    max_r_hub = max(abs(bb_hub.min.X), abs(bb_hub.max.X), abs(bb_hub.min.Y), abs(bb_hub.max.Y))

    if hub_shape.is_valid and len(hub_solids) == 1 and max_r_hub <= r_hub_out + 0.02:
        hub_solid = hub_solids[0]
        print(f"Exact STEP hub extracted: R={r_hub_out:.6f} mm, z_top={z_top:.4f} mm")
    else:
        print("WARNING: Exact STEP hub intersection failed validation, using fallback sleeve.")
        fb_core = Cylinder(radius=r_hub_out - 0.02, height=z_top, align=(Align.CENTER, Align.CENTER, Align.MIN))
        fb_outer = Cylinder(radius=r_hub_out, height=z_top - 1.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
        fb_inner = Cylinder(radius=r_hub_out - 0.6, height=z_top - 1.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
        hub_solid = (fb_core + (fb_outer - fb_inner)).solids()[0]

    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    step_hub_stl = BUILD_DIR / "step_hub_canonical.stl"
    export_stl(hub_solid, str(step_hub_stl), tolerance=0.005, angular_tolerance=0.05)

    hub_info["r_hub_out_step_mm"] = round(r_hub_out, 6)
    hub_info["step_hub_stl"] = str(step_hub_stl.relative_to(ROOT))
    (BUILD_DIR / "hub_analysis.json").write_text(json.dumps(hub_info, indent=2), encoding="utf-8")

    return hub_solid, r_hub_out, z_top


def naca4_section_2d(
    chord: float,
    camber: float,
    camber_pos: float,
    thickness_ratio: float,
    te_min: float,
    tubercle_delta: float = 0.0,
    n_pts_side: int = 30,
) -> tuple[np.ndarray, float]:
    """Generate 2D airfoil coordinates in local chord frame (x from -delta to chord, y camber/thick)."""
    c_eff = chord + tubercle_delta
    beta = np.linspace(0.0, np.pi, n_pts_side)
    xc = 0.5 * (1.0 - np.cos(beta))

    m = camber
    p = camber_pos
    yc = np.zeros_like(xc)
    dyc = np.zeros_like(xc)
    front = xc < p
    if m > 0.0:
        yc[front] = (m / (p**2)) * (2.0 * p * xc[front] - xc[front] ** 2)
        dyc[front] = (2.0 * m / (p**2)) * (p - xc[front])
        yc[~front] = (m / ((1.0 - p) ** 2)) * ((1.0 - 2.0 * p) + 2.0 * p * xc[~front] - xc[~front] ** 2)
        dyc[~front] = (2.0 * m / ((1.0 - p) ** 2)) * (p - xc[~front])
    theta_c = np.arctan(dyc)

    yt_norm = 5.0 * thickness_ratio * (
        0.2969 * np.sqrt(np.maximum(xc, 0.0))
        - 0.1260 * xc
        - 0.3516 * xc**2
        + 0.2843 * xc**3
        - 0.1036 * xc**4
    )
    yt = yt_norm * c_eff + 0.5 * te_min * xc
    yc_phys = yc * c_eff
    x_phys = -tubercle_delta + xc * c_eff

    xu = x_phys - yt * np.sin(theta_c)
    yu = yc_phys + yt * np.cos(theta_c)
    xl = x_phys + yt * np.sin(theta_c)
    yl = yc_phys - yt * np.cos(theta_c)

    lower_pts = np.column_stack([xl[::-1], yl[::-1]])
    upper_pts = np.column_stack([xu[1:], yu[1:]])
    te_mid = np.array([[
        0.5 * (xl[-1] + xu[-1]) + 0.25 * te_min,
        0.5 * (yl[-1] + yu[-1]),
    ]])
    pts = np.vstack([lower_pts, upper_pts, te_mid])
    return pts, 0.5 * chord


def wrap_sz_to_wire(sz: np.ndarray, r: float, rot_sign: int) -> Wire:
    """Wrap 2D (s, z) points onto cylinder of radius r and create a periodic Spline Wire."""
    phi = sz[:, 0] / r
    theta = rot_sign * phi
    x = r * np.cos(theta)
    y = r * np.sin(theta)
    z = sz[:, 1]
    vecs = [Vector(float(xi), float(yi), float(zi)) for xi, yi, zi in zip(x, y, z)]
    return Wire([Spline(*vecs, periodic=True)])


def build_cylindrical_blade_solid(r_vals: np.ndarray, sz_list: list[np.ndarray], rot_sign: int) -> Solid:
    """Loft cylindrical airfoil sections into an open shell, cap ends on cylinders, and solidify."""
    wires = [wrap_sz_to_wire(sz, float(r), rot_sign) for r, sz in zip(r_vals, sz_list)]
    tb = BRepOffsetAPI_ThruSections(False, False)
    tb.CheckCompatibility(False)
    for w in wires:
        tb.AddWire(w.wrapped)
    tb.Build()
    if not tb.IsDone():
        raise RuntimeError("BRepOffsetAPI_ThruSections failed.")
    open_shell = tb.Shape()

    def make_cyl_cap(r: float, sz: np.ndarray, wire: Wire):
        th_mid = rot_sign * float(np.mean(sz[:, 0])) / float(r)
        ax3 = gp_Ax3(
            gp_Pnt(0.0, 0.0, 0.0),
            gp_Dir(0.0, 0.0, 1.0),
            gp_Dir(-np.cos(th_mid), -np.sin(th_mid), 0.0),
        )
        cyl = Geom_CylindricalSurface(ax3, float(r))
        w_raw = wire.wrapped
        BRepLib.BuildCurves3d_s(w_raw)
        face = BRepBuilderAPI_MakeFace(cyl, w_raw, True).Face()
        sff = ShapeFix_Face(face)
        sff.Perform()
        face = sff.Face()
        if Face(face).area > 500.0:
            face = BRepBuilderAPI_MakeFace(cyl, w_raw.Reversed(), True).Face()
            sff = ShapeFix_Face(face)
            sff.Perform()
            face = sff.Face()
        return face

    f0 = make_cyl_cap(float(r_vals[0]), sz_list[0], wires[0])
    f1 = make_cyl_cap(float(r_vals[-1]), sz_list[-1], wires[-1])

    sew = BRepBuilderAPI_Sewing(1e-4)
    sew.Add(open_shell)
    sew.Add(f0)
    sew.Add(f1)
    sew.Perform()
    sewed = sew.SewedShape()

    sol = Solid(BRepBuilderAPI_MakeSolid(TopoDS.Shell(sewed)).Solid())
    sfix = ShapeFix_Solid(sol.wrapped)
    sfix.Perform()
    sol = Solid(TopoDS.Solid(sfix.Solid()))
    if sol.volume < 0:
        sol = Solid(sol.wrapped.Reversed())
    if not sol.is_valid:
        raise RuntimeError("Blade solid failed validity check after ShapeFix_Solid.")
    return sol


def shape_to_manifold(sh: Shape, lin_tol: float = 0.01, ang_tol: float = 0.1) -> manifold3d.Manifold:
    """Tessellate a valid closed Shape into a watertight manifold3d.Manifold."""
    v, f = sh.tessellate(lin_tol, ang_tol)
    tm = trimesh.Trimesh(
        vertices=np.array([[p.X, p.Y, p.Z] for p in v], dtype=np.float64),
        faces=np.asarray(f, dtype=np.int64),
        process=True,
    )
    if not tm.is_watertight:
        raise RuntimeError("Component tessellation is not watertight before manifold3d union.")
    return manifold3d.Manifold(
        manifold3d.Mesh(
            vert_properties=np.asarray(tm.vertices, dtype=np.float32),
            tri_verts=np.asarray(tm.faces, dtype=np.uint32),
        )
    )


def export_rotor_outputs(
    hub_solid: Solid,
    blades: list[Solid],
    step_out: Path,
    stl_out: Path,
    extra_solids: list[Solid] | None = None,
    extra_manifolds: list[manifold3d.Manifold] | None = None,
    blade_groups: list[tuple[Solid, list[float]]] | None = None,
) -> dict:
    """Fuse B-rep for .STEP and perform manifold3d union for guaranteed watertight .STL."""
    step_out.parent.mkdir(parents=True, exist_ok=True)
    stl_out.parent.mkdir(parents=True, exist_ok=True)

    extras = extra_solids or []
    base = hub_solid.fuse(*extras, tol=1e-4) if extras else hub_solid
    if len(base.solids()) == 1:
        base = base.solids()[0]
    rotor = base.fuse(*blades, tol=1e-4) if blades else base
    if not rotor.is_valid and len(rotor.solids()) == 1:
        sf = ShapeFix_Solid(rotor.solids()[0].wrapped)
        sf.Perform()
        rotor = Solid(TopoDS.Solid(sf.Solid()))
    solids = rotor.solids()
    if len(solids) != 1 or not rotor.is_valid:
        raise RuntimeError(f"Invalid fused B-rep rotor: solids={len(solids)}, is_valid={rotor.is_valid}")
    rotor_solid = solids[0]
    export_step(rotor_solid, str(step_out))

    mf_union = shape_to_manifold(hub_solid, 0.005, 0.05)
    if extra_manifolds is not None:
        for mf in extra_manifolds:
            mf_union = mf_union + mf
    else:
        for extra in extras:
            mf_union = mf_union + shape_to_manifold(extra, 0.005, 0.05)

    if blade_groups is not None:
        for master, angles in blade_groups:
            mf_master = shape_to_manifold(master, 0.01, 0.1)
            for ang in angles:
                mf_union = mf_union + (mf_master.rotate([0.0, 0.0, float(ang)]) if ang != 0.0 else mf_master)
    else:
        for b in blades:
            mf_union = mf_union + shape_to_manifold(b, 0.01, 0.1)

    rm = mf_union.to_mesh()
    mesh_out = trimesh.Trimesh(
        vertices=np.asarray(rm.vert_properties, dtype=np.float64),
        faces=np.asarray(rm.tri_verts, dtype=np.int64),
        process=True,
    )
    bodies = mesh_out.split(only_watertight=False)
    if not mesh_out.is_watertight or len(bodies) != 1:
        raise RuntimeError(
            f"Manifold union STL failed check: watertight={mesh_out.is_watertight}, bodies={len(bodies)}"
        )
    mesh_out.export(str(stl_out))

    verts = np.asarray(mesh_out.vertices, dtype=np.float64)
    z_min = float(verts[:, 2].min())
    z_max = float(verts[:, 2].max())
    r_max = float(np.hypot(verts[:, 0], verts[:, 1]).max())
    vol_cm3 = float(mesh_out.volume / 1000.0)
    return {
        "z_min_mm": round(z_min, 4),
        "z_max_mm": round(z_max, 4),
        "height_mm": round(z_max - z_min, 4),
        "r_max_mm": round(r_max, 4),
        "volume_cm3": round(vol_cm3, 3),
        "mass_g_1_2": round(vol_cm3 * 1.2, 2),
        "step": str(step_out.relative_to(ROOT)),
        "stl": str(stl_out.relative_to(ROOT)),
    }


def export_static_part(solid: Solid, step_out: Path, stl_out: Path) -> dict:
    """Export a static B-rep solid (e.g., bolt-on shroud) as .STEP and watertight .STL."""
    step_out.parent.mkdir(parents=True, exist_ok=True)
    stl_out.parent.mkdir(parents=True, exist_ok=True)
    if not solid.is_valid:
        raise RuntimeError(f"Static part solid invalid before export: {step_out.name}")
    export_step(solid, str(step_out))

    v, f = solid.tessellate(0.01, 0.1)
    mesh_out = trimesh.Trimesh(
        vertices=np.array([[p.X, p.Y, p.Z] for p in v], dtype=np.float64),
        faces=np.asarray(f, dtype=np.int64),
        process=True,
    )
    bodies = mesh_out.split(only_watertight=False)
    if not mesh_out.is_watertight or len(bodies) != 1:
        raise RuntimeError(
            f"Static STL {stl_out.name} failed check: watertight={mesh_out.is_watertight}, bodies={len(bodies)}"
        )
    mesh_out.export(str(stl_out))

    verts = np.asarray(mesh_out.vertices, dtype=np.float64)
    z_min = float(verts[:, 2].min())
    z_max = float(verts[:, 2].max())
    r_max = float(np.hypot(verts[:, 0], verts[:, 1]).max())
    vol_cm3 = float(mesh_out.volume / 1000.0)
    return {
        "z_min_mm": round(z_min, 4),
        "z_max_mm": round(z_max, 4),
        "height_mm": round(z_max - z_min, 4),
        "r_max_mm": round(r_max, 4),
        "volume_cm3": round(vol_cm3, 3),
        "mass_g_1_2": round(vol_cm3 * 1.2, 2),
        "step": str(step_out.relative_to(ROOT)),
        "stl": str(stl_out.relative_to(ROOT)),
    }


def point_to_segments_min_dist(pts: np.ndarray, poly: np.ndarray) -> float:
    """Minimum Euclidean distance from points (N,2) to closed polygon edges (M,2)."""
    a = poly
    b = np.roll(poly, -1, axis=0)
    ab = b - a
    ab_len2 = np.sum(ab**2, axis=1)
    ap = pts[:, None, :] - a[None, :, :]
    t = np.sum(ap * ab[None, :, :], axis=2) / np.maximum(ab_len2[None, :], 1e-12)
    t = np.clip(t, 0.0, 1.0)
    proj = a[None, :, :] + t[:, :, None] * ab[None, :, :]
    d2 = np.sum((pts[:, None, :] - proj) ** 2, axis=2)
    return float(np.sqrt(d2.min()))


def segments_intersect(p1: np.ndarray, p2: np.ndarray) -> bool:
    """Vectorized 2D segment-segment intersection check between two closed polygons."""
    a0 = p1
    a1 = np.roll(p1, -1, axis=0)
    b0 = p2
    b1 = np.roll(p2, -1, axis=0)

    def orient(p, q, r):
        return (q[..., 0] - p[..., 0]) * (r[..., 1] - p[..., 1]) - (q[..., 1] - p[..., 1]) * (r[..., 0] - p[..., 0])

    o1 = orient(a0[:, None, :], a1[:, None, :], b0[None, :, :])
    o2 = orient(a0[:, None, :], a1[:, None, :], b1[None, :, :])
    o3 = orient(b0[None, :, :], b1[None, :, :], a0[:, None, :])
    o4 = orient(b0[None, :, :], b1[None, :, :], a1[:, None, :])
    return bool(np.any((o1 * o2 < 0.0) & (o3 * o4 < 0.0)))


def point_in_poly(pt: np.ndarray, poly: np.ndarray) -> bool:
    x, y = float(pt[0]), float(pt[1])
    x1, y1 = poly[:, 0], poly[:, 1]
    x2, y2 = np.roll(x1, -1), np.roll(y1, -1)
    cond = (y1 > y) != (y2 > y)
    x_int = (x2 - x1) * (y - y1) / np.where(np.abs(y2 - y1) > 1e-12, y2 - y1, 1e-12) + x1
    return bool(np.sum(cond & (x < x_int)) % 2 == 1)
