"""Static-pressure 7-blade swept radiator rotor builder."""

from __future__ import annotations

import numpy as np
from build123d import Align, Axis, Cylinder, Solid

from fan_core import (
    OUTPUT_DIR,
    build_cylindrical_blade_solid,
    export_rotor_outputs,
    naca4_section_2d,
)


def build_static_pressure(
    hub_solid: Solid,
    r_hub_out: float,
    z_top: float,
    rot_sign: int,
    tunnel_dia: float = 112.1,
    clearance: float = 0.65,
) -> dict:
    """7-blade wide-chord high-camber swept radiator rotor fitting strictly within sleeve height."""
    n_blades = 7
    r_tip = 0.5 * tunnel_dia - clearance
    chord_root, chord_tip = 22.5, 29.0
    pitch_root, pitch_tip = 44.0, 24.0
    camber, camber_pos, t_c = 0.08, 0.4, 0.085
    te_min = 0.55
    root_embed, tip_overrun = 0.4, 0.6
    n_sections = 19

    print(f"\n=== Building static_pressure (7 blades, tunnel={tunnel_dia:.1f} mm, R_tip={r_tip:.2f} mm) ===")

    r_vals = np.linspace(r_hub_out - root_embed, r_tip + tip_overrun, n_sections)
    sz_rel_list = []
    z_max_global = -1e9
    z_min_global = 1e9

    for r in r_vals:
        xi = float(np.clip((r - r_hub_out) / (r_tip - r_hub_out), 0.0, 1.0))
        chord = chord_root + (chord_tip - chord_root) * xi
        pitch_deg = pitch_root + (pitch_tip - pitch_root) * xi
        beta = np.radians(pitch_deg)

        # Forward inner sweep transitioning to backward scimitar tip sweep
        phi_c_deg = 8.0 * np.sin(np.pi * xi) - 24.0 * (xi**2)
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
        sz = np.array([s_c, 0.0]) + (pts_local[:, 0:1] - x_ref) * d + pts_local[:, 1:2] * n_s
        sz_rel_list.append(sz)
        z_max_global = max(z_max_global, float(sz[:, 1].max()))
        z_min_global = min(z_min_global, float(sz[:, 1].min()))

    # Center axially inside [0, z_top], keeping max Z <= z_top - 0.02
    blade_h = z_max_global - z_min_global
    z_shift = (z_top - 0.02) - z_max_global
    if z_min_global + z_shift < 0.02:
        # Fallback: center in [0, z_top] and let trim volume clip cleanly
        z_shift = 0.5 * z_top - 0.5 * (z_max_global + z_min_global)

    sz_list = []
    for sz in sz_rel_list:
        s2 = sz.copy()
        s2[:, 1] += z_shift
        sz_list.append(s2)

    print(f"Static-pressure blade axial span: {blade_h:.2f} mm (sleeve {z_top:.2f} mm)")
    master_blade = build_cylindrical_blade_solid(r_vals, sz_list, rot_sign)

    trim_outer = Cylinder(
        radius=r_tip,
        height=z_top + 0.05,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    ).translate((0.0, 0.0, -0.025))
    trim_vol = trim_outer.solids()[0]
    blade_trimmed = (master_blade & trim_vol).solids()[0]

    angles = [i * (360.0 / n_blades) for i in range(n_blades)]
    blades = [blade_trimmed.rotate(Axis.Z, ang) for ang in angles]
    step_out = OUTPUT_DIR / "A12x25_static_pressure.step"
    stl_out = OUTPUT_DIR / "A12x25_static_pressure.stl"
    metrics = export_rotor_outputs(hub_solid, blades, step_out, stl_out, blade_groups=[(blade_trimmed, angles)])
    metrics["design"] = "static_pressure"
    print(f"Done static_pressure: {metrics}")
    return metrics
