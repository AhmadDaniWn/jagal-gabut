"""Blender 4.5 preview renderer untuk 4 diorama 3D 2.5D Hybrid jagal-gabut.

Jalankan:
  blender --background --python render_jagal_gabut_preview.py

Output (folder renders/):
  - s01_pos_ronda.png
  - s02_jalan_desa_ratna.png
  - s03_rumah_pak_rt.png
  - s04_jalan_desa_pulang.png
"""
from __future__ import annotations

import math
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
OUT = ROOT / "renders"
OUT.mkdir(parents=True, exist_ok=True)


def reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_render(engine: str = "CYCLES", samples: int = 32) -> None:
    scene = bpy.context.scene
    scene.render.engine = engine
    scene.render.resolution_x = 720
    scene.render.resolution_y = 1280
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    if engine == "CYCLES":
        scene.cycles.device = "CPU"
        scene.cycles.samples = samples
        scene.cycles.use_denoising = False
        scene.cycles.max_bounces = 6

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.25

    # Compositor bloom selektif (Fog Glow)
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 1.15
    glare.mix = -0.35
    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], comp.inputs["Image"])


def setup_night_world() -> None:
    world = bpy.data.worlds.new("NightIndigo")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.025, 0.04, 0.11, 1.0)
        bg.inputs["Strength"].default_value = 0.9


def make_mat(name: str, color: tuple, rough: float = 0.65, emit: float = 0.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = rough
    if emit > 0.0:
        bsdf.inputs["Emission Color"].default_value = color
        bsdf.inputs["Emission Strength"].default_value = emit
    return mat


def add_box(name: str, loc: tuple, scale: tuple, mat: bpy.types.Material, rot: tuple = (0, 0, 0)) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    return obj


def add_cyl(name: str, loc: tuple, radius: float, depth: float, mat: bpy.types.Material, rot: tuple = (0, 0, 0)) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def add_cutout(name: str, img_name: str, loc: tuple, height: float = 1.75, rot_z: float = 0.0) -> bpy.types.Object | None:
    path = ASSETS / img_name
    if not path.exists():
        print(f"[WARN] Sprite tidak ditemukan: {path}")
        return None
    img = bpy.data.images.load(str(path), check_existing=True)
    aspect = img.size[0] / max(1, img.size[1])
    w = height * aspect
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(loc[0], loc[1], loc[2] + height * 0.5), rotation=(math.pi * 0.5, 0.0, rot_z))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (w, height, 1.0)
    mat = bpy.data.materials.new(f"Mat_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.45
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    obj.data.materials.append(mat)
    return obj


def add_light(name: str, kind: str, loc: tuple, energy: float, color: tuple, size: float = 0.6) -> None:
    data = bpy.data.lights.new(name, type=kind)
    data.energy = energy
    data.color = color
    if kind == "AREA":
        data.size = size
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = loc


def add_camera(loc: tuple, target: tuple, lens: float = 35.0, fstop: float = 2.8) -> None:
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.active_object
    cam.data.lens = lens
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = fstop
    from mathutils import Vector
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.focus_distance = direction.length
    bpy.context.scene.camera = cam


def render_to(filename: str) -> None:
    bpy.context.scene.render.filepath = str(OUT / filename)
    bpy.ops.render.render(write_still=True)
    print(f"[RENDERED] {OUT / filename}")


def scene_s01_pos_ronda() -> None:
    reset_scene()
    setup_render()
    setup_night_world()
    wood = make_mat("Wood", (0.28, 0.17, 0.09, 1.0), 0.72)
    red = make_mat("Red", (0.68, 0.12, 0.12, 1.0), 0.55)
    white = make_mat("White", (0.9, 0.88, 0.82, 1.0), 0.55)
    bulb = make_mat("Bulb", (1.0, 0.82, 0.45, 1.0), 0.2, emit=12.0)

    add_box("Floor", (0, 0, -0.05), (5.0, 4.0, 0.1), wood)
    for x in (-2.0, 2.0):
        add_box(f"Post_{x}", (x, -1.2, 1.35), (0.16, 0.16, 2.7), wood)
        add_box(f"PostB_{x}", (x, 1.2, 1.35), (0.16, 0.16, 2.7), wood)
    # Dinding silang merah-putih
    add_box("CrossR", (-1.1, 1.15, 0.9), (1.8, 0.08, 0.16), red, (0, 0.48, 0))
    add_box("CrossW", (-1.1, 1.15, 0.9), (1.8, 0.08, 0.16), white, (0, -0.48, 0))
    add_box("CrossR2", (1.1, 1.15, 0.9), (1.8, 0.08, 0.16), red, (0, -0.48, 0))
    add_box("CrossW2", (1.1, 1.15, 0.9), (1.8, 0.08, 0.16), white, (0, 0.48, 0))
    # Meja kopi + 2 cangkir
    add_box("Table", (0.0, -0.1, 0.55), (1.2, 0.65, 0.08), wood)
    add_cyl("Cup1", (-0.28, -0.1, 0.66), 0.07, 0.13, white)
    add_cyl("Cup2", (0.28, -0.1, 0.66), 0.07, 0.13, white)
    # Kentongan bambu gantung
    add_cyl("Kentongan", (-1.65, -0.4, 1.85), 0.09, 0.72, make_mat("Bamboo", (0.58, 0.45, 0.2, 1.0), 0.5))
    # Papan Pos Ronda + lampu bohlam
    add_cutout("Sign", "sign_pos_ronda.png", (0.0, 1.05, 1.88), height=0.68)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, location=(0.0, -0.2, 2.32))
    bpy.context.active_object.data.materials.append(bulb)

    add_cutout("BangJago", "bang_jago_pose.png", (-0.82, 0.18, 0.0), height=1.82)
    add_cutout("Doel", "doel_coffee.png", (0.78, 0.18, 0.0), height=1.74)

    add_light("WarmBulb", "POINT", (0.0, -0.2, 2.2), 160.0, (1.0, 0.76, 0.42))
    add_light("MoonRim", "AREA", (2.6, 2.4, 3.2), 95.0, (0.45, 0.62, 1.0), size=2.2)
    add_camera((0.0, -4.8, 1.35), (0.0, 0.2, 1.05), lens=36.0, fstop=2.8)
    render_to("s01_pos_ronda.png")


