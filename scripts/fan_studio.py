"""Unified multi-fan CAD generator CLI for Noctua NF-A12x25 donor hub.

Examples:
    python scripts/fan_studio.py list
    python scripts/fan_studio.py build turbo_mixedflow --tunnel 111.5
    python scripts/fan_studio.py build static_pressure ring_shrouded --render
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from builders import (
    build_ring_shrouded,
    build_static_pressure,
    build_tandem,
    build_turbo_mixedflow,
)
from fan_core import BUILD_DIR, ROOT, extract_canonical_hub, load_hub_analysis


DESIGNS: dict[str, dict] = {
    "tandem_spec": {
        "description": "6+6 Tandem Bi-Plane (exact spec: S1 38->20 deg + 1.2mm tubercles, S2 52->28 deg, 16 deg slot)",
        "default_tunnel": 112.1,
    },
    "tandem_showdown": {
        "description": "6+6 Tandem Bi-Plane (Showdown: S1 34->18 deg + 0.8mm tubercles, S2 46->26 deg, 13.5 deg slot)",
        "default_tunnel": 112.1,
    },
    "turbo_mixedflow": {
        "description": "2-part 7+7 (configurable via --blades) Mixed-Flow Turbo Impeller + Hollow Nose Cone + Bolt-On Front Shroud (119x119 mm)",
        "default_tunnel": 112.1,
    },
    "static_pressure": {
        "description": "7-blade high-static-pressure wide-chord scimitar radiator rotor (<=16.7 mm)",
        "default_tunnel": 112.1,
    },
    "ring_shrouded": {
        "description": "9-blade low-noise swept rotor with integral rotating outer tip ring (<=16.7 mm)",
        "default_tunnel": 112.1,
    },
}


def cmd_list() -> None:
    print("Available Noctua A12x25 fan designs:")
    for name, meta in DESIGNS.items():
        print(f"  - {name:16s} [default tunnel {meta['default_tunnel']:.1f} mm]: {meta['description']}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Noctua A12x25 Multi-Fan CAD Studio")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="List available fan designs")

    b = sub.add_parser("build", help="Build one or more fan designs")
    b.add_argument("designs", nargs="+", choices=[*DESIGNS.keys(), "all"], help="Design name(s) or 'all'")
    b.add_argument("--tunnel", type=float, default=None, help="Override inner tunnel diameter (mm)")
    b.add_argument("--clearance", type=float, default=0.65, help="Radial tip clearance (mm)")
    b.add_argument("--blades", type=int, default=7, help="Number of main+splitter blade pairs for turbo_mixedflow (default 7 for 7+7)")
    b.add_argument("--shroud-gap", type=float, default=1.40, help="Radial impeller-to-shroud gap for turbo_mixedflow (mm)")
    b.add_argument("--shroud-lift", type=float, default=2.5, help="Axial barrel lift for turbo_mixedflow shroud cone (mm)")
    b.add_argument(
        "--rotation",
        choices=["auto", "ccw", "cw"],
        default="auto",
        help="Blade rotation direction viewed from inlet: auto (match original hub analysis), ccw (+1), or cw (-1)",
    )
    b.add_argument("--t51r", action="store_true", help="Add T51R-style intake slots to turbo_mixedflow shroud")
    b.add_argument("--render", action="store_true", help="Also render Blender previews after building")

    args = parser.parse_args()
    if args.command == "list":
        cmd_list()
        return

    targets = list(DESIGNS.keys()) if "all" in args.designs else args.designs
    hub_info = load_hub_analysis()
    if args.rotation == "auto":
        rot_sign = int(hub_info["canonical_frame"]["rot_sign"])
    else:
        rot_sign = 1 if args.rotation == "ccw" else -1
        print(f"Rotation override: {args.rotation.upper()} (rot_sign={rot_sign:+d})")
    hub_solid, r_hub_out, z_top = extract_canonical_hub(hub_info)

    results = []
    for name in targets:
        tunnel = args.tunnel if args.tunnel is not None else DESIGNS[name]["default_tunnel"]
        if name == "tandem_spec":
            res = build_tandem("spec", hub_solid, r_hub_out, z_top, rot_sign, tunnel_dia=tunnel, clearance=args.clearance)
        elif name == "tandem_showdown":
            res = build_tandem("showdown", hub_solid, r_hub_out, z_top, rot_sign, tunnel_dia=tunnel, clearance=args.clearance)
        elif name == "turbo_mixedflow":
            res = build_turbo_mixedflow(
                hub_solid,
                r_hub_out,
                z_top,
                rot_sign,
                tunnel_dia=tunnel,
                clearance=args.clearance,
                t51r=args.t51r,
                n_pairs=args.blades,
                shroud_gap=args.shroud_gap,
                shroud_lift=args.shroud_lift,
            )
        elif name == "static_pressure":
            res = build_static_pressure(hub_solid, r_hub_out, z_top, rot_sign, tunnel_dia=tunnel, clearance=args.clearance)
        elif name == "ring_shrouded":
            res = build_ring_shrouded(hub_solid, r_hub_out, z_top, rot_sign, tunnel_dia=tunnel, clearance=args.clearance)
        else:
            raise ValueError(f"Unknown design: {name}")
        results.append(res)

    summary_path = BUILD_DIR / "studio_summary.json"
    summary_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved studio summary: {summary_path}")

    if args.render:
        which_blender = shutil.which("blender")
        if which_blender:
            blender = Path(which_blender)
        else:
            candidates = sorted(
                Path(r"C:\Program Files\Blender Foundation").glob("Blender */blender.exe"),
                reverse=True,
            )
            blender = candidates[0] if candidates else None
        if blender is None or not blender.exists():
            print("Blender executable not found on PATH or in Program Files, skipping renders.")
            return
        renders_dir = ROOT / "renders"
        for res in results:
            if res.get("design") == "turbo_mixedflow":
                subprocess.run([
                    str(blender), "-b", "--python", str(SCRIPTS_DIR / "blender_render.py"),
                    "--", str(ROOT / res["impeller"]["stl"]), str(renders_dir),
                    "--shroud", str(ROOT / res["shroud"]["stl"]),
                ], check=True)
            else:
                subprocess.run([
                    str(blender), "-b", "--python", str(SCRIPTS_DIR / "blender_render.py"),
                    "--", str(ROOT / res["stl"]), str(renders_dir),
                ], check=True)


if __name__ == "__main__":
    main()
