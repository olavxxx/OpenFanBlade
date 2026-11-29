"""2-part Mixed-Flow Turbo Kit builder:
1. 6+6 Full + Splitter Mixed-Flow Impeller with hollow ogive nose cone
2. Bolt-on front shroud with 119x119 mm Noctua mounting flange (105x105 mm holes),
   113.0 mm base bore, bellmouth intake, and optional T51R-style anti-surge slots.
"""

from __future__ import annotations

import manifold3d
import numpy as np
import trimesh
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeSolid, BRepBuilderAPI_Sewing
from OCP.BRepFill import BRepFill_Filling
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.GeomAbs import GeomAbs_C0
from OCP.ShapeFix import ShapeFix_Solid
from OCP.TopoDS import TopoDS
from build123d import (
    Align,
    Axis,
    Box,
    BuildLine,
    BuildPart,
    BuildSketch,
    Circle,
    Cylinder,
    Locations,
    Mode,
    Plane,
    Polyline,
    RectangleRounded,
    Solid,
    Spline,
    Vector,
    Wire,
    extrude,
    make_face,
    revolve,
)

from fan_core import (
    OUTPUT_DIR,
    export_rotor_outputs,
    export_static_part,
)


def _clean_poly_pts(pts: list[tuple[float, float]], tol: float = 1e-4) -> list[tuple[float, float]]:
    out: list[tuple[float, float]] = []
    for x, y in pts:
        if not out or np.hypot(x - out[-1][0], y - out[-1][1]) > tol:
            out.append((float(x), float(y)))
    if len(out) > 1 and np.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= tol:
        out.pop()
    return out


def _meridional_curves(
    u: np.ndarray,
    v: np.ndarray,
    r_hub_out: float,
    r_tip: float,
    r_inducer: float,
    z_top: float,
    z_inlet: float = 35.5,
    z_exit: float = -0.6,
) -> tuple[np.ndarray, np.ndarray]:
    """Return (r, z) on the meridional (u, v) surface."""
    z_m = z_inlet + (z_exit - z_inlet) * u

    t_h = np.clip(u / 0.56, 0.0, 1.0)
    r_h = 10.5 + (r_hub_out - 10.5) * (1.0 - (1.0 - t_h) ** 2.2)

    t_s = np.clip(u / 0.65, 0.0, 1.0)
    r_s = r_inducer + (r_tip - r_inducer) * (3.0 * t_s**2 - 2.0 * t_s**3)

    z_bow = 1.4 * np.sin(np.pi * np.clip(v, 0.0, 1.0)) * (1.0 - u) ** 1.5

    r = (1.0 - v) * r_h + v * r_s
    z = z_m + z_bow
    return r, z


