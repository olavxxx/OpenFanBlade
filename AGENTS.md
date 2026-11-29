# AGENTS.md — Noctua A12x25 Multi-Fan CAD Studio

## Project Goal
Modular parametric `build123d` + `manifold3d` CAD studio for generating custom replacement rotors (and bolt-on shrouds) for a Noctua NF-A12x25 frame, preserving the exact motor hub sleeve from `MajorHardware_src_files/files/A12x25_Fan.STEP` / `MajorHardware_src_files/files/A12x25_Fan.STL`.

> **Rule:** Never modify any files under `MajorHardware_src_files/`. Treat `MajorHardware_src_files/` as strictly read-only source geometry.

---

## Project Layout
- `MajorHardware_src_files/` — Original MajorHardware Thingiverse download (`files/A12x25_Fan.{STL,STEP,SLDPRT}`, `images/`, `LICENSE.txt`, `README.txt`). **Read-only.**
- `scripts/analyze_original.py` — `trimesh`/`numpy` geometry analysis -> `build/hub_analysis.json` + `build/original_canonical.stl`.
- `scripts/fan_core.py` — Shared hub extraction, canonical frame, NACA 4-digit airfoils, cylindrical blade lofter, and `manifold3d` watertight STL + B-rep STEP exporters.
- `scripts/builders/` — Pluggable fan architecture generators:
  - `tandem.py` — 6+6 Tandem / Bi-Plane slotted rotors (`tandem_spec`, `tandem_showdown`).
  - `turbo_mixedflow.py` — 2-part 7+7 (configurable via `--blades`) Full + Splitter Mixed-Flow Turbo Impeller + Hollow Nose Cone + Bolt-On Front Shroud (`turbo_mixedflow`).
  - `static_pressure.py` — 7-blade wide-chord high-static-pressure scimitar radiator rotor (`static_pressure`).
  - `ring_shrouded.py` — 9-blade low-noise swept rotor with integral rotating outer tip ring (`ring_shrouded`).
- `scripts/fan_studio.py` — Unified CLI (`list` | `build <design|all> [--tunnel MM] [--clearance MM] [--blades N] [--shroud-gap MM] [--shroud-lift MM] [--rotation auto|ccw|cw] [--t51r] [--render]`).
- `scripts/tandem_rotor.py` — Backward-compatible CLI wrapper for `tandem_spec` / `tandem_showdown`.
- `scripts/verify_mesh.py` — `trimesh` manifold, clearance, height, inner-bore, hub-fidelity, and impeller-to-shroud clearance verification -> `build/verify_<preset>.json`.
- `scripts/blender_render.py` — Headless Blender 5.1 studio renders (iso, side, overlay, and `--shroud` assembly).
- `scripts/analyze_aero.py` — Real STL geometry measurements (`mass`, `inertia`, radial pitch/solidity) + OEM-calibrated 1D BEMT (`docs/data/fan_data.{json,js}`).
- `scripts/export_web_assets.py` — Blender headless export of decimated `.glb` models (`docs/models/`) and OEM/custom JPEG renders (`docs/renders/`).
- `docs/` — Static GitHub Pages interactive analyzer (`index.html`, `styles.css`, `app.js`, Three.js 3D viewer + Chart.js P–Q/geometry charts).
- `build/` — Intermediate analysis JSONs, slot CSVs, canonical reference STLs, and verification reports.
- `output/` — Final watertight `.STL` and B-rep `.STEP` deliverables.
- `renders/` — Rendered JPEG previews (`*_iso.jpg`, `*_side.jpg`, `*_overlay.jpg`, `*_assembly.jpg`).

---

