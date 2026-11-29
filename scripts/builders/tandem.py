"""Tandem / Bi-plane 6+6 slotted rotor builder."""

from __future__ import annotations

import csv
from dataclasses import dataclass
import numpy as np
from build123d import Align, Axis, Cylinder, Solid

from fan_core import (
    BUILD_DIR,
    OUTPUT_DIR,
    build_cylindrical_blade_solid,
    export_rotor_outputs,
    naca4_section_2d,
    point_in_poly,
    point_to_segments_min_dist,
    segments_intersect,
)


@dataclass(frozen=True)
class StageConfig:
    chord_root: float
    chord_tip: float
    camber: float
    camber_pos: float
    thickness_ratio: float
    pitch_root_deg: float
    pitch_tip_deg: float
    tubercles_n: int = 0
    tubercles_amp: float = 0.0
    n_sections: int = 17


@dataclass(frozen=True)
class TandemPreset:
    name: str
    s1: StageConfig
    s2: StageConfig
    offset_deg: float | None
    n_blades: int = 6
    r_tunnel: float = 56.05
    clearance: float = 0.65
    h_max: float = 22.5
    root_embed: float = 0.4
    tip_overrun: float = 0.6
    sweep_tip_deg: float = 32.0
    offset_axial: float = 3.0
    te_min: float = 0.5
    min_slot_gap_target: float = 1.2

    @property
    def r_tip(self) -> float:
        return self.r_tunnel - self.clearance


PRESETS: dict[str, TandemPreset] = {
    "spec": TandemPreset(
        name="spec",
        s1=StageConfig(11.0, 14.0, 0.06, 0.4, 0.10, 38.0, 20.0, 4, 1.2, 41),
        s2=StageConfig(22.0, 26.0, 0.09, 0.4, 0.08, 52.0, 28.0, 0, 0.0, 17),
        offset_deg=16.0,
    ),
    "showdown": TandemPreset(
        name="showdown",
        s1=StageConfig(11.0, 14.0, 0.06, 0.4, 0.10, 34.0, 18.0, 4, 0.8, 41),
        s2=StageConfig(22.0, 26.0, 0.09, 0.4, 0.08, 46.0, 26.0, 0, 0.0, 17),
        offset_deg=None,
    ),
}


def section_in_unwrapped_plane(
    r: float,
    r_hub_out: float,
    preset: TandemPreset,
    stage: StageConfig,
    s_center: float,
    z_center: float,
    is_s1: bool,
) -> np.ndarray:
    xi = float(np.clip((r - r_hub_out) / (preset.r_tip - r_hub_out), 0.0, 1.0))
    chord = stage.chord_root + (stage.chord_tip - stage.chord_root) * xi
    pitch_deg = stage.pitch_root_deg + (stage.pitch_tip_deg - stage.pitch_root_deg) * xi
    beta = np.radians(pitch_deg)

    delta = 0.0
    if is_s1 and stage.tubercles_n > 0 and stage.tubercles_amp > 0.0:
        delta = stage.tubercles_amp * np.sin(2.0 * np.pi * stage.tubercles_n * xi)

    pts_local, x_ref = naca4_section_2d(
        chord=chord,
        camber=stage.camber,
        camber_pos=stage.camber_pos,
        thickness_ratio=stage.thickness_ratio,
        te_min=preset.te_min,
        tubercle_delta=delta,
    )

    d = np.array([-np.cos(beta), -np.sin(beta)])
    n_s = np.array([-np.sin(beta), np.cos(beta)])
    center = np.array([s_center, z_center])
    return center + (pts_local[:, 0:1] - x_ref) * d + pts_local[:, 1:2] * n_s