def _build_mixedflow_blade_solid(
    u_start: float,
    r_hub_out: float,
    r_tip: float,
    r_inducer: float,
    z_top: float,
    rot_sign: int,
    n_u: int = 28,
    n_v: int = 17,
) -> Solid:
    """Build a single 3D curved & backswept mixed-flow blade solid via ThruSections + BRepFill_Filling caps."""
    # Cosine spacing refines smoothly toward LE and TE to eliminate cubic spline ringing
    beta_u = np.linspace(0.0, np.pi, n_u)
    u_local = 0.5 * (1.0 - np.cos(beta_u))
    u_grid = u_start + (1.0 - u_start) * u_local
    v_grid = np.linspace(-0.08, 1.08, n_v)
    dv = 1e-3

    thick_u = 0.88 + 0.90 * np.sin(np.pi * np.sqrt(np.clip(u_local, 1e-4, 1.0)))

    wires: list[Wire] = []
    for v in v_grid:
        v_clamped = float(np.clip(v, 0.0, 1.0))
        r_c, z_c = _meridional_curves(u_grid, np.full_like(u_grid, v), r_hub_out, r_tip, r_inducer, z_top)

        phi_total = np.radians(54.0 - 10.0 * v_clamped)
        phi_c = phi_total * ((1.0 - u_grid) ** 1.25) - np.radians(10.0) * (v_clamped**2)
        th_c = rot_sign * phi_c

        P = np.column_stack([r_c * np.cos(th_c), r_c * np.sin(th_c), z_c])

        r_p, z_p = _meridional_curves(u_grid, np.full_like(u_grid, v + dv), r_hub_out, r_tip, r_inducer, z_top)
        v_cp = float(np.clip(v + dv, 0.0, 1.0))
        phi_p = np.radians(54.0 - 10.0 * v_cp) * ((1.0 - u_grid) ** 1.25) - np.radians(10.0) * (v_cp**2)
        th_p = rot_sign * phi_p
        P_v = np.column_stack([r_p * np.cos(th_p), r_p * np.sin(th_p), z_p]) - P

        P_u = np.gradient(P, u_grid, axis=0)
        N = np.cross(P_u, P_v)
        N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)

        t_scale = 1.05 - 0.15 * v_clamped
        ht = np.maximum(0.5 * thick_u * t_scale, 0.44)

        P_up = P + ht[:, None] * N
        P_lo = P - ht[:, None] * N

        le_dir = -P_u[0] / max(float(np.linalg.norm(P_u[0])), 1e-9)
        te_dir = P_u[-1] / max(float(np.linalg.norm(P_u[-1])), 1e-9)
        le_mid = P[0] + 0.45 * ht[0] * le_dir
        te_mid = P[-1] + 0.45 * ht[-1] * te_dir

        loop = np.vstack([P_lo[::-1], [le_mid], P_up, [te_mid]])
        vecs = [Vector(float(p[0]), float(p[1]), float(p[2])) for p in loop]
        wires.append(Wire([Spline(*vecs, periodic=True)]))

    tb = BRepOffsetAPI_ThruSections(False, False)
    tb.CheckCompatibility(False)
    for w in wires:
        tb.AddWire(w.wrapped)
    tb.Build()
    if not tb.IsDone():
        raise RuntimeError("Mixed-flow blade ThruSections failed.")

    def cap_wire(w: Wire):
        fill = BRepFill_Filling()
        for e in w.edges():
            fill.Add(e.wrapped, GeomAbs_C0)
        fill.Build()
        return fill.Face()

    f0 = cap_wire(wires[0])
    f1 = cap_wire(wires[-1])

    sew = BRepBuilderAPI_Sewing(1e-4)
    sew.Add(tb.Shape())
    sew.Add(f0)
    sew.Add(f1)
    sew.Perform()

    sol = Solid(BRepBuilderAPI_MakeSolid(TopoDS.Shell(sew.SewedShape())).Solid())
    sf = ShapeFix_Solid(sol.wrapped)
    sf.Perform()
    sol = Solid(TopoDS.Solid(sf.Solid()))
    if sol.volume < 0:
        sol = Solid(sol.wrapped.Reversed())
    if not sol.is_valid:
        raise RuntimeError("Mixed-flow blade solid failed validity check.")
    return sol