## Measured Original A12x25 Hub & Physical Frame Geometry
| Property | Measured Value |
|---|---|
| Source STL | `MajorHardware_src_files/files/A12x25_Fan.STL` (binary, 23,604 triangles) |
| Rotation axis (raw STL) | `Y` |
| Hub center (raw STL X, Z) | `(59.0623, 61.0499) mm` |
| Hub outer diameter / radius | `51.8500 mm` (`R_HUB_OUT = 25.925000 mm` exact in STEP) |
| Inner bore (ribbed) | `r = 18.604 mm` (rib tips) .. `20.029 mm` (groove root) |
| Top lip inner hole | `r = 9.930 mm` (`D = 19.860 mm`) |
| Sleeve total height | `16.7000 mm` (`Y = 0.1015 -> 16.8015 mm` in STL) |
| Original blades (STEP) | `9` blades, `R_tip = 55.250 mm` (`D = 110.50 mm`) |
| Physical frame (caliper measured) | Outer width `119.0 mm`, narrowest tunnel ID `112.1 mm` (3 front AAO steps up to `116 mm`), `21.3 mm` strut-to-front depth (~`20.3 mm` below ~1 mm hub inset) |
| Rotation direction | **CCW viewed from inlet (`+Y`/`+Z`, lip side)**, confirmed via face-normal thrust `ccw_thrust_down_score > 0` (`+0.285`) and physical fan comparison |

---

## Canonical Coordinate Frame & Rotation Convention
All scripts, exports, and verifications operate in the **canonical frame**:
1. Translate original coordinates by `(-cx, -y_min, -cz)` so the hub axis passes through `(0, 0)` and the sleeve bottom rests at `Y = 0`.
2. Rotate `+90°` about `X`: `(x, y, z) -> (x, -z, y)`.
3. Result:
   - **`Z` is the rotation axis**, **`+Z` is the inlet (lip side)**, `z = 0.0` is the sleeve bottom, `z_top = 16.7000 mm` is the lip top.
   - Right-handed coordinate system preserved.
   - Rotation is **CCW viewed from `+Z`**, so **`ROT_SIGN = +1`**.
   - Always parameterize blades using the rotational coordinate `phi` (positive = rotation direction) and convert via `theta = ROT_SIGN * phi`. Never hardcode sign flips elsewhere.

---

## Fan Designs (`scripts/fan_studio.py`, default `tunnel = 112.1 mm`, `clearance = 0.65 mm`, `R_TIP = 55.40 mm`)

| Design | Architecture | Height / Z Extent | Key Metrics |
|---|---|---|---|
| `tandem_spec` | 6+6 Tandem Bi-Plane (S1 `38°→20°`, `A=1.2 mm` tubercles; S2 `52°→28°`, `16.0°` / `3.0 mm` slot) | `17.57 mm` (`-0.87 .. 16.70`) | Slot `2.839 .. 3.602 mm`, `25.70 cm³` (`30.84 g`) |
| `tandem_showdown` | 6+6 Tandem Bi-Plane (S1 `34°→18°`, `A=0.8 mm` tubercles; S2 `46°→26°`, `13.5°` / `3.0 mm` slot) | `16.70 mm` (`0.00 .. 16.70`) | Slot `1.281 .. 1.965 mm`, `25.70 cm³` (`30.84 g`) |
| `turbo_mixedflow` | 2-part: 7+7 (`--blades N`) Full+Splitter Mixed-Flow Impeller + Hollow Nose Cone + Bolt-On `119×119 mm` Shroud | Impeller `39.00 mm` (`0..39.0`), Shroud `25.50 mm` (`17.7..43.2`) | Flat `z=0.0` support-free blade bottoms, `shroud_lift=2.5 mm`, `shroud_gap=1.40 mm`, shroud min clearance `1.73 mm` (`>= 1.34 mm` at `+2.0 mm` axial float) |
| `static_pressure` | 7-blade wide-chord (`22.5→29 mm`), 8% camber, forward-backward scimitar radiator rotor | `16.70 mm` (`0.00 .. 16.70`) | `26.05 cm³` (`31.25 g`) |
| `ring_shrouded` | 9-blade (`15→19 mm`, `38°→20°`) with integral rotating outer tip ring (`r=54.1..55.4 mm`) | `16.70 mm` (`0.00 .. 16.70`) | `27.38 cm³` (`32.86 g`) |