def compute_pair_unwrapped(
    r: float,
    r_hub_out: float,
    z_top: float,
    preset: TandemPreset,
    offset_deg: float,
) -> tuple[np.ndarray, np.ndarray]:
    xi = float(np.clip((r - r_hub_out) / (preset.r_tip - r_hub_out), 0.0, 1.0))
    phi_c2_deg = -preset.sweep_tip_deg * (xi**2)
    phi_c1_deg = phi_c2_deg + offset_deg

    s_c2 = r * np.radians(phi_c2_deg)
    s_c1 = r * np.radians(phi_c1_deg)

    sz1_rel = section_in_unwrapped_plane(r, r_hub_out, preset, preset.s1, s_c1, preset.offset_axial, is_s1=True)
    sz2_rel = section_in_unwrapped_plane(r, r_hub_out, preset, preset.s2, s_c2, 0.0, is_s1=False)

    z_pair_max = max(float(sz1_rel[:, 1].max()), float(sz2_rel[:, 1].max()))
    z_shift = (z_top - 0.01) - z_pair_max
    sz1 = sz1_rel.copy()
    sz2 = sz2_rel.copy()
    sz1[:, 1] += z_shift
    sz2[:, 1] += z_shift
    return sz1, sz2


def evaluate_slot(
    r_vals: np.ndarray,
    r_hub_out: float,
    z_top: float,
    preset: TandemPreset,
    offset_deg: float,
) -> list[dict]:
    rows = []
    for r in r_vals:
        sz1, sz2 = compute_pair_unwrapped(float(r), r_hub_out, z_top, preset, offset_deg)
        intersect = segments_intersect(sz1, sz2) or point_in_poly(sz1[0], sz2) or point_in_poly(sz2[0], sz1)
        if intersect:
            gap = 0.0
        else:
            gap = min(
                point_to_segments_min_dist(sz1, sz2),
                point_to_segments_min_dist(sz2, sz1),
            )

        xi = float(np.clip((r - r_hub_out) / (preset.r_tip - r_hub_out), 0.0, 1.0))
        beta2 = np.radians(preset.s2.pitch_root_deg + (preset.s2.pitch_tip_deg - preset.s2.pitch_root_deg) * xi)
        d2 = np.array([-np.cos(beta2), -np.sin(beta2)])
        p1 = sz1 @ d2
        p2 = sz2 @ d2
        overlap = max(0.0, min(float(p1.max()), float(p2.max())) - max(float(p1.min()), float(p2.min())))

        rows.append({
            "r_mm": round(float(r), 4),
            "xi": round(xi, 4),
            "slot_gap_mm": round(gap, 4),
            "chord_overlap_mm": round(overlap, 4),
            "intersect": bool(intersect),
            "z_min_pair_mm": round(min(float(sz1[:, 1].min()), float(sz2[:, 1].min())), 4),
            "z_max_pair_mm": round(max(float(sz1[:, 1].max()), float(sz2[:, 1].max())), 4),
        })
    return rows


