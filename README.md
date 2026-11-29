# Noctua NF-A12x25 Multi-Fan Parametric CAD Studio

[![Live 3D Analyzer](https://img.shields.io/badge/Live_3D_Analyzer-olavxxx.github.io%2FOpenFanBlade-4f9cf9?logo=github)](https://olavxxx.github.io/OpenFanBlade/)

**Live demo:** https://olavxxx.github.io/OpenFanBlade/

Modular `build123d` + `manifold3d` parametric CAD studio for generating, verifying, and rendering custom 3D-printable replacement rotors (and a bolt-on front shroud) for the **Noctua NF-A12x25** frame.

Every rotor preserves the exact donor motor hub sleeve (`R_hub = 25.925 mm`, ribbed inner bore, and CCW inlet rotation direction) from MajorHardware's NF-A12x25 model while building custom B-rep `.STEP` and watertight single-body `.STL` fan architectures around it.

---

## Preview Gallery

| `turbo_mixedflow` (7+7 + Bolt-On Shroud) | `turbo_mixedflow` Shroud (`+2.5 mm` Lift) | `tandem_showdown` (6+6 Bi-Plane) |
| :---: | :---: | :---: |
| ![Turbo Mixed-Flow Assembly](renders/turbo_mixedflow_impeller_assembly.jpg) | ![Turbo Bolt-On Shroud](renders/turbo_mixedflow_shroud_iso.jpg) | ![Tandem Showdown](renders/showdown_iso.jpg) |

| `static_pressure` (7-Blade Scimitar) | `ring_shrouded` (9-Blade Tip Ring) | `tandem_spec` (6+6 Bi-Plane Spec) |
| :---: | :---: | :---: |
| ![Static Pressure Scimitar](renders/static_pressure_iso.jpg) | ![Ring Shrouded](renders/ring_shrouded_iso.jpg) | ![Tandem Spec](renders/spec_iso.jpg) |

---

## Fan Designs (5 Architectures, 6 Printable Parts)

Default tunnel geometry is matched to a measured NF-A12x25 frame (`112.1 mm` narrowest tunnel ID, `0.65 mm` radial tip clearance, `R_tip = 55.40 mm`, CCW rotation from inlet):

| Design | Architecture | Height (`Z`) | Highlights |
|---|---|---:|---|
| `turbo_mixedflow` | 2-part: **7+7** (`--blades N`) Full + Splitter Mixed-Flow Impeller + Hollow Nose Cone + Bolt-On `119×119 mm` Front Shroud | Impeller `39.00 mm`<br>Shroud `25.50 mm` | Support-free flat `z = 0.0 mm` blade bottoms, `shroud_lift = 2.5 mm`, `shroud_gap = 1.40 mm` (`1.73 mm` nominal / `>= 1.34 mm` clearance at `+2.0 mm` axial float), optional `--t51r` intake slots |
| `tandem_showdown` | 6+6 Tandem Bi-Plane (S1 `34°→18°` with `0.8 mm` tubercles; S2 `46°→26°`, `13.5°` slot) | `16.70 mm` | Fits inside standard 25 mm frame envelope (`Z = 0.00..16.70 mm`) |
| `tandem_spec` | 6+6 Tandem Bi-Plane (S1 `38°→20°` with `1.2 mm` tubercles; S2 `52°→28°`, `16.0°` slot) | `17.57 mm` | Higher pitch tandem spec with enlarged `2.84–3.60 mm` inter-stage slot |
| `static_pressure` | 7-blade wide-chord (`22.5→29 mm`), 8% camber, forward-backward scimitar radiator rotor | `16.70 mm` | High solidity radiator rotor (`Z = 0.00..16.70 mm`) |
| `ring_shrouded` | 9-blade swept rotor (`15→19 mm`, `38°→20°`) with integral rotating outer tip ring (`r = 54.1..55.4 mm`) | `16.70 mm` | Reduces tip-vortex noise while staying inside `16.70 mm` |

---

## Quick Start

### One-Paste Startup Script (Windows PowerShell)
Installs dependencies in `.venv`, analyzes the donor hub, and opens the interactive 3D web analyzer in your browser:
```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python scripts\analyze_original.py
# Optional: generate all .stl / .step fan deliverables into output/
# .\.venv\Scripts\python -u scripts\fan_studio.py build all
.\.venv\Scripts\python scripts\serve_docs.py
```

### One-Paste Startup Script (macOS / Linux)
```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/analyze_original.py
# Optional: generate all .stl / .step fan deliverables into output/
# .venv/bin/python -u scripts/fan_studio.py build all
.venv/bin/python scripts/serve_docs.py
```

### 1. Create Python 3.12 environment and install dependencies
```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

### 2. Analyze donor hub (first run / generates `build/hub_analysis.json`)
```powershell
.\.venv\Scripts\python scripts\analyze_original.py
```
*(If you excluded `MajorHardware_src_files/` locally, download `A12x25_Fan.STEP` and `A12x25_Fan.STL` from [Thingiverse #5893432](https://www.thingiverse.com/thing:5893432) into `MajorHardware_src_files/files/` first.)*

### 3. List and build fan designs
```powershell
.\.venv\Scripts\python -u scripts\fan_studio.py list
.\.venv\Scripts\python -u scripts\fan_studio.py build all

# Example: customize tunnel ID, clearance, blade pairs, shroud lift/gap, rotation direction, or T51R slots
.\.venv\Scripts\python -u scripts\fan_studio.py build turbo_mixedflow --tunnel 112.1 --clearance 0.65 --blades 7 --shroud-gap 1.40 --shroud-lift 2.5 --rotation auto --t51r --render
```

### 4. Verify exported meshes (`trimesh`)
Checks watertightness, single body, outer radius, height, `< 0.02 mm` STEP hub core fidelity, CCW rotation thrust direction, and impeller-to-shroud clearance:
```powershell
.\.venv\Scripts\python scripts\verify_mesh.py output\A12x25_turbo_mixedflow_impeller.stl --r-tip 55.40 --h-max 42.0 --shroud output\A12x25_turbo_mixedflow_shroud.stl
.\.venv\Scripts\python scripts\verify_mesh.py output\A12x25_turbo_mixedflow_shroud.stl --skip-hub --r-tip 85.0 --h-max 30.0
```

### 5. Headless Blender renders (GPU & CPU)
[`scripts/blender_render.py`](scripts/blender_render.py) automatically selects Cycles GPU across vendors (**NVIDIA `OPTIX`/`CUDA`**, **AMD `HIP`**, **Intel `ONEAPI`**, **Apple Silicon `METAL`**) and falls back automatically to EEVEE or Cycles CPU (`--device cpu` forces CPU):
```powershell
blender -b --python scripts/blender_render.py -- output/A12x25_turbo_mixedflow_impeller.stl renders/ --shroud output/A12x25_turbo_mixedflow_shroud.stl
```

### 6. Interactive Web Analyzer & 3D Viewer (`docs/`)
A static GitHub Pages dashboard lives in [`docs/`](docs/index.html) (`5.6 MB` total) with a Three.js 3D viewer, GPU studio renders, real STL radial geometry measurements, and an OEM-calibrated 1D BEMT + 1.68 W motor-limit estimator:

**▶ Live site: https://olavxxx.github.io/OpenFanBlade/**

```powershell
# Launch local viewer (auto-opens browser) or rebuild web assets:
.\.venv\Scripts\python scripts\serve_docs.py
# Or rebuild BEMT data + .glb models first:
.\.venv\Scripts\python scripts\analyze_aero.py
blender -b --python scripts/export_web_assets.py
# Alternative stdlib server without auto-opening browser:
.\.venv\Scripts\python -m http.server 8000 -d docs
```
To host it on GitHub Pages: open repository **Settings → Pages → Deploy from a branch (`main` / `docs`)**. This repo is already configured — the live URL is https://olavxxx.github.io/OpenFanBlade/.

---

## FDM Printing & Fit Notes

- **Support-free impeller base:** `turbo_mixedflow` blades end cleanly at `z = 0.0 mm` flush with the hub base for clean bed adhesion without overhangs at the first layers.
- **0.4 mm nozzle friendly:** Mixed-flow blades use cosine airfoil spacing with `>= 0.88 mm` CAD thickness (`> 1.0 mm` measured wall width) so no missing slicer toolpaths occur near the base.
- **Motor axial float tolerance:** Noctua SSO2 magnetic bearings have slight axial float under thrust. The bolt-on turbo shroud includes a **`+2.5 mm` lifted barrel** (`--shroud-lift 2.5`) and **`1.40 mm` radial gap** (`--shroud-gap 1.40`), maintaining `1.73 mm` nominal clearance and **`>= 1.34 mm`** even at `+2.0 mm` combined hub seating + axial motor float.
- **Filament recommendation:** PETG, PETG-CF, PA-CF, or ABS/ASA with `>= 3` perimeters. Use clean dry filament and avoid excessive force on the motor shaft when pressing onto the steel motor hub.

---

## Credits & License

- **Authors & Copyright:** Copyright © 2026 **Olai Sundal Mjelde & Olav Alexander Mjelde**
- **License:** [**CC BY-NC-SA 4.0**](LICENSE) (Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International) across all scripts, 3D designs, renders, and documentation in this repository.
- **Donor Hub Attribution:** The internal ribbed motor hub sleeve in `MajorHardware_src_files/files/A12x25_Fan.STEP` and `MajorHardware_src_files/files/A12x25_Fan.STL` is reused from [A12x25 by MajorHardware](https://www.thingiverse.com/thing:5893432) under the **Creative Commons – Attribution (CC BY)** license.
