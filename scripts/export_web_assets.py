"""Export decimated smooth-shaded GLB 3D models and OEM GPU renders into docs/.

Run via Blender 5.1 headless:
    blender.exe -b --python scripts/export_web_assets.py
"""

from __future__ import annotations

import math
import shutil
import subprocess
import sys
from pathlib import Path
import bpy


ROOT = Path(__file__).resolve().parent.parent
BUILD_DIR = ROOT / "build"
OUTPUT_DIR = ROOT / "output"
RENDERS_DIR = ROOT / "renders"
DOCS_DIR = ROOT / "docs"
MODELS_OUT = DOCS_DIR / "models"
RENDERS_OUT = DOCS_DIR / "renders"

TARGET_POLYS = 22000


def make_pbr_material(
    name: str,
    color: tuple[float, float, float, float],
    metallic: float,
    roughness: float,
    alpha: float = 1.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Alpha"].default_value = alpha
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if alpha < 0.99 and hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    return mat


def export_decimated_glb(
    src_stl: Path,
    dst_glb: Path,
    color: tuple[float, float, float, float],
    metallic: float,
    roughness: float,
    alpha: float = 1.0,
    target_polys: int = TARGET_POLYS,
) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=str(src_stl))
    obj = bpy.context.active_object
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    # Scale 110 mm -> 1.10 scene units while keeping canonical origin (0, 0, 0) intact
    obj.scale = (0.01, 0.01, 0.01)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    n_polys = len(obj.data.polygons)
    if n_polys > target_polys:
        dec = obj.modifiers.new(name="Decimate", type="DECIMATE")
        dec.decimate_type = "COLLAPSE"
        dec.ratio = float(target_polys) / float(n_polys)
        bpy.ops.object.modifier_apply(modifier=dec.name)

    for poly in obj.data.polygons:
        poly.use_smooth = True

    es = obj.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es.split_angle = math.radians(35.0)
    es.use_edge_angle = True
    bpy.ops.object.modifier_apply(modifier=es.name)

    mat = make_pbr_material(dst_glb.stem, color, metallic, roughness, alpha=alpha)
    obj.data.materials.append(mat)

    dst_glb.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(dst_glb),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_materials="EXPORT",
        export_normals=True,
        export_draco_mesh_compression_enable=False,
    )
    size_kb = dst_glb.stat().st_size / 1024.0
    print(f"Exported {dst_glb.name:34s} | polys: {n_polys:6d} -> {len(obj.data.polygons):6d} | {size_kb:7.1f} KB")


def sync_web_renders() -> None:
    RENDERS_OUT.mkdir(parents=True, exist_ok=True)
    for src in sorted(RENDERS_DIR.glob("*.jpg")):
        if src.name.startswith("932414641_"):
            continue
        shutil.copy2(src, RENDERS_OUT / src.name)
        print(f"Copied render -> docs/renders/{src.name}")


def render_original_noctua_previews() -> None:
    orig_stl = BUILD_DIR / "original_canonical.stl"
    if not orig_stl.exists():
        raise FileNotFoundError(f"Missing {orig_stl}")
    blender_exe = Path(bpy.app.binary_path)
    render_script = ROOT / "scripts" / "blender_render.py"
    tmp_dir = BUILD_DIR / "_orig_render_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            str(blender_exe),
            "-b",
            "--python",
            str(render_script),
            "--",
            str(orig_stl),
            str(tmp_dir),
            "--format",
            "jpg",
        ],
        check=True,
    )
    for view in ("iso", "side"):
        src = tmp_dir / f"original_canonical_{view}.jpg"
        dst = RENDERS_OUT / f"original_noctua_{view}.jpg"
        if src.exists():
            shutil.copy2(src, dst)
            print(f"Saved OEM render -> docs/renders/{dst.name}")
    shutil.rmtree(tmp_dir, ignore_errors=True)


def main() -> None:
    MODELS_OUT.mkdir(parents=True, exist_ok=True)
    RENDERS_OUT.mkdir(parents=True, exist_ok=True)

    specs = [
        (BUILD_DIR / "original_canonical.stl", MODELS_OUT / "original_noctua.glb", (0.478, 0.267, 0.192, 1.0), 0.18, 0.34, 1.0, 24000),
        (OUTPUT_DIR / "A12x25_turbo_mixedflow_impeller.stl", MODELS_OUT / "turbo_mixedflow_impeller.glb", (0.62, 0.68, 0.76, 1.0), 0.45, 0.28, 1.0, 22000),
        (OUTPUT_DIR / "A12x25_turbo_mixedflow_shroud.stl", MODELS_OUT / "turbo_mixedflow_shroud.glb", (0.45, 0.82, 0.98, 1.0), 0.05, 0.18, 0.28, 16000),
        (OUTPUT_DIR / "A12x25_tandem_showdown.stl", MODELS_OUT / "tandem_showdown.glb", (0.62, 0.68, 0.76, 1.0), 0.45, 0.28, 1.0, 22000),
        (OUTPUT_DIR / "A12x25_tandem_spec.stl", MODELS_OUT / "tandem_spec.glb", (0.62, 0.68, 0.76, 1.0), 0.45, 0.28, 1.0, 22000),
        (OUTPUT_DIR / "A12x25_static_pressure.stl", MODELS_OUT / "static_pressure.glb", (0.62, 0.68, 0.76, 1.0), 0.45, 0.28, 1.0, 22000),
        (OUTPUT_DIR / "A12x25_ring_shrouded.stl", MODELS_OUT / "ring_shrouded.glb", (0.62, 0.68, 0.76, 1.0), 0.45, 0.28, 1.0, 22000),
    ]

    for src_stl, dst_glb, color, metallic, roughness, alpha, target_polys in specs:
        if not src_stl.exists():
            raise FileNotFoundError(f"Missing STL: {src_stl}")
        export_decimated_glb(src_stl, dst_glb, color, metallic, roughness, alpha=alpha, target_polys=target_polys)

    sync_web_renders()
    render_original_noctua_previews()
    print("\nAll web 3D models and renders exported cleanly.")


if __name__ == "__main__":
    main()