def _build_nose_cone_and_envelope(
    r_hub_out: float,
    r_tip: float,
    r_inducer: float,
    z_top: float,
) -> tuple[list[Solid], manifold3d.Manifold, Solid]:
    """Build lightweight hollow ogive turbo spinner cone (B-rep + manifold) and impeller trim envelope."""
    u_samp = np.linspace(0.0, 0.56, 25)
    r_cone, z_cone = _meridional_curves(u_samp, np.zeros_like(u_samp), r_hub_out, r_tip, r_inducer, z_top)

    # Keep B-rep revolve profile off Axis.Z (r >= 1.5 mm) + cylindrical tip cap for .STEP
    outer_pts_brep = [(1.5, 38.9), (4.5, 38.2), (8.2, 36.8)]
    outer_pts_mf = [(0.0, 39.0), (4.5, 38.2), (8.2, 36.8)]
    for rr, zz in zip(r_cone, z_cone):
        if zz >= z_top:
            outer_pts_brep.append((float(rr), float(zz)))
            outer_pts_mf.append((float(rr), float(zz)))
    outer_pts_brep.extend([(float(r_hub_out - 0.15), float(z_top)), (float(r_hub_out - 0.15), float(z_top - 1.2))])
    outer_pts_mf.extend([(float(r_hub_out - 0.15), float(z_top)), (float(r_hub_out - 0.15), float(z_top - 1.2))])

    inner_pts_brep = [
        (10.5, float(z_top - 1.2)),
        (10.5, float(z_top - 0.8)),
        (float(r_hub_out - 2.6), float(z_top - 0.8)),
        (float(r_hub_out - 3.0), float(z_top + 3.0)),
        (14.5, 29.0),
        (7.5, 34.5),
        (1.5, 36.4),
    ]
    inner_pts_mf = inner_pts_brep[:-1] + [(0.0, 36.4)]

    with BuildPart() as cone_clean:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                Polyline(*_clean_poly_pts(outer_pts_brep + inner_pts_brep), close=True)
            make_face()
        revolve(axis=Axis.Z)
    cone_shell = cone_clean.part.solids()[0]

    nose_cap = Cylinder(
        radius=2.8,
        height=3.4,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    ).translate((0.0, 0.0, 36.2))

    poly_mf = np.array(_clean_poly_pts(outer_pts_mf + inner_pts_mf), dtype=np.float64)
    signed_area = 0.5 * np.sum(poly_mf[:, 0] * np.roll(poly_mf[:, 1], -1) - np.roll(poly_mf[:, 0], -1) * poly_mf[:, 1])
    if signed_area < 0:
        poly_mf = poly_mf[::-1]
    cone_mf = manifold3d.Manifold.revolve(manifold3d.CrossSection([poly_mf]), circular_segments=128)

    u_env = np.linspace(0.0, 1.0, 40)
    r_env, z_env = _meridional_curves(u_env, np.ones_like(u_env), r_hub_out, r_tip, r_inducer, z_top)

    env_outer = [(0.0, 38.5), (float(r_inducer), 38.5)]
    for rr, zz in zip(r_env, z_env):
        if zz > 0.0:
            env_outer.append((float(rr), float(zz)))
    env_outer.extend([(float(r_tip), 0.0), (0.0, 0.0)])

    with BuildPart() as env_bp:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                Polyline(*_clean_poly_pts(env_outer), close=True)
            make_face()
        revolve(axis=Axis.Z)
    env_outer_solid = env_bp.part.solids()[0]

    bore_keepout = Cylinder(
        radius=r_hub_out - 0.40,
        height=z_top + 2.0,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    ).translate((0.0, 0.0, -1.0))

    inner_keepout_pts = [(0.0, -1.0)] + inner_pts_mf
    with BuildPart() as ik_bp:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                Polyline(*_clean_poly_pts(inner_keepout_pts), close=True)
            make_face()
        revolve(axis=Axis.Z)

    trim_env = (env_outer_solid - bore_keepout - ik_bp.part.solids()[0]).solids()[0]
    return [cone_shell, nose_cap], cone_mf, trim_env