def build_tandem(
    preset_name: str,
    hub_solid: Solid,
    r_hub_out: float,
    z_top: float,
    rot_sign: int,
    tunnel_dia: float | None = None,
    clearance: float = 0.65,
) -> dict:
    base = PRESETS[preset_name]
    r_tunnel = (0.5 * tunnel_dia) if tunnel_dia is not None else base.r_tunnel
    preset = TandemPreset(
        name=base.name,
        s1=base.s1,
        s2=base.s2,
        offset_deg=base.offset_deg,
        n_blades=base.n_blades,
        r_tunnel=r_tunnel,
        clearance=clearance,
        h_max=base.h_max,
        root_embed=base.root_embed,
        tip_overrun=base.tip_overrun,
        sweep_tip_deg=base.sweep_tip_deg,
        offset_axial=base.offset_axial,
        te_min=base.te_min,
        min_slot_gap_target=base.min_slot_gap_target,
    )
    print(f"\n=== Building tandem_{preset.name} (tunnel={2*r_tunnel:.1f} mm, R_tip={preset.r_tip:.2f} mm) ===")

    r_eval = np.linspace(r_hub_out, preset.r_tip, preset.s1.n_sections)
    if preset.offset_deg is None:
        chosen_offset = None
        chosen_rows = None
        for cand in np.arange(10.0, 16.01, 0.5):
            rows = evaluate_slot(r_eval, r_hub_out, z_top, preset, float(cand))
            min_gap = min(row["slot_gap_mm"] for row in rows)
            any_int = any(row["intersect"] for row in rows)
            if not any_int and min_gap >= preset.min_slot_gap_target:
                chosen_offset = float(cand)
                chosen_rows = rows
                break
        if chosen_offset is None or chosen_rows is None:
            raise RuntimeError(f"No offset in [10, 16] deg gave slot gap >= {preset.min_slot_gap_target} mm")
        offset_deg = chosen_offset
        slot_rows = chosen_rows
    else:
        offset_deg = float(preset.offset_deg)
        slot_rows = evaluate_slot(r_eval, r_hub_out, z_top, preset, offset_deg)

    if any(row["intersect"] for row in slot_rows):
        raise RuntimeError(f"S1 and S2 intersect in preset '{preset.name}'!")

    slot_min = min(row["slot_gap_mm"] for row in slot_rows)
    slot_max = max(row["slot_gap_mm"] for row in slot_rows)
    z_min_untrimmed = min(row["z_min_pair_mm"] for row in slot_rows)
    print(
        f"Offset={offset_deg:.1f} deg | slot gap=[{slot_min:.3f}, {slot_max:.3f}] mm | "
        f"untrimmed z_min={z_min_untrimmed:.3f} mm (total H={z_top - z_min_untrimmed:.3f} mm)"
    )

    csv_path = BUILD_DIR / f"slot_report_{preset.name}.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(slot_rows[0].keys()))
        writer.writeheader()
        writer.writerows(slot_rows)

    r_start = r_hub_out - preset.root_embed
    r_end = preset.r_tip + preset.tip_overrun
    r_s1 = np.linspace(r_start, r_end, preset.s1.n_sections)
    r_s2 = np.linspace(r_start, r_end, preset.s2.n_sections)

    sz1_list = [compute_pair_unwrapped(float(r), r_hub_out, z_top, preset, offset_deg)[0] for r in r_s1]
    sz2_list = [compute_pair_unwrapped(float(r), r_hub_out, z_top, preset, offset_deg)[1] for r in r_s2]

    s1_master = build_cylindrical_blade_solid(r_s1, sz1_list, rot_sign)
    s2_master = build_cylindrical_blade_solid(r_s2, sz2_list, rot_sign)

    trim_outer = Cylinder(
        radius=preset.r_tip,
        height=preset.h_max + 0.05,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    ).translate((0.0, 0.0, z_top - preset.h_max))
    trim_inner = Cylinder(
        radius=r_hub_out + 0.3,
        height=preset.h_max + 2.0,
        align=(Align.CENTER, Align.CENTER, Align.MAX),
    )
    trim_vol = (trim_outer - trim_inner).solids()[0]

    s1_trimmed = (s1_master & trim_vol).solids()[0]
    s2_trimmed = (s2_master & trim_vol).solids()[0]

    all_blades = []
    for i in range(preset.n_blades):
        ang = i * (360.0 / preset.n_blades)
        all_blades.append(s1_trimmed.rotate(Axis.Z, ang))
        all_blades.append(s2_trimmed.rotate(Axis.Z, ang))

    step_out = OUTPUT_DIR / f"A12x25_tandem_{preset.name}.step"
    stl_out = OUTPUT_DIR / f"A12x25_tandem_{preset.name}.stl"
    metrics = export_rotor_outputs(hub_solid, all_blades, step_out, stl_out)
    metrics.update({
        "design": f"tandem_{preset.name}",
        "offset_deg": offset_deg,
        "slot_gap_min_mm": round(slot_min, 4),
        "slot_gap_max_mm": round(slot_max, 4),
    })
    print(f"Done tandem_{preset.name}: {metrics}")
    return metrics
