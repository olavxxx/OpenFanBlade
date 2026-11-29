"""Analyze real STL blade geometry and compute an OEM-calibrated 1D BEMT + motor-limit estimate.

Outputs docs/data/fan_data.json and docs/data/fan_data.js for the static web analyzer.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import numpy as np
import trimesh


ROOT = Path(__file__).resolve().parent.parent
BUILD_DIR = ROOT / "build"
OUTPUT_DIR = ROOT / "output"
DOCS_DATA_DIR = ROOT / "docs" / "data"

RHO_AIR = 1.204          # kg/m^3 at 20 C
RPM_REF = 2000.0
OEM_Q_MAX_M3H = 102.1    # Noctua NF-A12x25 PWM @ 2000 RPM
OEM_DP_MAX_MMH2O = 2.34
OEM_POWER_W = 1.68
OEM_DBA = 22.6
PA_PER_MMH2O = 9.80665
R_HUB_MM = 25.925


ROTOR_SPECS = [
    {
        "id": "original_noctua",
        "name": "Original Noctua NF-A12x25",
        "short_name": "Original OEM",
        "stl": BUILD_DIR / "original_canonical.stl",
        "glb": "models/original_noctua.glb",
        "renders": {
            "iso": "renders/original_noctua_iso.jpg",
            "side": "renders/original_noctua_side.jpg",
        },
        "blade_count": 9,
        "blade_label": "9",
        "architecture": "OEM Sterrox Swept Axial (Reference)",
        "is_oem": True,
        "clearance_mm": 0.50,
        "tip_leakage_factor": 1.00,
        "zero_lift_deg": 4.0,         # OEM cambered airfoil
        "cone_turn_deg": 0.0,
        "stall_margin_deg": 0.0,
        "drag_mult": 1.00,
        "centrifugal_factor": 0.0,
        "area_eff_factor": 1.00,
        "print_notes": "Factory injection-molded Sterrox LCP reference (0.50 mm tip clearance).",
        "color": "#c97a4b",
    },
    {
        "id": "turbo_mixedflow",
        "name": "Turbo Mixed-Flow (7+7 + Shroud)",
        "short_name": "Turbo 7+7",
        "stl": OUTPUT_DIR / "A12x25_turbo_mixedflow_impeller.stl",
        "shroud_stl": OUTPUT_DIR / "A12x25_turbo_mixedflow_shroud.stl",
        "glb": "models/turbo_mixedflow_impeller.glb",
        "shroud_glb": "models/turbo_mixedflow_shroud.glb",
        "renders": {
            "iso": "renders/turbo_mixedflow_impeller_iso.jpg",
            "side": "renders/turbo_mixedflow_impeller_side.jpg",
            "assembly": "renders/turbo_mixedflow_impeller_assembly.jpg",
            "shroud_iso": "renders/turbo_mixedflow_shroud_iso.jpg",
            "shroud_side": "renders/turbo_mixedflow_shroud_side.jpg",
        },
        "blade_count": 14,
        "blade_label": "7+7",
        "architecture": "Full + Splitter Mixed-Flow Impeller + Bolt-On Shroud",
        "is_oem": False,
        "clearance_mm": 0.65,
        "tip_leakage_factor": 0.945,  # 1.40 mm shroud gap (lower tip leakage than unshrouded, higher than 0.5 mm OEM)
        "zero_lift_deg": 4.5,         # Splitter cascade turning + cone camber
        "cone_turn_deg": 18.0,        # Meridional flow turns outward ~35 deg along cone, reducing pure-axial pitch angle bias
        "stall_margin_deg": 4.5,
        "drag_mult": 0.92,            # Backswept mixed-flow channels guide radial flow smoothly
        "centrifugal_factor": 0.30,   # Mixed-flow radial expansion R_inducer(39.9)->R_tip(55.4)
        "area_eff_factor": 0.78,      # Inducer throat expands into full exducer annulus
        "print_notes": "Support-free flat z=0.0 mm blade bottoms; shroud uses +2.5 mm barrel lift & 1.40 mm gap for SSO2 axial motor float.",
        "color": "#38bdf8",
    },
    {
        "id": "tandem_showdown",
        "name": "Tandem Showdown (6+6)",
        "short_name": "Tandem Showdown",
        "stl": OUTPUT_DIR / "A12x25_tandem_showdown.stl",
        "glb": "models/tandem_showdown.glb",
        "renders": {
            "iso": "renders/showdown_iso.jpg",
            "side": "renders/showdown_side.jpg",
            "overlay": "renders/showdown_overlay.jpg",
        },
        "blade_count": 12,
        "blade_label": "6+6",
        "architecture": "Slotted Bi-Plane + 0.8 mm Tubercles (16.7 mm frame fit)",
        "is_oem": False,
        "clearance_mm": 0.65,
        "tip_leakage_factor": 0.965,
        "zero_lift_deg": 5.0,         # S1+S2 multi-element slotted airfoil camber
        "cone_turn_deg": 0.0,
        "stall_margin_deg": 4.2,      # Slotted tandem re-energizes S2 boundary layer
        "drag_mult": 1.15,            # Extra leading/trailing edge drag on 12 separate airfoils
        "centrifugal_factor": 0.0,
        "area_eff_factor": 1.00,
        "print_notes": "Fits cleanly inside stock 25 mm Noctua frame (Z = 0.00..16.70 mm); organic supports recommended.",
        "color": "#34d399",
    },
    {
        "id": "tandem_spec",
        "name": "Tandem Spec (6+6 High-Pitch)",
        "short_name": "Tandem Spec",
        "stl": OUTPUT_DIR / "A12x25_tandem_spec.stl",
        "glb": "models/tandem_spec.glb",
        "renders": {
            "iso": "renders/spec_iso.jpg",
            "side": "renders/spec_side.jpg",
            "overlay": "renders/spec_overlay.jpg",
        },
        "blade_count": 12,
        "blade_label": "6+6",
        "architecture": "Slotted Bi-Plane + 1.2 mm Tubercles (High Pitch)",
        "is_oem": False,
        "clearance_mm": 0.65,
        "tip_leakage_factor": 0.965,
        "zero_lift_deg": 5.2,
        "cone_turn_deg": 0.0,
        "stall_margin_deg": 4.0,
        "drag_mult": 1.20,
        "centrifugal_factor": 0.0,
        "area_eff_factor": 1.00,
        "print_notes": "Extends 0.87 mm below hub base (17.57 mm total); wider 2.84-3.60 mm slot for higher pitch.",
        "color": "#a78bfa",
    },
    {
        "id": "static_pressure",
        "name": "Static Pressure (7-Blade Scimitar)",
        "short_name": "Static Pressure",
        "stl": OUTPUT_DIR / "A12x25_static_pressure.stl",
        "glb": "models/static_pressure.glb",
        "renders": {
            "iso": "renders/static_pressure_iso.jpg",
            "side": "renders/static_pressure_side.jpg",
            "overlay": "renders/static_pressure_overlay.jpg",
        },
        "blade_count": 7,
        "blade_label": "7",
        "architecture": "Wide-Chord (22.5-29 mm) 8% Camber Radiator Rotor",
        "is_oem": False,
        "clearance_mm": 0.65,
        "tip_leakage_factor": 0.965,
        "zero_lift_deg": 6.8,         # 8% NACA camber shifts zero-lift line higher
        "cone_turn_deg": 0.0,
        "stall_margin_deg": 3.5,      # Wide chord + high camber resists backpressure separation
        "drag_mult": 1.05,            # Low blade count reduces interference drag despite wide chord
        "centrifugal_factor": 0.0,
        "area_eff_factor": 1.00,
        "print_notes": "Flush 16.70 mm height; 7 blades avoid common factors with 4 frame struts.",
        "color": "#fbbf24",
    },
    {
        "id": "ring_shrouded",
        "name": "Ring Shrouded (9-Blade Tip Ring)",
        "short_name": "Ring Shrouded",
        "stl": OUTPUT_DIR / "A12x25_ring_shrouded.stl",
        "glb": "models/ring_shrouded.glb",
        "renders": {
            "iso": "renders/ring_shrouded_iso.jpg",
            "side": "renders/ring_shrouded_side.jpg",
        },
        "blade_count": 9,
        "blade_label": "9 + Ring",
        "architecture": "Swept Axial + Integral Rotating Tip Ring",
        "is_oem": False,
        "clearance_mm": 0.65,
        "tip_leakage_factor": 1.03,   # Rotating outer ring seals tip vortices
        "zero_lift_deg": 3.8,
        "cone_turn_deg": 0.0,
        "stall_margin_deg": 0.8,
        "drag_mult": 1.12,            # Outer ring skin-friction torque at R_tip^2
        "centrifugal_factor": 0.0,
        "area_eff_factor": 0.94,      # Outer ring wall occupies 1.3 mm radial band (54.1..55.4 mm)
        "print_notes": "Highest rotational inertia (outer tip ring) — gentler spin-up, suppresses tip-vortex hiss.",
        "color": "#f472b6",
    },
]


def measure_mesh_geometry(spec: dict) -> dict:
    """Measure real volume, mass, inertia, blade area, and radial pitch/solidity from STL."""
    mesh = trimesh.load(spec["stl"])
    v_cm3 = float(mesh.volume) / 1000.0
    mass_g = v_cm3 * 1.20
    # mesh.moment_inertia in mm^5 with density=1 -> * (1.20e-3 g/mm^3) * (1e-2 cm^2/mm^2) = * 1.20e-5 g*cm^2
    inertia_g_cm2 = float(mesh.moment_inertia[2, 2]) * 1.20e-5

    centers = mesh.triangles_center
    normals = mesh.face_normals
    areas = mesh.area_faces
    r_c = np.hypot(centers[:, 0], centers[:, 1])
    z_c = centers[:, 2]

    r_max_mm = float(np.hypot(mesh.vertices[:, 0], mesh.vertices[:, 1]).max())
    z_min_mm = float(mesh.vertices[:, 2].min())
    z_max_mm = float(mesh.vertices[:, 2].max())
    height_mm = z_max_mm - z_min_mm

    # Thrust direction score on blades
    blade_mask = r_c > 26.8
    if spec["id"] == "ring_shrouded":
        blade_mask = (r_c > 26.8) & (r_c < 53.6)

    bm_c = centers[blade_mask]
    bm_r = r_c[blade_mask]
    bm_n = normals[blade_mask]
    bm_a = areas[blade_mask]
    e_ccw = np.column_stack([-bm_c[:, 1] / bm_r, bm_c[:, 0] / bm_r, np.zeros_like(bm_r)])
    n_theta = np.abs(np.sum(bm_n * e_ccw, axis=1))
    n_z = np.abs(bm_n[:, 2])
    ccw_thrust = float(np.sum(bm_a * (-bm_n[:, 2] * np.sum(bm_n * e_ccw, axis=1))) / np.sum(bm_a))
    blade_area_cm2 = 0.5 * float(bm_a.sum()) / 100.0

    # 12 radial bins from 27.0 mm to 54.0 mm
    r_edges = np.linspace(27.0, 54.0, 13)
    radial_r_mm = []
    radial_pitch_deg = []
    radial_solidity = []

    for i in range(len(r_edges) - 1):
        r0, r1 = float(r_edges[i]), float(r_edges[i + 1])
        r_mid = 0.5 * (r0 + r1)
        m = blade_mask & (r_c >= r0) & (r_c < r1)
        if spec["id"] == "turbo_mixedflow":
            # Exclude horizontal nozzle/cone lip faces near z > 37 mm if present
            m = m & (z_c < 37.2)
        radial_r_mm.append(round(r_mid, 2))
        if m.sum() < 10:
            # Interpolate smoothly from last populated bin when outer radius tapers (e.g., mixedflow cone)
            radial_pitch_deg.append(radial_pitch_deg[-1] if radial_pitch_deg else 28.0)
            radial_solidity.append(round(max(0.18, (radial_solidity[-1] * 0.72) if radial_solidity else 0.45), 3))
            continue

        c_b = centers[m]
        r_b = r_c[m]
        n_b = normals[m]
        a_b = areas[m]
        e_t = np.column_stack([-c_b[:, 1] / r_b, c_b[:, 0] / r_b, np.zeros_like(r_b)])
        nt = np.abs(np.sum(n_b * e_t, axis=1))
        nz = np.abs(n_b[:, 2])
        # For mixed-flow 3D cone blades, exclude radial edge caps from tangential projection
        pitch = math.degrees(math.atan2(float(np.sum(a_b * nt)), float(np.sum(a_b * nz) + 1e-9)))
        pitch = float(np.clip(pitch, 10.0, 62.0))
        annulus_area = math.pi * (r1**2 - r0**2)
        sol = float(np.clip((0.5 * np.sum(a_b)) / annulus_area, 0.10, 1.85))
        radial_pitch_deg.append(round(pitch, 2))
        radial_solidity.append(round(sol, 3))

    return {
        "volume_cm3": round(v_cm3, 2),
        "mass_g": round(mass_g, 2),
        "inertia_g_cm2": round(inertia_g_cm2, 1),
        "r_max_mm": round(r_max_mm, 2),
        "z_min_mm": round(z_min_mm, 2),
        "z_max_mm": round(z_max_mm, 2),
        "height_mm": round(height_mm, 2),
        "blade_area_cm2": round(blade_area_cm2, 1),
        "ccw_thrust_score": round(ccw_thrust, 4),
        "radial_r_mm": radial_r_mm,
        "radial_pitch_deg": radial_pitch_deg,
        "radial_solidity": radial_solidity,
    }


def raw_bemt_evaluate(spec: dict, geom: dict, rpm: float = RPM_REF) -> dict:
    """Compute raw (unscaled) 1D BEMT P-Q & power curve on radial STL elements."""
    omega = 2.0 * math.pi * rpm / 60.0
    r_mm = np.array(geom["radial_r_mm"], dtype=float)
    r_m = r_mm * 1e-3
    dr_m = (r_mm[1] - r_mm[0]) * 1e-3
    beta = np.radians(np.array(geom["radial_pitch_deg"], dtype=float) - spec["cone_turn_deg"])
    sigma = np.array(geom["radial_solidity"], dtype=float)

    # Effective cascade solidity saturates at high packing density (Weinig cascade interference)
    sigma_eff = sigma / (1.0 + 0.42 * sigma)
    zero_lift = math.radians(spec["zero_lift_deg"])

    r_hub_m = R_HUB_MM * 1e-3
    r_tip_m = (geom["r_max_mm"] if spec["id"] != "ring_shrouded" else 54.0) * 1e-3
    a_annulus_total = math.pi * (r_tip_m**2 - r_hub_m**2) * spec["area_eff_factor"]

    u_tan = omega * r_m
    n_pts = 41
    v_z_grid = np.linspace(0.0, 9.5, n_pts)

    q_raw = []
    dp_raw = []
    pwr_raw = []

    alpha_stall = math.radians(15.5 + spec["stall_margin_deg"])

    for vz in v_z_grid:
        phi = np.arctan2(vz, u_tan)
        alpha_geom = beta - phi
        alpha = alpha_geom + zero_lift  # effective aerodynamic angle including airfoil camber

        # Smooth thin-airfoil lift with stall roll-off (stalled blades still push via momentum deflection)
        in_stall = np.maximum(0.0, alpha - alpha_stall)
        stall_atten = 1.0 / (1.0 + (in_stall / math.radians(13.0)) ** 2.1)
        cl = 2.0 * math.pi * np.sin(np.clip(alpha, -0.35, 0.72)) * (0.48 + 0.52 * stall_atten)
        cl = np.where(alpha < 0.0, 1.3 * np.sin(alpha), cl)

        # Profile + induced + stall drag
        cd = (0.028 + 0.042 * (np.sin(np.abs(alpha)) ** 2) + 0.14 * (np.sin(in_stall) ** 2)) * spec["drag_mult"]

        w_rel = np.hypot(u_tan, vz)
        # Effective cascade blade element chord*span
        nc_dr = sigma_eff * 2.0 * math.pi * r_m * dr_m
        q_dyn = 0.5 * RHO_AIR * (w_rel**2)

        d_thrust = q_dyn * nc_dr * (cl * np.cos(phi) - cd * np.sin(phi))
        d_torque = q_dyn * nc_dr * r_m * (cl * np.sin(phi) + cd * np.cos(phi))

        # Radial tip-loss weight near outer boundary
        prandtl_tip = 1.0 - 0.18 * ((r_m / r_m[-1]) ** 6)
        thrust_pa = (float(np.sum(d_thrust * prandtl_tip)) / a_annulus_total) * spec["tip_leakage_factor"]

        # Mixed-flow centrifugal Euler head addition when impeller expands radially under backpressure
        if spec["centrifugal_factor"] > 0.0:
            u_out = omega * 0.0554
            u_in = omega * 0.0399
            dp_centrif = spec["centrifugal_factor"] * 0.5 * RHO_AIR * (u_out**2 - u_in**2)
            load_frac = float(np.clip(1.0 - vz / 5.5, 0.25, 1.0))
            thrust_pa += dp_centrif * load_frac

        shaft_w = float(np.sum(d_torque * omega))
        if spec["id"] == "ring_shrouded":
            # Rotating tip ring skin-friction torque penalty
            shaft_w += 0.11 * (omega / (2 * math.pi * RPM_REF / 60.0)) ** 3

        q_raw.append(vz * a_annulus_total * 3600.0)
        dp_raw.append(thrust_pa / PA_PER_MMH2O)
        pwr_raw.append(max(0.15, shaft_w))

    q_arr = np.array(q_raw)
    dp_arr = np.array(dp_raw)
    pwr_arr = np.array(pwr_raw)

    # Trim at free delivery (first crossing where dp_arr <= 0)
    pos_idx = np.where(dp_arr > 0.0)[0]
    last = int(pos_idx[-1]) if len(pos_idx) else 1
    if last + 1 < len(q_arr) and dp_arr[last] > 0.0 and dp_arr[last + 1] <= 0.0:
        frac = dp_arr[last] / (dp_arr[last] - dp_arr[last + 1])
        q_zero = q_arr[last] + frac * (q_arr[last + 1] - q_arr[last])
        p_zero = pwr_arr[last] + frac * (pwr_arr[last + 1] - pwr_arr[last])
        q_pos = np.append(q_arr[: last + 1], q_zero)
        dp_pos = np.append(dp_arr[: last + 1], 0.0)
        p_pos = np.append(pwr_arr[: last + 1], p_zero)
    else:
        q_pos = q_arr[: last + 1]
        dp_pos = np.maximum(0.0, dp_arr[: last + 1])
        p_pos = pwr_arr[: last + 1]

    # Resample smoothly onto 31 uniform Q points [0 .. q_max]
    q_grid = np.linspace(0.0, float(q_pos[-1]), 31)
    dp_grid = np.interp(q_grid, q_pos, dp_pos)
    p_grid = np.interp(q_grid, q_pos, p_pos)
    return {"q": q_grid, "dp": dp_grid, "pwr": p_grid}


def calibrate_and_evaluate(specs: list[dict], geoms: dict[str, dict]) -> dict[str, dict]:
    """Calibrate BEMT scalars on original_noctua to match datasheet 2000 RPM, then apply uniformly."""
    oem_raw = raw_bemt_evaluate(specs[0], geoms[specs[0]["id"]])
    k_q = OEM_Q_MAX_M3H / float(oem_raw["q"][-1])
    k_dp = OEM_DP_MAX_MMH2O / float(oem_raw["dp"][0])
    # Calibrate electrical power at 55% free-delivery point so OEM hits exact 1.68 W
    oem_mid_shaft = float(np.interp(0.55 * oem_raw["q"][-1], oem_raw["q"], oem_raw["pwr"]))
    k_p = (OEM_POWER_W - 0.28) / max(oem_mid_shaft, 1e-6)

    results = {}
    for spec in specs:
        fid = spec["id"]
        geom = geoms[fid]
        raw = raw_bemt_evaluate(spec, geom)
        q_cal = raw["q"] * k_q
        dp_cal = raw["dp"] * k_dp
        p_elec = 0.28 + raw["pwr"] * k_p

        # Enforce clean monotonic non-increasing envelope at minor stall inflection for clean intersection math
        for idx in range(1, len(dp_cal)):
            if dp_cal[idx] > dp_cal[idx - 1]:
                dp_cal[idx] = max(0.0, dp_cal[idx - 1] - 0.005)
        dp_cal[-1] = 0.0

        p_mid = float(np.interp(0.55 * q_cal[-1], q_cal, p_elec))
        rpm_cap = min(RPM_REF, RPM_REF * ((OEM_POWER_W / max(p_mid, 0.2)) ** (1.0 / 3.0)))

        # Acoustic & tonal estimate anchored to OEM 22.6 dB(A) @ 2000 RPM (OEM baseline strut_gcd = 1)
        n_b = spec["blade_count"]
        gcd_strut = math.gcd(n_b, 4)
        bpf_hz = n_b * RPM_REF / 60.0
        # Relative dBA shift from blade loading/power, ring/shroud vortex reduction, and strut GCD penalty
        power_db = 8.5 * math.log10(max(p_mid, 0.2) / OEM_POWER_W)
        strut_db = 1.2 if gcd_strut >= 4 else (0.6 if gcd_strut == 2 else 0.0)
        arch_db = 0.0
        if fid == "ring_shrouded":
            arch_db = -1.2  # tip ring suppresses tip vortex noise
        elif fid == "turbo_mixedflow":
            arch_db = 1.6   # higher blade loading + intake tone
        elif fid.startswith("tandem"):
            arch_db = 1.0   # rotor-rotor wake interaction
        est_dba = round(OEM_DBA + power_db + strut_db + arch_db, 1)

        results[fid] = {
            "q_max_m3h": round(float(q_cal[-1]), 1),
            "q_max_cfm": round(float(q_cal[-1]) * 0.588578, 1),
            "dp_max_mmh2o": round(float(dp_cal[0]), 2),
            "p_elec_mid_w": round(p_mid, 2),
            "rpm_capped_2000": int(round(rpm_cap)),
            "bpf_2000_hz": round(bpf_hz, 1),
            "strut_gcd": gcd_strut,
            "est_dba_2000": est_dba,
            "pq_curve": [
                {"q": round(float(qv), 2), "dp": round(float(dv), 3), "w": round(float(wv), 3)}
                for qv, dv, wv in zip(q_cal, dp_cal, p_elec)
            ],
        }
    return results


def main() -> None:
    DOCS_DATA_DIR.mkdir(parents=True, exist_ok=True)
    geoms = {}
    for spec in ROTOR_SPECS:
        geoms[spec["id"]] = measure_mesh_geometry(spec)

    aero = calibrate_and_evaluate(ROTOR_SPECS, geoms)

    fans_out = []
    print("\n=== Real STL Geometry + OEM-Calibrated 1D BEMT Summary (@ 2000 RPM) ===")
    for spec in ROTOR_SPECS:
        fid = spec["id"]
        g = geoms[fid]
        a = aero[fid]
        entry = {
            "id": fid,
            "name": spec["name"],
            "short_name": spec["short_name"],
            "is_oem": spec["is_oem"],
            "blade_count": spec["blade_count"],
            "blade_label": spec["blade_label"],
            "architecture": spec["architecture"],
            "clearance_mm": spec["clearance_mm"],
            "color": spec["color"],
            "glb": spec["glb"],
            "shroud_glb": spec.get("shroud_glb"),
            "renders": spec["renders"],
            "print_notes": spec["print_notes"],
            "geometry": g,
            "aero_2000": a,
        }
        fans_out.append(entry)
        print(
            f"{fid:18s} | m={g['mass_g']:5.1f}g | Izz={g['inertia_g_cm2']:5.1f} g*cm2 | "
            f"pitch={min(g['radial_pitch_deg']):4.1f}..{max(g['radial_pitch_deg']):4.1f} deg | "
            f"Qmax={a['q_max_m3h']:5.1f} m3/h | dPmax={a['dp_max_mmh2o']:4.2f} mmH2O | "
            f"P={a['p_elec_mid_w']:4.2f}W (cap {a['rpm_capped_2000']} RPM) | ~{a['est_dba_2000']} dBA"
        )

    payload = {
        "meta": {
            "title": "Noctua NF-A12x25 Multi-Fan CAD Studio",
            "methodology": "Real STL mesh measurements combined with an OEM-calibrated 1D Blade Element Momentum Theory (BEMT) model at 2000 RPM (relative estimate, not 3D CFD).",
            "rpm_ref": RPM_REF,
            "oem_specs_2000": {
                "q_max_m3h": OEM_Q_MAX_M3H,
                "dp_max_mmh2o": OEM_DP_MAX_MMH2O,
                "power_w": OEM_POWER_W,
                "noise_dba": OEM_DBA,
            },
            "resistance_presets": [
                {"id": "open", "label": "Open Case / Free Air", "k": 0.00004},
                {"id": "filter", "label": "Mesh Dust Filter", "k": 0.00018},
                {"id": "radiator", "label": "240/360 Radiator", "k": 0.00045},
                {"id": "dense", "label": "Dense Fin Stack / Heatsink", "k": 0.00095},
            ],
        },
        "fans": fans_out,
    }

    json_path = DOCS_DATA_DIR / "fan_data.json"
    js_path = DOCS_DATA_DIR / "fan_data.js"
    json_str = json.dumps(payload, indent=2)
    json_path.write_text(json_str, encoding="utf-8")
    js_path.write_text(f"window.FAN_STUDIO_DATA = {json_str};\n", encoding="utf-8")
    print(f"\nSaved {json_path} and {js_path}")


if __name__ == "__main__":
    main()