def _build_bolt_on_shroud(
    r_hub_out: float,
    r_tip: float,
    r_inducer: float,
    z_top: float,
    tunnel_dia: float,
    shroud_gap: float = 1.40,
    shroud_lift: float = 2.5,
    frame_inset: float = 1.0,
    frame_width: float = 119.0,
    t51r: bool = False,
) -> Solid:
    """Build bolt-on front turbo shroud with 119x119 mm flange, 113 mm base bore, and bellmouth."""
    z_flange_bot = z_top + frame_inset  # 17.70 mm (flush against front of Noctua frame)
    flange_thick = 4.5
    z_front = 40.7 + shroud_lift
    r_base_id = 56.5  # 113.0 mm ID bridges 112.1 mm throat and 116 mm front steps
    r_outer_base = min(0.5 * frame_width - 0.1, r_base_id + 2.9)  # 59.4 mm <= 59.5 mm
    bell_r = 5.0

    u_sh = np.linspace(0.0, 0.65, 30)
    r_s, z_s = _meridional_curves(u_sh, np.ones_like(u_sh), r_hub_out, r_tip, r_inducer, z_top)
    z_s = z_s + shroud_lift

    inner_pts = [(r_base_id, float(z_flange_bot))]
    for rr, zz in reversed(list(zip(r_s, z_s))):
        if zz > z_flange_bot + 1.2 and zz < z_front - bell_r:
            inner_pts.append((float(min(r_base_id, rr + shroud_gap)), float(zz)))

    r_mouth = float(r_inducer + shroud_gap)
    for ang in np.linspace(np.pi, np.pi * 0.5, 10):
        rb = r_mouth + bell_r + bell_r * np.cos(ang)
        zb = (z_front - bell_r) + bell_r * np.sin(ang)
        inner_pts.append((float(rb), float(zb)))

    r_outer_mouth = r_mouth + bell_r + 1.6
    outer_pts = [
        (float(r_outer_mouth), float(z_front)),
        (float(r_outer_mouth), float(z_front - 3.5)),
        (float(r_outer_base), float(z_flange_bot + flange_thick + 4.0 + shroud_lift)),
        (float(r_outer_base), float(z_flange_bot)),
    ]

    with BuildPart() as shroud_bp:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                Polyline(*_clean_poly_pts(inner_pts + outer_pts), close=True)
            make_face()
        revolve(axis=Axis.Z)

        with BuildSketch(Plane.XY.offset(z_flange_bot)):
            RectangleRounded(frame_width, frame_width, 6.0)
            with Locations((0.0, 0.0)):
                Circle(r_base_id, mode=Mode.SUBTRACT)
            with Locations((-52.5, -52.5), (52.5, -52.5), (52.5, 52.5), (-52.5, 52.5)):
                Circle(2.25, mode=Mode.SUBTRACT)
        extrude(amount=flange_thick)

    shroud_solid = shroud_bp.part.solids()[0]

    if t51r:
        # Optional T51R-style ported shroud slots around upper intake collar
        slot_cuts = []
        for i in range(12):
            ang_deg = i * 30.0
            slot = (
                Box(25.0, 4.0, 4.5, align=(Align.MIN, Align.CENTER, Align.CENTER))
                .translate((r_mouth - 4.0, 0.0, 33.0 + shroud_lift))
                .rotate(Axis.Z, ang_deg)
            )
            slot_cuts.append(slot)
        shroud_solid = shroud_solid.cut(*slot_cuts).solids()[0]

    if not shroud_solid.is_valid:
        raise RuntimeError("Bolt-on turbo shroud solid failed validity check.")
    return shroud_solid


