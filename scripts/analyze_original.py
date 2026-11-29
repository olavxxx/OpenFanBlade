"""Analyze MajorHardware_src_files/files/A12x25_Fan.STL to extract exact hub dimensions, rotation direction,
and canonical coordinate transformation."""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import trimesh


ROOT = Path(__file__).resolve().parent.parent
STL_PATH = ROOT / "MajorHardware_src_files" / "files" / "A12x25_Fan.STL"
BUILD_DIR = ROOT / "build"


def fit_circle_lstsq(x: np.ndarray, y: np.ndarray) -> tuple[float, float, float]:
    """Fit circle (cx, cy, R) to 2D points via linear least squares."""
    A = np.column_stack([2.0 * x, 2.0 * y, np.ones_like(x)])
    b = x**2 + y**2
    sol = np.linalg.lstsq(A, b, rcond=None)[0]
    cx, cy, c0 = float(sol[0]), float(sol[1]), float(sol[2])
    r = float(np.sqrt(c0 + cx**2 + cy**2))
    return cx, cy, r


def main() -> None:
    BUILD_DIR.mkdir(parents=True, exist_ok=True)

    mesh_raw = trimesh.load(STL_PATH, process=False)
    mesh = trimesh.load(STL_PATH, process=True)

    verts = np.asarray(mesh_raw.vertices, dtype=np.float64)
    bbox_min = verts.min(axis=0)
    bbox_max = verts.max(axis=0)
    extents = bbox_max - bbox_min

    # Smallest extent is the rotation axis (expect Y = index 1)
    axis_idx = int(np.argmin(extents))
    axis_name = ["X", "Y", "Z"][axis_idx]
    if axis_idx != 1:
        raise RuntimeError(f"Expected Y-axis (idx 1) as smallest extent, got {axis_name}")

    # Iterative least-squares circle fit on bottom vertices (Y < 0.2, 16 < r < 23)
    cx = float(0.5 * (bbox_min[0] + bbox_max[0]))
    cz = float(0.5 * (bbox_min[2] + bbox_max[2]))
    y = verts[:, 1]
    y_min = float(y.min())
    y_max = float(y.max())

    for _ in range(8):
        r = np.hypot(verts[:, 0] - cx, verts[:, 2] - cz)
        mask = (y < y_min + 0.1) & (r > 16.0) & (r < 23.0)
        cx, cz, _ = fit_circle_lstsq(verts[mask, 0], verts[mask, 2])

    # Cross-check with outer sleeve circle at bottom
    r_all = np.hypot(verts[:, 0] - cx, verts[:, 2] - cz)
    outer_bot_mask = (y < y_min + 0.1) & (r_all > 25.0) & (r_all < 26.8)
    cx_out, cz_out, r_hub_out_bot = fit_circle_lstsq(verts[outer_bot_mask, 0], verts[outer_bot_mask, 2])

    # Use outer sleeve center if closely aligned, report both
    center_diff = float(np.hypot(cx - cx_out, cz - cz_out))

    # Recompute r using fitted center
    r_all = np.hypot(verts[:, 0] - cx, verts[:, 2] - cz)

    # Radial levels at key Y levels
    bot_mask = (y < y_min + 0.1) & (r_all < 30.0)
    r_bore_pts = r_all[bot_mask & (r_all > 16.0) & (r_all < 23.0)]
    r_bore_min = float(np.percentile(r_bore_pts, 1))
    r_bore_max = float(np.percentile(r_bore_pts, 99))

    # Lip hole radius at top (Y near y_max, r < 12)
    top_hole_mask = (y > y_max - 0.1) & (r_all < 12.0) & (r_all > 5.0)
    _, _, r_lip_hole = fit_circle_lstsq(verts[top_hole_mask, 0], verts[top_hole_mask, 2])

    # Y level of lip step (~15.1)
    lip_step_mask = (r_all > 9.5) & (r_all < 10.3) & (y > 10.0) & (y < y_max - 0.1)
    y_lip_step = float(np.median(y[lip_step_mask])) if lip_step_mask.any() else float("nan")

    # Blade count from theta histogram at r = 40 +/- 0.8 mm
    theta_deg = np.degrees(np.arctan2(verts[:, 2] - cz, verts[:, 0] - cx)) % 360.0
    ring40 = (r_all > 39.2) & (r_all < 40.8)
    hist72, _ = np.histogram(theta_deg[ring40], bins=72, range=(0.0, 360.0))
    # Count contiguous occupied clusters (circular)
    occ = hist72 > 0
    transitions = np.sum(np.diff(np.r_[occ[-1], occ].astype(int)) == 1)
    n_blades = int(transitions)

    r_tip_orig = float(r_all.max())
    total_height = float(y_max - y_min)

    # Canonical transform first: translate (-cx, -y_min, -cz), then rotate +90 deg about X: (x,y,z) -> (x, -z, y).
    T_trans = np.eye(4)
    T_trans[:3, 3] = [-cx, -y_min, -cz]
    T_rot = np.array([
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, -1.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ])
    T_canonical = T_rot @ T_trans

    mesh_canon = mesh.copy()
    mesh_canon.apply_transform(T_canonical)
    canon_stl_path = BUILD_DIR / "original_canonical.stl"
    mesh_canon.export(canon_stl_path)

    # Branch-cut-free face-normal thrust direction check on canonical mesh (+Z = inlet, -Z = outlet)
    tc = mesh_canon.triangles_center
    fn = mesh_canon.face_normals
    rc = np.hypot(tc[:, 0], tc[:, 1])
    zc = tc[:, 2]
    bmask = (rc > 32.0) & (rc < 53.0) & (np.abs(fn[:, 2]) > 0.15) & (zc > 1.0) & (zc < 16.0)
    th_c = np.arctan2(tc[bmask, 1], tc[bmask, 0])
    e_ccw = np.column_stack([-np.sin(th_c), np.cos(th_c), np.zeros_like(th_c)])
    n_ccw = np.sum(fn[bmask] * e_ccw, axis=1)
    areas = mesh_canon.area_faces[bmask]
    ccw_thrust_score = float(np.sum(areas * (-fn[bmask, 2] * n_ccw)) / np.sum(areas))
    if abs(ccw_thrust_score) < 0.10:
        raise RuntimeError(f"Ambiguous blade thrust direction score: {ccw_thrust_score}")

    # Positive score => CCW rotation (+theta in canonical XY plane) pushes air in -Z (inlet +Z -> outlet -Z).
    rot_sign = 1 if ccw_thrust_score > 0.0 else -1
    rot_label = "CCW (counter-clockwise viewed from +Z/+Y inlet)" if rot_sign == 1 else "CW (clockwise viewed from +Z/+Y inlet)"

    report = {
        "source_stl": str(STL_PATH.relative_to(ROOT)),
        "triangle_count": int(len(mesh_raw.faces)),
        "raw_is_watertight": bool(mesh.is_watertight),
        "rotation_axis_stl": axis_name,
        "hub_center_stl_xz": [round(cx, 6), round(cz, 6)],
        "hub_center_outer_check_xz": [round(cx_out, 6), round(cz_out, 6)],
        "center_fit_diff_mm": round(center_diff, 6),
        "y_min_stl": round(y_min, 6),
        "y_max_stl": round(y_max, 6),
        "y_lip_step_stl": round(y_lip_step, 4),
        "total_height_mm": round(total_height, 6),
        "r_hub_out_mm": round(r_hub_out_bot, 6),
        "d_hub_out_mm": round(2.0 * r_hub_out_bot, 6),
        "r_bore_min_mm": round(r_bore_min, 4),
        "r_bore_max_mm": round(r_bore_max, 4),
        "r_lip_hole_mm": round(r_lip_hole, 4),
        "original_blade_count": n_blades,
        "original_tip_radius_mm": round(r_tip_orig, 4),
        "rotation_method": "Area-weighted face-normal thrust (-n_z * dot(n, e_ccw)) on blade faces r in [32, 53] mm",
        "ccw_thrust_down_score": round(ccw_thrust_score, 4),
        "rotation_direction_from_inlet": rot_label,
        "canonical_frame": {
            "description": "Translate (-cx, -y_min, -cz), then +90 deg X-rotation: (x,y,z)->(x,-z,y). Z is axis, +Z is inlet, z=0 is sleeve bottom.",
            "z_min_mm": 0.0,
            "z_top_mm": round(total_height, 6),
            "rot_sign": rot_sign,
            "transform_matrix_4x4": T_canonical.tolist(),
        },
        "canonical_stl": str(canon_stl_path.relative_to(ROOT)),
    }

    json_path = BUILD_DIR / "hub_analysis.json"
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("=== A12x25 Hub & Rotor Analysis ===")
    print(f"Triangles         : {report['triangle_count']} (watertight={report['raw_is_watertight']})")
    print(f"Rotation axis     : {axis_name}")
    print(f"Hub center (X, Z) : ({cx:.4f}, {cz:.4f}) mm  [outer diff {center_diff:.4f} mm]")
    print(f"Y range (height)  : {y_min:.4f} -> {y_max:.4f} mm  (total {total_height:.4f} mm)")
    print(f"Hub outer dia     : {2*r_hub_out_bot:.4f} mm (R = {r_hub_out_bot:.4f} mm)")
    print(f"Bore inner r      : {r_bore_min:.3f} .. {r_bore_max:.3f} mm (ribbed)")
    print(f"Lip hole radius   : {r_lip_hole:.3f} mm (D = {2*r_lip_hole:.3f} mm)")
    print(f"Original blades   : {n_blades}, R_tip = {r_tip_orig:.3f} mm")
    print(f"Rotation (inlet)  : {report['rotation_direction_from_inlet']}")
    print(f"Canonical ROT_SIGN: {report['canonical_frame']['rot_sign']}")
    print(f"Saved: {json_path} and {canon_stl_path}")


if __name__ == "__main__":
    main()
