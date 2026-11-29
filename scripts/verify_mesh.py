"""Validate exported rotor and shroud STL meshes against geometric, manifold, hub-fidelity, and clearance checks."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
import numpy as np
import trimesh


ROOT = Path(__file__).resolve().parent.parent
BUILD_DIR = ROOT / "build"


def sample_hub_surface_distances(
    ref_mesh: trimesh.Trimesh,
    target_mesh: trimesh.Trimesh,
    r_hub_out: float,
    n_samples: int = 20000,
    seed: int = 42,
    z_hub_max: float | None = None,
) -> tuple[float, float, float, float]:
    """Sample points on ref_mesh hub (r < R_HUB_OUT - 0.1) and measure distance to target_mesh."""
    tri_centers = ref_mesh.triangles_center
    tri_r = np.hypot(tri_centers[:, 0], tri_centers[:, 1])
    mask = tri_r < (r_hub_out - 0.1)
    if z_hub_max is not None:
        mask &= tri_centers[:, 2] <= z_hub_max
    hub_face_idx = np.where(mask)[0]

    face_areas = ref_mesh.area_faces[hub_face_idx]
    probs = face_areas / face_areas.sum()
    rng = np.random.default_rng(seed)
    chosen_faces = rng.choice(hub_face_idx, size=n_samples, replace=True, p=probs)
    u = rng.random((n_samples, 2))
    mask_u = u.sum(axis=1) > 1.0
    u[mask_u] = 1.0 - u[mask_u]
    tris = ref_mesh.triangles[chosen_faces]
    sample_pts = tris[:, 0] + u[:, 0:1] * (tris[:, 1] - tris[:, 0]) + u[:, 1:2] * (tris[:, 2] - tris[:, 0])

    _, dists, _ = trimesh.proximity.closest_point(target_mesh, sample_pts)
    dists = np.asarray(dists, dtype=np.float64)

    sample_r = np.hypot(sample_pts[:, 0], sample_pts[:, 1])
    near_root_mask = sample_r >= (r_hub_out - 0.5)
    core_dists = dists[~near_root_mask]
    root_dists = dists[near_root_mask]

    core_max = float(core_dists.max()) if len(core_dists) else 0.0
    core_p99 = float(np.percentile(core_dists, 99)) if len(core_dists) else 0.0
    core_mean = float(core_dists.mean()) if len(core_dists) else 0.0
    root_max = float(root_dists.max()) if len(root_dists) else 0.0
    return core_max, core_p99, core_mean, root_max


def compute_ccw_thrust_down_score(mesh: trimesh.Trimesh, r_min: float) -> float:
    """Area-weighted (-n_z * dot(n, e_ccw)) on blade faces (>0 => CCW rotation pushes air in -Z)."""
    tc = mesh.triangles_center
    fn = mesh.face_normals
    rc = np.hypot(tc[:, 0], tc[:, 1])
    zc = tc[:, 2]
    mask = (rc > r_min) & (np.abs(fn[:, 2]) > 0.15) & (zc > 0.5)
    th = np.arctan2(tc[mask, 1], tc[mask, 0])
    e_ccw = np.column_stack([-np.sin(th), np.cos(th), np.zeros_like(th)])
    n_ccw = np.sum(fn[mask] * e_ccw, axis=1)
    areas = mesh.area_faces[mask]
    return float(np.sum(areas * (-fn[mask, 2] * n_ccw)) / np.sum(areas))


def check_shroud_clearance(
    impeller_mesh: trimesh.Trimesh,
    shroud_path: Path,
    n_samples: int = 20000,
) -> tuple[float, int]:
    """Sample impeller blade points above z=17.0 and measure clearance to bolt-on shroud."""
    shroud_mesh = trimesh.load(shroud_path, process=True)
    tc = impeller_mesh.triangles_center
    tr = np.hypot(tc[:, 0], tc[:, 1])
    # Focus on outer impeller blades overlapping shroud duct (z > 17.0, r > 15.0)
    mask = (tc[:, 2] > 17.0) & (tr > 15.0)
    idx = np.where(mask)[0]
    if len(idx) == 0:
        idx = np.arange(len(tc))
    weights = impeller_mesh.area_faces[idx]
    probs = weights / weights.sum()
    rng = np.random.default_rng(77)
    chosen = rng.choice(idx, size=n_samples, replace=True, p=probs)
    u = rng.random((n_samples, 2))
    mu = u.sum(axis=1) > 1.0
    u[mu] = 1.0 - u[mu]
    tris = impeller_mesh.triangles[chosen]
    pts = tris[:, 0] + u[:, 0:1] * (tris[:, 1] - tris[:, 0]) + u[:, 1:2] * (tris[:, 2] - tris[:, 0])

    _, dists, _ = trimesh.proximity.closest_point(shroud_mesh, pts)
    inside = shroud_mesh.contains(pts)
    n_inside = int(np.sum(inside))
    min_clearance = 0.0 if n_inside > 0 else float(np.min(dists))
    return min_clearance, n_inside


def verify_single_mesh(
    stl_path: Path,
    hub_info: dict,
    step_hub_mesh: trimesh.Trimesh,
    orig_stl_mesh: trimesh.Trimesh,
    r_tip_limit: float = 56.35,
    h_max_limit: float = 22.5,
    skip_hub: bool = False,
    shroud_path: Path | None = None,
    z_hub_max: float | None = None,
) -> dict:
    mesh = trimesh.load(stl_path, process=True)
    if not isinstance(mesh, trimesh.Trimesh):
        raise TypeError(f"Expected Trimesh from {stl_path}, got {type(mesh)}")

    verts = np.asarray(mesh.vertices, dtype=np.float64)
    r_verts = np.hypot(verts[:, 0], verts[:, 1])
    z_verts = verts[:, 2]

    r_max = float(r_verts.max())
    z_min = float(z_verts.min())
    z_max = float(z_verts.max())
    height = float(z_max - z_min)

    bodies = mesh.split(only_watertight=False)
    n_bodies = len(bodies)
    vol_mm3 = float(mesh.volume) if mesh.is_volume else 0.0

    checks = {
        "is_watertight": bool(mesh.is_watertight),
        "is_winding_consistent": bool(mesh.is_winding_consistent),
        "is_volume": bool(mesh.is_volume),
        "single_body": bool(n_bodies == 1),
        "positive_volume": bool(vol_mm3 > 0.0),
        "tip_radius_ok": bool(r_max <= r_tip_limit + 0.005),
        "height_ok": bool(height <= h_max_limit + 0.005),
    }

    metrics: dict = {
        "triangles": int(len(mesh.faces)),
        "vertices": int(len(mesh.vertices)),
        "bodies": n_bodies,
        "volume_mm3": round(vol_mm3, 2),
        "volume_cm3": round(vol_mm3 / 1000.0, 3),
        "mass_g_at_1_2": round((vol_mm3 / 1000.0) * 1.2, 2),
        "r_max_mm": round(r_max, 4),
        "z_min_mm": round(z_min, 4),
        "z_max_mm": round(z_max, 4),
        "total_height_mm": round(height, 4),
        "below_sleeve_mm": round(max(0.0, -z_min), 4),
    }

    if not skip_hub:
        r_hub_out = float(hub_info.get("r_hub_out_step_mm", hub_info["r_hub_out_mm"]))
        # If impeller has a spinner/cone atop z_top (z_max > 18.0), check uncovered hub below z=15.80
        effective_z_hub_max = z_hub_max if z_hub_max is not None else (15.80 if z_max > 18.0 else None)

        step_max, step_p99, step_mean, step_root_max = sample_hub_surface_distances(
            step_hub_mesh, mesh, r_hub_out, n_samples=20000, seed=42, z_hub_max=effective_z_hub_max
        )
        stl_max, stl_p99, stl_mean, stl_root_max = sample_hub_surface_distances(
            orig_stl_mesh, mesh, r_hub_out, n_samples=20000, seed=43, z_hub_max=effective_z_hub_max
        )

        r_bore_min = float(hub_info["r_bore_min_mm"])
        inner_mask = (r_verts < (r_bore_min - 0.01)) & (z_verts <= float(hub_info["total_height_mm"]) + 0.05)
        if inner_mask.any():
            inner_pts = verts[inner_mask]
            _, inner_dists, _ = trimesh.proximity.closest_point(step_hub_mesh, inner_pts)
            inner_max_dev = float(np.max(inner_dists))
        else:
            inner_max_dev = 0.0

        rotor_thrust = compute_ccw_thrust_down_score(mesh, r_hub_out + 2.0)
        orig_thrust = compute_ccw_thrust_down_score(orig_stl_mesh, r_hub_out + 2.0)

        checks["hub_deviation_ok"] = bool(step_max < 0.02)
        checks["stl_hub_alignment_ok"] = bool(stl_max < 0.10 and stl_mean < 0.02)
        checks["inner_bore_clean"] = bool(inner_max_dev < 0.02)
        checks["rotation_matches_original"] = bool(
            np.sign(rotor_thrust) == np.sign(orig_thrust) and abs(rotor_thrust) > 0.10
        )

        metrics.update({
            "radial_clearance_mm": round((r_tip_limit + 0.65) - r_max, 4),
            "ccw_thrust_score": round(rotor_thrust, 4),
            "orig_ccw_thrust_score": round(orig_thrust, 4),
            "step_hub_core_max_dev_mm": round(step_max, 5),
            "step_hub_core_p99_dev_mm": round(step_p99, 5),
            "step_hub_core_mean_dev_mm": round(step_mean, 5),
            "step_hub_near_root_max_dev_mm": round(step_root_max, 5),
            "stl_hub_core_max_dev_mm": round(stl_max, 5),
            "stl_hub_core_p99_dev_mm": round(stl_p99, 5),
            "stl_hub_core_mean_dev_mm": round(stl_mean, 5),
            "stl_hub_near_root_max_dev_mm": round(stl_root_max, 5),
            "inner_bore_max_dev_mm": round(inner_max_dev, 5),
        })

    if shroud_path is not None:
        min_clear, n_inside = check_shroud_clearance(mesh, shroud_path)
        checks["shroud_clearance_ok"] = bool(n_inside == 0 and min_clear >= 0.5)
        metrics["shroud_min_clearance_mm"] = round(min_clear, 4)
        metrics["shroud_penetrations"] = n_inside

    passed = all(checks.values())
    stem = stl_path.stem
    preset = stem.replace("A12x25_tandem_", "").replace("A12x25_", "")

    result = {
        "stl_path": str(stl_path.relative_to(ROOT)) if stl_path.is_relative_to(ROOT) else str(stl_path),
        "preset": preset,
        "status": "PASS" if passed else "FAIL",
        "checks": checks,
        "metrics": metrics,
    }

    out_json = BUILD_DIR / f"verify_{preset}.json"
    out_json.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify rotor and shroud STL meshes.")
    parser.add_argument("stl_files", nargs="+", help="Path(s) to STL files to verify.")
    parser.add_argument("--r-tip", type=float, default=56.35, help="Max allowed radius (mm)")
    parser.add_argument("--h-max", type=float, default=22.5, help="Max allowed axial height (mm)")
    parser.add_argument("--skip-hub", action="store_true", help="Skip donor hub fidelity checks (for static parts)")
    parser.add_argument("--shroud", type=str, default=None, help="Optional shroud STL for impeller clearance check")
    parser.add_argument("--z-hub-max", type=float, default=None, help="Max Z for uncovered hub surface sampling")
    args = parser.parse_args()

    hub_info = json.loads((BUILD_DIR / "hub_analysis.json").read_text(encoding="utf-8"))
    step_hub_mesh = trimesh.load(ROOT / hub_info["step_hub_stl"], process=True)
    orig_stl_mesh = trimesh.load(ROOT / hub_info["canonical_stl"], process=True)
    shroud_path = Path(args.shroud).resolve() if args.shroud else None

    all_pass = True
    for raw_path in args.stl_files:
        p = Path(raw_path)
        if not p.is_absolute():
            p = (Path.cwd() / p).resolve()
        res = verify_single_mesh(
            p,
            hub_info,
            step_hub_mesh,
            orig_stl_mesh,
            r_tip_limit=args.r_tip,
            h_max_limit=args.h_max,
            skip_hub=args.skip_hub,
            shroud_path=shroud_path,
            z_hub_max=args.z_hub_max,
        )
        m = res["metrics"]
        print(f"[{res['status']}] {p.name}:")
        print(
            f"  watertight={res['checks']['is_watertight']} winding={res['checks']['is_winding_consistent']} "
            f"bodies={m['bodies']} vol={m['volume_cm3']:.2f} cm3 ({m['mass_g_at_1_2']:.2f} g @ 1.2 g/cm3)"
        )
        print(
            f"  R_max={m['r_max_mm']:.4f} mm | Z=[{m['z_min_mm']:.3f}, {m['z_max_mm']:.3f}] H={m['total_height_mm']:.3f} mm"
        )
        if not args.skip_hub:
            print(
                f"  STEP hub dev: max={m['step_hub_core_max_dev_mm']:.5f} mm (p99={m['step_hub_core_p99_dev_mm']:.5f}), "
                f"STL align: max={m['stl_hub_core_max_dev_mm']:.5f} (mean={m['stl_hub_core_mean_dev_mm']:.5f}), "
                f"inner_bore={m['inner_bore_max_dev_mm']:.5f} mm, "
                f"ccw_thrust={m['ccw_thrust_score']:+.4f} (orig={m['orig_ccw_thrust_score']:+.4f})"
            )
        if shroud_path is not None:
            print(
                f"  Shroud clearance: min={m['shroud_min_clearance_mm']:.4f} mm, penetrations={m['shroud_penetrations']}"
            )
        if res["status"] != "PASS":
            failed = [k for k, v in res["checks"].items() if not v]
            print(f"  FAILED checks: {failed}")
            all_pass = False

    if not all_pass:
        sys.exit(1)


if __name__ == "__main__":
    main()
