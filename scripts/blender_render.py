"""Headless Blender 5.x render script for A12x25 rotor & shroud STL previews.

Supports Cycles GPU across vendors (OPTIX / CUDA / HIP / ONEAPI / METAL)
with automatic fallback to EEVEE / Cycles CPU (or forced via --device cpu).

Usage:
    blender.exe -b --python scripts/blender_render.py -- <rotor.stl> <out_dir> [--shroud <shroud.stl>] [--format jpg|png|both] [--device auto|gpu|cpu]
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector


def parse_args() -> tuple[Path, Path, Path | None, str, str]:
    argv = sys.argv
    args = argv[argv.index("--") + 1 :] if "--" in argv else []
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("stl_path")
    parser.add_argument("out_dir")
    parser.add_argument("--shroud", default=None)
    parser.add_argument("--format", choices=["jpg", "png", "both"], default="jpg")
    parser.add_argument("--device", choices=["auto", "gpu", "cpu"], default="auto")
    ns = parser.parse_args(args)
    shroud = Path(ns.shroud).resolve() if ns.shroud else None
    return Path(ns.stl_path).resolve(), Path(ns.out_dir).resolve(), shroud, ns.format, ns.device


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _apply_color_management(scene: bpy.types.Scene, exposure: float) -> None:
    for vt in ("AgX", "Filmic"):
        try:
            scene.view_settings.view_transform = vt
            break
        except Exception:
            continue
    scene.view_settings.exposure = exposure


def set_render_engine(device_mode: str = "auto") -> str:
    scene = bpy.context.scene
    if device_mode != "cpu":
        # Prefer Cycles GPU across NVIDIA (OPTIX/CUDA), AMD (HIP), Intel (ONEAPI), Apple (METAL)
        try:
            scene.render.engine = "CYCLES"
            cprefs = bpy.context.preferences.addons["cycles"].preferences
            for backend in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
                try:
                    cprefs.compute_device_type = backend
                    cprefs.get_devices()
                    gpu_devs = [d for d in cprefs.devices if d.type == backend]
                    if gpu_devs:
                        for d in cprefs.devices:
                            d.use = d.type == backend
                        scene.cycles.device = "GPU"
                        scene.cycles.samples = 96
                        scene.cycles.use_denoising = True
                        dev_names = ", ".join(f"{d.name} ({d.type})" for d in gpu_devs)
                        print(f"Cycles GPU active: {dev_names}")
                        _apply_color_management(scene, 0.25)
                        return f"CYCLES_GPU_{backend}"
                except Exception as exc:
                    print(f"Cycles {backend} unavailable: {exc}")
        except Exception as exc:
            print(f"Cycles init failed: {exc}")

    if device_mode == "cpu":
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = 48
        scene.cycles.use_denoising = True
        _apply_color_management(scene, 0.25)
        return "CYCLES_CPU"

    for engine in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        try:
            scene.render.engine = engine
            if engine == "CYCLES":
                scene.cycles.device = "CPU"
                scene.cycles.samples = 48
                scene.cycles.use_denoising = True
            break
        except Exception:
            continue
    _apply_color_management(scene, 0.2)
    return "CYCLES_CPU" if scene.render.engine == "CYCLES" else scene.render.engine


def make_world() -> None:
    world = bpy.data.worlds.new("DarkStudio")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.045, 0.055, 0.075, 1.0)
        bg.inputs[1].default_value = 1.1


def make_rotor_material(name: str = "RotorMetallic") -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.45
    bsdf.inputs["Roughness"].default_value = 0.26

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (0.50, 0.54, 0.60, 1.0)
    mix.inputs[7].default_value = (0.15, 0.78, 0.98, 1.0)
    nt.links.new(lw.outputs["Fresnel"], mix.inputs[0])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_shroud_glass_material(name: str = "ShroudGlass") -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.55, 0.85, 0.98, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.05
    bsdf.inputs["Roughness"].default_value = 0.14
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.55
    bsdf.inputs["Alpha"].default_value = 0.42
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    return mat


def make_ghost_material(
    name: str = "OriginalGhost",
    color=(0.95, 0.50, 0.18, 1.0),
    alpha: float = 0.30,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = 0.15
    bsdf.inputs["Roughness"].default_value = 0.35
    bsdf.inputs["Alpha"].default_value = alpha
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    return mat


def add_area_light(
    name: str,
    loc: tuple[float, float, float],
    target: Vector,
    energy: float,
    size: float,
    color=(1.0, 1.0, 1.0),
) -> None:
    light_data = bpy.data.lights.new(name=name, type="AREA")
    light_data.energy = energy
    light_data.size = size
    light_data.color = color
    light_obj = bpy.data.objects.new(name, light_data)
    bpy.context.collection.objects.link(light_obj)
    light_obj.location = Vector(loc)
    direction = target - light_obj.location
    light_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def import_stl(filepath: Path) -> bpy.types.Object:
    bpy.ops.wm.stl_import(filepath=str(filepath))
    obj = bpy.context.active_object
    obj.scale = (0.01, 0.01, 0.01)
    # Smooth curved blade surfaces while keeping sharp trailing edges and holes crisp
    for poly in obj.data.polygons:
        poly.use_smooth = True
    mod = obj.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    mod.split_angle = math.radians(32.0)
    mod.use_edge_angle = True
    return obj


def setup_camera(
    name: str, loc: tuple[float, float, float], target: Vector, lens: float = 50.0
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.clip_start = 0.01
    cam_data.clip_end = 100.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = Vector(loc)
    direction = target - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return cam_obj


def render_view(scene: bpy.types.Scene, out_dir: Path, base_name: str, fmt: str) -> None:
    targets = ["jpg", "png"] if fmt == "both" else [fmt]
    for ext in targets:
        if ext == "jpg":
            scene.render.image_settings.file_format = "JPEG"
            scene.render.image_settings.quality = 95
        else:
            scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = str(out_dir / f"{base_name}.{ext}")
        bpy.ops.render.render(write_still=True)


def main() -> None:
    stl_path, out_dir, shroud_path, fmt, device_mode = parse_args()
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = stl_path.stem.replace("A12x25_tandem_", "").replace("A12x25_", "")

    clear_scene()
    engine = set_render_engine(device_mode)
    print(f"Blender render engine: {engine}")
    make_world()

    scene = bpy.context.scene
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100

    rotor = import_stl(stl_path)
    rotor.data.materials.append(make_rotor_material())

    bpy.context.view_layer.update()
    z_max_world = max(v[2] for v in rotor.bound_box) * 0.01
    is_tall = z_max_world > 0.25 or shroud_path is not None
    target = Vector((0.0, 0.0, 0.17 if is_tall else 0.08))
    iso_loc = (1.35, -1.45, 1.65) if is_tall else (1.15, -1.25, 1.45)
    side_loc = (0.0, -2.35, 0.19) if is_tall else (0.0, -2.10, 0.14)

    add_area_light("KeyLight", (1.5, -1.4, 2.0), target, energy=240.0, size=1.8, color=(1.0, 0.98, 0.95))
    add_area_light("FillLight", (-1.8, -1.0, 1.0), target, energy=120.0, size=2.2, color=(0.80, 0.90, 1.0))
    add_area_light("RimLight", (-0.8, 1.8, 1.2), target, energy=200.0, size=1.5, color=(0.35, 0.88, 1.0))
    add_area_light("UnderFill", (0.4, -1.2, -1.2), target, energy=55.0, size=2.0, color=(0.85, 0.92, 1.0))

    cam_iso = setup_camera("CamIso", iso_loc, target, lens=52.0)
    scene.camera = cam_iso
    render_view(scene, out_dir, f"{stem}_iso", fmt)

    cam_side = setup_camera("CamSide", side_loc, target, lens=62.0)
    scene.camera = cam_side
    render_view(scene, out_dir, f"{stem}_side", fmt)

    if shroud_path is not None and shroud_path.exists():
        shroud = import_stl(shroud_path)
        shroud.data.materials.append(make_shroud_glass_material())
        scene.camera = cam_iso
        render_view(scene, out_dir, f"{stem}_assembly", fmt)
    elif "shroud" not in stem:
        orig_canon = stl_path.resolve().parent.parent / "build" / "original_canonical.stl"
        if orig_canon.exists():
            orig = import_stl(orig_canon)
            orig.data.materials.append(make_ghost_material())
            scene.camera = cam_iso
            render_view(scene, out_dir, f"{stem}_overlay", fmt)

    print(f"Rendered views ({fmt}) for {stl_path.name} into {out_dir}")


if __name__ == "__main__":
    main()
