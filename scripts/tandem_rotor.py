"""Backward-compatible CLI wrapper for tandem rotor presets (delegates to builders/tandem.py)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from builders.tandem import build_tandem
from fan_core import BUILD_DIR, extract_canonical_hub, load_hub_analysis


def main() -> None:
    parser = argparse.ArgumentParser(description="Build parametric tandem A12x25 rotor.")
    parser.add_argument("--preset", choices=["spec", "showdown", "all"], default="all")
    parser.add_argument("--tunnel", type=float, default=112.1)
    parser.add_argument("--clearance", type=float, default=0.65)
    args = parser.parse_args()

    hub_info = load_hub_analysis()
    rot_sign = int(hub_info["canonical_frame"]["rot_sign"])
    hub_solid, r_hub_out, z_top = extract_canonical_hub(hub_info)

    targets = ["spec", "showdown"] if args.preset == "all" else [args.preset]
    summaries = [
        build_tandem(name, hub_solid, r_hub_out, z_top, rot_sign, tunnel_dia=args.tunnel, clearance=args.clearance)
        for name in targets
    ]
    (BUILD_DIR / "build_summary.json").write_text(json.dumps(summaries, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