def scene_s02_jalan_desa_ratna() -> None:
    reset_scene()
    setup_render()
    setup_night_world()
    asphalt = make_mat("Asphalt", (0.07, 0.075, 0.085, 1.0), 0.85)
    metal = make_mat("BikeMetal", (0.14, 0.34, 0.52, 1.0), 0.38)
    rubber = make_mat("Tire", (0.03, 0.03, 0.035, 1.0), 0.9)
    wood = make_mat("BasketWood", (0.38, 0.25, 0.12, 1.0), 0.75)
    veggie = make_mat("Veggie", (0.18, 0.56, 0.2, 1.0), 0.6)

    add_box("Road", (0, 0, -0.05), (5.5, 16.0, 0.1), asphalt)
    # Motor bebek + rak keranjang sayur kayu bertingkat
    add_cyl("WheelF", (0.0, -1.0, 0.32), 0.32, 0.12, rubber, (0, math.pi * 0.5, 0))
    add_cyl("WheelR", (0.0, 0.45, 0.32), 0.32, 0.12, rubber, (0, math.pi * 0.5, 0))
    add_box("Body", (0.0, -0.25, 0.68), (0.32, 1.45, 0.46), metal)
    add_box("Rack1", (0.0, 0.55, 0.88), (0.72, 0.65, 0.32), wood)
    add_box("Rack2", (0.0, 0.55, 1.24), (0.64, 0.56, 0.26), wood)
    add_box("VeggieTop", (0.0, 0.55, 1.42), (0.54, 0.46, 0.16), veggie)

    add_cutout("Ratna", "mbak_ratna.png", (-0.82, -0.25, 0.0), height=1.78)
    add_cutout("Doel", "doel_coffee.png", (1.05, 0.95, 0.0), height=1.68)
    add_cutout("BangJagoPanik", "bang_jago_panik.png", (1.55, 1.75, 0.0), height=1.72)

    add_light("Headlight", "POINT", (0.0, -1.35, 0.95), 140.0, (1.0, 0.88, 0.62))
    add_light("StreetLamp", "AREA", (-2.1, -1.8, 3.6), 130.0, (1.0, 0.78, 0.46), size=1.4)
    add_camera((0.35, -5.2, 1.32), (0.15, 0.45, 0.98), lens=35.0, fstop=2.8)
    render_to("s02_jalan_desa_ratna.png")