def build_turbo_mixedflow(
    hub_solid: Solid,
    r_hub_out: float,
    z_top: float,
    rot_sign: int,
    tunnel_dia: float = 112.1,
    clearance: float = 0.65,
    t51r: bool = False,
    n_pairs: int = 7,
    shroud_gap: float = 1.40,
    shroud_lift: float = 2.5,
) -> dict:
    """Build N+N Mixed-Flow Turbo Impeller (default 7+7) + Bolt-On Front Shroud."""
    r_tip = 0.5 * tunnel_dia - clearance
    r_inducer = 0.72 * r_tip

    print(
        f"\n=== Building turbo_mixedflow ({n_pairs}+{n_pairs} full+splitter + bolt-on shroud, "
        f"tunnel={tunnel_dia:.1f} mm, R_tip={r_tip:.2f} mm, R_inducer={r_inducer:.2f} mm, "
        f"shroud_gap={shroud_gap:.2f} mm, shroud_lift={shroud_lift:.2f} mm, t51r={t51r}) ==="
    )

    cone_solids, cone_mf, trim_env = _build_nose_cone_and_envelope(r_hub_out, r_tip, r_inducer, z_top)

    main_raw = _build_mixedflow_blade_solid(0.0, r_hub_out, r_tip, r_inducer, z_top, rot_sign)
    split_raw = _build_mixedflow_blade_solid(0.42, r_hub_out, r_tip, r_inducer, z_top, rot_sign)

    main_blade = (main_raw & trim_env).solids()[0]
    split_blade = (split_raw & trim_env).solids()[0]
    if not main_blade.is_valid or not split_blade.is_valid:
        raise RuntimeError(f"Trimmed turbo blade invalid: main={main_blade.is_valid}, split={split_blade.is_valid}")

    vm, fm = main_blade.tessellate(0.05, 0.2)
    tm_main = trimesh.Trimesh(vertices=np.array([[p.X, p.Y, p.Z] for p in vm]), faces=np.array(fm), process=True)

    blades = []
    half_pitch = 180.0 / n_pairs
    main_angles = [i * (360.0 / n_pairs) for i in range(n_pairs)]
    split_angles = [i * (360.0 / n_pairs) + half_pitch for i in range(n_pairs)]
    min_blade_gap = 1e9
    for i in range(n_pairs):
        blades.append(main_blade.rotate(Axis.Z, main_angles[i]))
        sb = split_blade.rotate(Axis.Z, split_angles[i])
        blades.append(sb)
        if i == 0:
            vs0, _ = sb.tessellate(0.05, 0.2)
            pts_s = np.array([[p.X, p.Y, p.Z] for p in vs0])
            _, dists, _ = trimesh.proximity.closest_point(tm_main, pts_s)
            min_blade_gap = min(min_blade_gap, float(dists.min()))

    print(f"Main-to-splitter minimum blade clearance: {min_blade_gap:.3f} mm")
    if min_blade_gap < 1.2:
        raise RuntimeError(f"Main and splitter blades too close: {min_blade_gap:.3f} mm")

    imp_step = OUTPUT_DIR / "A12x25_turbo_mixedflow_impeller.step"
    imp_stl = OUTPUT_DIR / "A12x25_turbo_mixedflow_impeller.stl"
    imp_metrics = export_rotor_outputs(
        hub_solid,
        blades,
        imp_step,
        imp_stl,
        extra_solids=cone_solids,
        extra_manifolds=[cone_mf],
        blade_groups=[(main_blade, main_angles), (split_blade, split_angles)],
    )
    imp_metrics["design"] = "turbo_mixedflow_impeller"
    imp_metrics["blade_pairs"] = n_pairs
    imp_metrics["total_blades"] = 2 * n_pairs
    imp_metrics["min_splitter_gap_mm"] = round(min_blade_gap, 3)

    shroud_solid = _build_bolt_on_shroud(
        r_hub_out,
        r_tip,
        r_inducer,
        z_top,
        tunnel_dia,
        shroud_gap=shroud_gap,
        shroud_lift=shroud_lift,
        t51r=t51r,
    )
    shr_step = OUTPUT_DIR / "A12x25_turbo_mixedflow_shroud.step"
    shr_stl = OUTPUT_DIR / "A12x25_turbo_mixedflow_shroud.stl"
    shr_metrics = export_static_part(shroud_solid, shr_step, shr_stl)
    shr_metrics["design"] = "turbo_mixedflow_shroud"
    shr_metrics["shroud_gap_mm"] = shroud_gap
    shr_metrics["shroud_lift_mm"] = shroud_lift
    shr_metrics["t51r"] = t51r

    print(f"Done turbo_mixedflow impeller: {imp_metrics}")
    print(f"Done turbo_mixedflow shroud:   {shr_metrics}")
    return {"design": "turbo_mixedflow", "impeller": imp_metrics, "shroud": shr_metrics}