---

## Commands (PowerShell from project root)

### 1. List and build fan designs
```powershell
.\.venv\Scripts\python -u scripts\fan_studio.py list
.\.venv\Scripts\python -u scripts\fan_studio.py build all
# Custom tunnel / clearance / blade pairs / shroud clearances / rotation / T51R intake slots:
.\.venv\Scripts\python -u scripts\fan_studio.py build turbo_mixedflow --tunnel 112.1 --clearance 0.65 --blades 7 --shroud-gap 1.40 --shroud-lift 2.5 --rotation auto --t51r --render
```

### 2. Analyze original STL
```powershell
.\.venv\Scripts\python scripts\analyze_original.py
```

### 3. Verify exported meshes
```powershell
.\.venv\Scripts\python scripts\verify_mesh.py output\A12x25_tandem_showdown.stl --r-tip 55.40 --h-max 22.5
.\.venv\Scripts\python scripts\verify_mesh.py output\A12x25_turbo_mixedflow_impeller.stl --r-tip 55.40 --h-max 42.0 --shroud output\A12x25_turbo_mixedflow_shroud.stl
.\.venv\Scripts\python scripts\verify_mesh.py output\A12x25_turbo_mixedflow_shroud.stl --skip-hub --r-tip 85.0 --h-max 30.0
.\.venv\Scripts\python scripts\verify_mesh.py output\A12x25_static_pressure.stl --r-tip 55.40 --h-max 17.0
.\.venv\Scripts\python scripts\verify_mesh.py output\A12x25_ring_shrouded.stl --r-tip 55.40 --h-max 17.0
```

### 4. Render previews in Blender 5.1
```powershell
& "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" -b --python scripts/blender_render.py -- output/A12x25_turbo_mixedflow_impeller.stl renders/ --shroud output/A12x25_turbo_mixedflow_shroud.stl
& "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" -b --python scripts/blender_render.py -- output/A12x25_static_pressure.stl renders/
```

---

## Verification Requirements & Implementation Notes
- **Watertight & single body:** `is_watertight`, `is_winding_consistent`, `is_volume` must be `True`, `len(mesh.split()) == 1`, `volume > 0`.
- **Dimensions & clearances:** `R_max <= R_TIP + 0.005`, `height <= h_max + 0.005`, and for `turbo_mixedflow` impeller-to-shroud `min_clearance >= 0.5 mm` with `0` penetrations.
- **Rotation / thrust direction:** `rotation_matches_original` must be `True` — area-weighted `ccw_thrust_down_score = mean(-n_z * dot(n, e_ccw))` on blade faces (`> 0.10`) must match `build/original_canonical.stl` (`+0.285`).
- **Hub fidelity:** `step_hub_core_max_dev_mm < 0.02 mm` against `build/step_hub_canonical.stl` (20,000 samples at `r < R_HUB_OUT - 0.1`, excluding `>= R_HUB_OUT - 0.5` root zone; for spinner-topped impellers like `turbo_mixedflow`, uncovered hub sampled at `z <= 15.80 mm`).
- **CAD/Mesh caveats solved in `fan_core.py` & `builders/turbo_mixedflow.py`:**
  1. Cylindrical blade lofts use `BRepOffsetAPI_ThruSections(False, False)` + `CheckCompatibility(False)` + seam-opposite `Geom_CylindricalSurface` end caps.
  2. 3D mixed-flow turbo blades use `BRepOffsetAPI_ThruSections(False, False)` + `BRepFill_Filling(GeomAbs_C0)` end caps + `ShapeFix_Solid`, trimmed by the revolved meridional envelope.
  3. OpenCASCADE `export_stl` creates T-junction cracks across trimmed faces, and `revolve` touching `Axis.Z` creates pole slivers; therefore `.STL` exports use `manifold3d` boolean union of watertight component tessellations (and `manifold3d.CrossSection.revolve` for the hollow nose cone), while `.STEP` exports preserve exact B-rep solids.