def scene_s03_rumah_pak_rt() -> None:
    reset_scene()
    setup_render()
    setup_night_world()
    wood = make_mat("PorchWood", (0.26, 0.15, 0.08, 1.0), 0.7)
    wall = make_mat("Wall", (0.52, 0.44, 0.34, 1.0), 0.75)
    bulb = make_mat("Bulb", (1.0, 0.84, 0.48, 1.0), 0.2, emit=10.0)

    add_box("Porch", (0, 0, -0.05), (5.8, 4.4, 0.1), wood)
    add_box("BackWall", (0, 1.85, 1.5), (5.8, 0.18, 3.1), wall)
    add_box("Table", (0.25, 0.25, 0.56), (1.1, 0.65, 0.08), wood)
    add_box("Chair", (-0.85, 0.45, 0.38), (0.52, 0.52, 0.72), wood)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.1, location=(0.0, 0.4, 2.45))
    bpy.context.active_object.data.materials.append(bulb)

    add_cutout("PakRT", "pak_rt.png", (0.0, 0.75, 0.0), height=1.82)
    add_cutout("BangJago", "bang_jago_panik.png", (-1.12, -0.22, 0.0), height=1.74)
    add_cutout("Doel", "doel_coffee.png", (1.12, -0.22, 0.0), height=1.7)

    add_light("PorchWarm", "POINT", (0.0, 0.35, 2.3), 175.0, (1.0, 0.76, 0.4))
    add_light("FillCool", "AREA", (2.8, -2.5, 2.8), 65.0, (0.48, 0.62, 1.0), size=2.0)
    add_camera((0.0, -4.9, 1.34), (0.0, 0.25, 1.05), lens=36.0, fstop=2.8)
    render_to("s03_rumah_pak_rt.png")


def scene_s04_jalan_desa_pulang() -> None:
    reset_scene()
    setup_render()
    setup_night_world()
    asphalt = make_mat("Asphalt", (0.06, 0.065, 0.08, 1.0), 0.85)
    pole = make_mat("Pole", (0.16, 0.16, 0.18, 1.0), 0.5)
    bulb = make_mat("Lamp", (1.0, 0.82, 0.44, 1.0), 0.2, emit=14.0)

    add_box("Road", (0, 0, -0.05), (5.5, 18.0, 0.1), asphalt)
    for y in (-1.2, 4.0):
        add_cyl(f"LampPost_{y}", (-1.9, y, 1.85), 0.06, 3.7, pole)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, location=(-1.45, y, 3.55))
        bpy.context.active_object.data.materials.append(bulb)
        add_light(f"StreetLight_{y}", "POINT", (-1.45, y, 3.4), 190.0, (1.0, 0.78, 0.42))

    add_cutout("BangJago", "bang_jago_pose.png", (-0.42, 0.2, 0.0), height=1.8)
    add_cutout("Doel", "doel_coffee.png", (0.42, 0.2, 0.0), height=1.74)

    add_light("NightFill", "AREA", (2.6, -2.0, 3.4), 70.0, (0.42, 0.58, 1.0), size=2.4)
    add_camera((0.0, -5.0, 1.38), (0.0, 0.4, 1.08), lens=34.0, fstop=2.8)
    render_to("s04_jalan_desa_pulang.png")


def main() -> None:
    scene_s01_pos_ronda()
    scene_s02_jalan_desa_ratna()
    scene_s03_rumah_pak_rt()
    scene_s04_jalan_desa_pulang()


if __name__ == "__main__":
    main()
