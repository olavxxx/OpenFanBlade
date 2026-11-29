"""9-blade low-noise rotor with integral rotating outer tip ring."""

from __future__ import annotations

import numpy as np
from build123d import Align, Axis, BuildLine, BuildPart, BuildSketch, Cylinder, Plane, Polyline, Solid, make_face, revolve

from fan_core import (
    OUTPUT_DIR,
    build_cylindrical_blade_solid,
    export_rotor_outputs,
    naca4_section_2d,
)


def build_ring_shrouded(
    hub_solid: Solid,
    r_hub_out: float,
    z_top: float,
    rot_sign: int,
    tunnel_dia: float = 112.1,
    clearance: float = 0.65,
) -> dict:
    """9 slender swept blades joined at the perimeter by a rotating tip ring."""
    n_blades = 9
    r_tip = 0.5 * tunnel_dia - clearance
    ring_thick = 1.3
    r_ring_in = r_tip - ring_thick
    z_ring_bot, z_ring_top = 3.5, 15.6

    chord_root, chord_tip = 15.0, 19.0
    pitch_root, pitch_tip = 38.0, 20.0
    camber, camber_pos, t_c = 0.06, 0.4, 0.09
    te_min = 0.50
    root_embed = 0.4
    n_sections = 17

    print(f"\n=== Building ring_shrouded (9 blades + tip ring, tunnel={tunnel_dia:.1f} mm, R_tip={r_tip:.2f} mm) ===")

    # Extend blades 0.6 mm into the rotating ring (r_ring_in + 0.6 < r_tip)
    r_vals = np.linspace(r_hub_out - root_embed, r_ring_in + 0.65, n_sections)
    z_ring_mid = 0.5 * (z_ring_bot + z_ring_top)

    sz_list = []
    for r in r_vals:
        xi = float(np.clip((r - r_hub_out) / (r_ring_in - r_hub_out), 0.0, 1.0))
        chord = chord_root + (chord_tip - chord_root) * xi
        pitch_deg = pitch_root + (pitch_tip - pitch_root) * xi
        beta = np.radians(pitch_deg)
        phi_c_deg = -22.0 * (xi**2)
        s_c = float(r) * np.radians(phi_c_deg)

        pts_local, x_ref = naca4_section_2d(
            chord=chord,
            camber=camber,
            camber_pos=camber_pos,
            thickness_ratio=t_c,
            te_min=te_min,
        )
        d = np.array([-np.cos(beta), -np.sin(beta)])
        n_s = np.array([-np.sin(beta), np.cos(beta)])
        sz = np.array([s_c, z_ring_mid]) + (pts_local[:, 0:1] - x_ref) * d + pts_local[:, 1:2] * n_s
        sz_list.append(sz)

    master_blade = build_cylindrical_blade_solid(r_vals, sz_list, rot_sign)

    # Trim blades radially between R_HUB_OUT-0.4 and R_TIP - 0.35 (embedded inside ring wall)
    trim_outer = Cylinder(
        radius=r_tip - 0.35,
        height=z_top + 0.05,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    ).translate((0.0, 0.0, -0.025))
    blade_trimmed = (master_blade & trim_outer.solids()[0]).solids()[0]
    angles = [i * (360.0 / n_blades) for i in range(n_blades)]
    blades = [blade_trimmed.rotate(Axis.Z, ang) for ang in angles]

    # Rotating outer tip ring with beveled leading and trailing edges
    with BuildPart() as ring_bp:
        with BuildSketch(Plane.XZ):
            pts = [
                (r_ring_in + 0.35, z_ring_bot),
                (r_tip - 0.35, z_ring_bot),
                (r_tip, z_ring_bot + 0.6),
                (r_tip, z_ring_top - 0.6),
                (r_tip - 0.35, z_ring_top),
                (r_ring_in + 0.35, z_ring_top),
                (r_ring_in, z_ring_top - 0.6),
                (r_ring_in, z_ring_bot + 0.6),
            ]
            with BuildLine():
                Polyline(*pts, close=True)
            make_face()
        revolve(axis=Axis.Z)
    tip_ring = ring_bp.part.solids()[0]

    step_out = OUTPUT_DIR / "A12x25_ring_shrouded.step"
    stl_out = OUTPUT_DIR / "A12x25_ring_shrouded.stl"
    metrics = export_rotor_outputs(
        hub_solid,
        blades,
        step_out,
        stl_out,
        extra_solids=[tip_ring],
        blade_groups=[(blade_trimmed, angles)],
    )
    metrics["design"] = "ring_shrouded"
    print(f"Done ring_shrouded: {metrics}")
    return metrics
