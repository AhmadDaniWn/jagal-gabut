"""Blender 4.5 Cycles CPU preview renderer v2 untuk 4 diorama 2.5D Hybrid jagal-gabut.

Fitur v2:
- PBR 4-Pilar lengkap (rough plaster 0.85, wood 0.72, glossy terracotta 0.18,
  dry asphalt 0.84 + wet puddle 0.05, metallic motor 0.55 + clearcoat 1.0, glass IOR 1.5)
- AgX, AO, shallow DoF, sample_clamp_direct/indirect=6.0, Fog Glow bloom selektif rendah
- Kerucut cahaya volumetrik lembut (opacity <= 0.10) di bohlam, lampu jalan, dan motor
- Set dressing ramai untuk 4 scene (s01..s04)

Jalankan:
  blender --background --python render_jagal_gabut_preview.py
"""
from __future__ import annotations

import math
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
OUT = ROOT / "renders"
OUT.mkdir(parents=True, exist_ok=True)


def set_input(node, names: tuple[str, ...], value) -> None:
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return


def reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_render(samples: int = 28) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.use_denoising = False
    scene.cycles.sample_clamp_direct = 6.0
    scene.cycles.sample_clamp_indirect = 6.0
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2

    scene.render.resolution_x = 720
    scene.render.resolution_y = 1280
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    # AgX color management
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.15

    # Compositor: subtle selective Fog Glow so signs never glare
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()
    rl = tree.nodes.new("CompositorNodeRLayers")
    glare = tree.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "MEDIUM"
    glare.threshold = 1.9
    glare.mix = -0.82
    glare.size = 6
    comp = tree.nodes.new("CompositorNodeComposite")
    tree.links.new(rl.outputs["Image"], glare.inputs["Image"])
    tree.links.new(glare.outputs["Image"], comp.inputs["Image"])


def setup_world(horizon=(0.04, 0.06, 0.14, 1.0), zenith=(0.012, 0.02, 0.06, 1.0), strength: float = 0.55) -> None:
    scene = bpy.context.scene
    world = bpy.data.worlds.new("NightWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength

    # Optional downloaded CC0 HDRI night sky
    hdri_candidates = [ROOT / "hdri" / "night.hdr", ASSETS / "night_hdri.hdr", ROOT / "night.hdr"]
    hdri_path = next((p for p in hdri_candidates if p.exists() and p.stat().st_size > 10_000), None)
    if hdri_path:
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(hdri_path))
        bg.inputs["Strength"].default_value = 0.45
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = horizon
        ramp.color_ramp.elements[1].position = 0.55
        ramp.color_ramp.elements[1].color = zenith
        nt.links.new(tex_coord.outputs["Generated"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def make_pbr_mat(
    name: str,
    color: tuple[float, float, float, float],
    roughness: float = 0.65,
    metallic: float = 0.0,
    coat: float = 0.0,
    ior: float = 1.45,
    bump_scale: float = 0.0,
    bump_strength: float = 0.0,
    noise_mix: float = 0.0,
    emission: tuple[float, float, float, float] | None = None,
    emission_strength: float = 0.0,
    transmission: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    set_input(bsdf, ("Base Color",), color)
    set_input(bsdf, ("Roughness",), roughness)
    set_input(bsdf, ("Metallic",), metallic)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), coat)
    set_input(bsdf, ("IOR",), ior)
    set_input(bsdf, ("Transmission Weight", "Transmission"), transmission)
    if emission is not None and emission_strength > 0.0:
        set_input(bsdf, ("Emission Color", "Emission"), emission)
        set_input(bsdf, ("Emission Strength",), emission_strength)
    if bump_scale > 0.0 and bump_strength > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 6.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.02
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        if noise_mix > 0.0:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.inputs["Factor"].default_value = noise_mix
            mix.inputs[6].default_value = color
            mix.inputs[7].default_value = (color[0] * 0.72, color[1] * 0.72, color[2] * 0.72, 1.0)
            nt.links.new(noise.outputs["Fac"], mix.inputs["Factor"])
            nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    return mat


def make_alpha_cone_mat(name: str, color=(1.0, 0.88, 0.56, 1.0), opacity: float = 0.08) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = color
    emit.inputs["Strength"].default_value = 1.6
    mix.inputs["Fac"].default_value = min(opacity, 0.10)
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def add_light_cone(loc, rot=(0.0, 0.0, 0.0), r1=0.08, r2=1.25, depth=2.6, color=(1.0, 0.88, 0.56, 1.0), opacity=0.075):
    bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=r2, radius2=r1, depth=depth, location=loc, rotation=rot)
    cone = bpy.context.active_object
    cone.data.materials.append(make_alpha_cone_mat("ConeMat", color=color, opacity=opacity))
    cone.visible_shadow = False
    return cone


def add_box(name, loc, scale, mat, rot=(0.0, 0.0, 0.0), bevel: float = 0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    if bevel > 0.0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    return obj


def add_cyl(name, loc, radius, depth, mat, rot=(0.0, 0.0, 0.0), verts=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def add_sprite(name, img_name: str, loc, height: float = 1.72, rot_z: float = 0.0):
    path = ASSETS / img_name
    img = bpy.data.images.load(str(path))
    aspect = img.size[0] / max(img.size[1], 1)
    width = height * aspect
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(loc[0], loc[1], loc[2] + height * 0.5), rotation=(math.pi * 0.5, 0.0, rot_z))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (width, height, 1.0)
    mat = bpy.data.materials.new(f"Mat_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    set_input(bsdf, ("Roughness",), 0.78)
    set_input(bsdf, ("Specular IOR Level", "Specular"), 0.08)
    # Soft self-illumination so characters stay vivid under night mood lighting
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    set_input(bsdf, ("Emission Strength",), 0.22)
    obj.data.materials.append(mat)
    return obj


def add_sign_plane(name, img_name: str, loc, width: float = 1.75, rot=(math.pi * 0.5, 0.0, 0.0)):
    path = ASSETS / img_name
    img = bpy.data.images.load(str(path))
    aspect = img.size[1] / max(img.size[0], 1)
    height = width * aspect
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (width, height, 1.0)
    mat = bpy.data.materials.new(f"Mat_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    set_input(bsdf, ("Roughness",), 0.86)
    set_input(bsdf, ("Specular IOR Level", "Specular"), 0.05)
    set_input(bsdf, ("Emission Strength",), 0.32)
    obj.data.materials.append(mat)
    return obj


def add_camera(loc, target, lens: float = 34.0, fstop: float = 4.0):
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
    return cam


def add_point_light(loc, energy=120.0, color=(1.0, 0.86, 0.62), radius=0.18):
    bpy.ops.object.light_add(type="POINT", location=loc)
    l = bpy.context.active_object
    l.data.energy = energy
    l.data.color = color
    l.data.shadow_soft_size = radius
    return l


def add_sun_moon(energy=1.0, color=(0.45, 0.62, 1.0), rot=(0.65, 0.25, -0.55)):
    bpy.ops.object.light_add(type="SUN", location=(4, -4, 8), rotation=rot)
    l = bpy.context.active_object
    l.data.energy = energy
    l.data.color = color
    return l


def add_tropical_tree(loc, scale=1.0, mat_trunk=None, mat_leaf=None):
    x, y, z = loc
    add_cyl("TreeTrunk", (x, y, z + 1.45 * scale), 0.13 * scale, 2.9 * scale, mat_trunk)
    for i in range(6):
        ang = i * (math.pi * 2.0 / 6.0)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.72 * scale, location=(x + math.cos(ang) * 0.55 * scale, y + math.sin(ang) * 0.45 * scale, z + 2.95 * scale))
        f = bpy.context.active_object
        f.scale = (1.25, 0.9, 0.52)
        f.data.materials.append(mat_leaf)


def add_village_house(loc, width=3.4, depth=2.8, height=2.4, wall_mat=None, roof_mat=None, win_mat=None, rot_z=0.0):
    x, y, z = loc
    add_box("HouseWall", (x, y, z + height * 0.5), (width, depth, height), wall_mat, rot=(0, 0, rot_z))
    add_box("HouseRoofL", (x - 0.85, y, z + height + 0.45), (width * 0.64, depth * 1.12, 0.16), roof_mat, rot=(0, -0.45, rot_z))
    add_box("HouseRoofR", (x + 0.85, y, z + height + 0.45), (width * 0.64, depth * 1.12, 0.16), roof_mat, rot=(0, 0.45, rot_z))
    add_box("HouseWin1", (x - 0.72, y - depth * 0.5 - 0.03, z + 1.3), (0.62, 0.06, 0.68), win_mat, rot=(0, 0, rot_z))
    add_box("HouseWin2", (x + 0.72, y - depth * 0.5 - 0.03, z + 1.3), (0.62, 0.06, 0.68), win_mat, rot=(0, 0, rot_z))


def render_to(filename: str) -> None:
    bpy.context.scene.render.filepath = str(OUT / filename)
    bpy.ops.render.render(write_still=True)
    print(f"Rendered {OUT / filename}")


def build_s01_pos_ronda() -> None:
    reset_scene()
    setup_render(samples=28)
    setup_world()

    mat_asphalt = make_pbr_mat("Asphalt", (0.09, 0.10, 0.12, 1.0), roughness=0.84, bump_scale=22.0, bump_strength=0.18, noise_mix=0.25)
    mat_wood = make_pbr_mat("Wood", (0.34, 0.21, 0.11, 1.0), roughness=0.72, bump_scale=12.0, bump_strength=0.22, noise_mix=0.2)
    mat_red = make_pbr_mat("PostRed", (0.68, 0.12, 0.11, 1.0), roughness=0.58, bump_scale=8.0, bump_strength=0.08)
    mat_white = make_pbr_mat("PostWhite", (0.90, 0.88, 0.82, 1.0), roughness=0.62, bump_scale=8.0, bump_strength=0.08)
    mat_zinc = make_pbr_mat("CorrugatedRoof", (0.28, 0.32, 0.36, 1.0), roughness=0.44, metallic=0.65, bump_scale=26.0, bump_strength=0.2)
    mat_plaster = make_pbr_mat("Plaster", (0.72, 0.66, 0.56, 1.0), roughness=0.85, bump_scale=16.0, bump_strength=0.18)
    mat_bamboo = make_pbr_mat("Bamboo", (0.58, 0.46, 0.22, 1.0), roughness=0.55)
    mat_leaf = make_pbr_mat("Leaf", (0.08, 0.24, 0.10, 1.0), roughness=0.68)
    mat_bulb = make_pbr_mat("Bulb", (1.0, 0.90, 0.62, 1.0), roughness=0.15, ior=1.5, emission=(1.0, 0.86, 0.52, 1.0), emission_strength=9.0)
    mat_mug = make_pbr_mat("Mug", (0.90, 0.86, 0.78, 1.0), roughness=0.22)
    mat_thermos = make_pbr_mat("Thermos", (0.14, 0.42, 0.58, 1.0), roughness=0.26, metallic=0.35, coat=0.7)
    mat_sandal = make_pbr_mat("Sandal", (0.16, 0.42, 0.78, 1.0), roughness=0.75)
    mat_jar = make_pbr_mat("Jar", (0.76, 0.88, 0.94, 1.0), roughness=0.12, ior=1.5, transmission=0.65)
    mat_kerupuk = make_pbr_mat("Kerupuk", (0.90, 0.78, 0.52, 1.0), roughness=0.82)

    # Ground road + raised wooden deck
    add_box("Ground", (0, 0, -0.05), (18, 18, 0.1), mat_asphalt)
    for i in range(7):
        add_box(f"DeckPlank_{i}", (0, -0.9 + i * 0.34, 0.24), (3.4, 0.30, 0.08), mat_wood, bevel=0.01)
    add_box("DeckStep", (0, -1.26, 0.11), (1.4, 0.34, 0.12), mat_wood, bevel=0.01)

    # Red-white striped posts
    for px in (-1.48, 1.48):
        for py in (-0.98, 1.08):
            for s in range(6):
                m = mat_red if s % 2 == 0 else mat_white
                add_box(f"Post_{px}_{py}_{s}", (px, py, 0.42 + s * 0.44), (0.14, 0.14, 0.44), m, bevel=0.01)

    # Beveled red-white cross railings on left & right sides
    for px in (-1.48, 1.48):
        add_box("RailTop", (px, 0.05, 1.06), (0.09, 2.0, 0.08), mat_white, bevel=0.012)
        add_box("RailX1", (px, 0.05, 0.68), (0.08, 1.9, 0.07), mat_red, rot=(0.38, 0, 0), bevel=0.01)
        add_box("RailX2", (px, 0.05, 0.68), (0.08, 1.9, 0.07), mat_white, rot=(-0.38, 0, 0), bevel=0.01)

    # Back wall + calendar/clock/mini banner
    add_box("BackWall", (0, 1.15, 1.35), (3.1, 0.14, 2.3), mat_plaster)
    add_box("Calendar", (-0.95, 1.06, 1.62), (0.34, 0.02, 0.46), mat_white)
    add_box("CalendarTop", (-0.95, 1.05, 1.78), (0.34, 0.02, 0.12), mat_red)
    add_cyl("Clock", (0.95, 1.06, 1.78), 0.16, 0.04, mat_white, rot=(math.pi * 0.5, 0, 0))
    add_box("MiniBanner", (0.0, 1.06, 1.12), (0.92, 0.02, 0.24), mat_red)

    # Roof rafters + corrugated roof
    for rx in (-1.35, -0.45, 0.45, 1.35):
        add_box("Rafter", (rx, 0.05, 2.86), (0.09, 2.85, 0.09), mat_wood)
    for i in range(11):
        add_box(f"RoofRidge_{i}", (-1.6 + i * 0.32, 0.08, 2.98), (0.34, 3.0, 0.07), mat_zinc, rot=(0.12, 0, 0))

    # Sign positioned cleanly high & forward (clear of bulb!)
    add_sign_plane("SignPosRonda", "sign_pos_ronda.png", (0.0, -1.07, 2.52), width=1.95)

    # Hanging bamboo kentongan with rope
    add_cyl("KentonganRope", (-1.18, -0.78, 2.48), 0.012, 0.58, mat_bamboo)
    add_cyl("KentonganBody", (-1.18, -0.78, 1.98), 0.095, 0.62, mat_bamboo)
    add_box("KentonganSlit", (-1.18, -0.87, 1.98), (0.032, 0.04, 0.36), mat_asphalt)

    # Hanging bulb lowered & offset BELOW sign so letters stay crisp without glare
    add_cyl("BulbCord", (0.42, -0.18, 2.42), 0.01, 0.68, mat_asphalt)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.075, location=(0.42, -0.18, 2.05))
    bpy.context.active_object.data.materials.append(mat_bulb)
    add_point_light((0.42, -0.18, 1.98), energy=145.0, color=(1.0, 0.85, 0.55), radius=0.14)
    add_light_cone((0.42, -0.18, 1.02), r1=0.07, r2=1.18, depth=2.0, opacity=0.07)

    # Coffee table + 2 mugs + thermos + cigarette pack + ashtray + kerupuk jar + flashlight
    add_box("TableTop", (0.0, -0.15, 0.72), (1.06, 0.62, 0.055), mat_wood, bevel=0.01)
    for lx in (-0.45, 0.45):
        for ly in (-0.40, 0.10):
            add_box("TableLeg", (lx, ly, 0.49), (0.06, 0.06, 0.44), mat_wood)
    add_cyl("Mug1", (-0.28, -0.22, 0.81), 0.05, 0.11, mat_mug)
    add_cyl("Mug2", (0.14, -0.08, 0.81), 0.05, 0.11, mat_mug)
    add_cyl("Thermos", (-0.08, 0.02, 0.89), 0.075, 0.28, mat_thermos)
    add_box("CigPack", (0.30, -0.24, 0.77), (0.09, 0.06, 0.03), mat_red)
    add_cyl("Ashtray", (0.34, -0.06, 0.765), 0.065, 0.03, mat_zinc)
    add_cyl("KerupukJar", (0.02, -0.22, 0.87), 0.095, 0.22, mat_jar)
    add_cyl("KerupukFill", (0.02, -0.22, 0.84), 0.075, 0.15, mat_kerupuk)
    add_cyl("Flashlight", (-0.36, 0.02, 0.77), 0.028, 0.19, mat_asphalt, rot=(0, math.pi * 0.5, 0.4))

    # Scattered flip-flops by the steps
    add_box("Sandal1", (-0.35, -1.24, 0.185), (0.12, 0.26, 0.025), mat_sandal, rot=(0, 0, 0.35))
    add_box("Sandal2", (-0.18, -1.28, 0.185), (0.12, 0.26, 0.025), mat_sandal, rot=(0, 0, -0.22))
    add_box("Sandal3", (0.32, -1.26, 0.185), (0.12, 0.26, 0.025), mat_red, rot=(0, 0, 0.18))

    # Tropical trees behind
    add_tropical_tree((-2.8, 3.0, 0.0), scale=1.25, mat_trunk=mat_wood, mat_leaf=mat_leaf)
    add_tropical_tree((2.7, 3.2, 0.0), scale=1.18, mat_trunk=mat_wood, mat_leaf=mat_leaf)
    add_tropical_tree((0.2, 4.4, 0.0), scale=1.4, mat_trunk=mat_wood, mat_leaf=mat_leaf)

    # Characters
    add_sprite("BangJago", "bang_jago_pose.png", (-0.68, 0.15, 0.28), height=1.68)
    add_sprite("Doel", "doel_coffee.png", (0.68, 0.22, 0.28), height=1.64)

    add_sun_moon(energy=0.85)
    add_point_light((-0.2, -3.0, 2.1), energy=55.0, color=(0.82, 0.88, 1.0), radius=0.9)
    add_camera((0.0, -5.25, 1.72), (0.0, 0.1, 1.38), lens=32.0, fstop=4.5)
    render_to("s01_pos_ronda.png")


def build_s02_jalan_desa_ratna() -> None:
    reset_scene()
    setup_render(samples=28)
    setup_world()

    mat_asphalt = make_pbr_mat("AsphaltDry", (0.09, 0.10, 0.12, 1.0), roughness=0.84, bump_scale=22.0, bump_strength=0.18, noise_mix=0.28)
    mat_puddle = make_pbr_mat("PuddleWet", (0.04, 0.05, 0.07, 1.0), roughness=0.05, coat=1.0, ior=1.33)
    mat_wall = make_pbr_mat("Wall", (0.68, 0.62, 0.54, 1.0), roughness=0.85, bump_scale=14.0, bump_strength=0.16)
    mat_roof = make_pbr_mat("TileRoof", (0.48, 0.18, 0.12, 1.0), roughness=0.68, bump_scale=18.0, bump_strength=0.2)
    mat_win = make_pbr_mat("WarmWin", (1.0, 0.82, 0.45, 1.0), roughness=0.3, emission=(1.0, 0.78, 0.42, 1.0), emission_strength=3.2)
    mat_wood = make_pbr_mat("Wood", (0.34, 0.22, 0.12, 1.0), roughness=0.72, bump_scale=12.0, bump_strength=0.2)
    mat_bamboo = make_pbr_mat("Bamboo", (0.58, 0.48, 0.24, 1.0), roughness=0.58)
    mat_leaf = make_pbr_mat("Leaf", (0.08, 0.26, 0.11, 1.0), roughness=0.66)
    mat_motor = make_pbr_mat("MotorBody", (0.66, 0.12, 0.14, 1.0), roughness=0.24, metallic=0.55, coat=1.0)
    mat_chrome = make_pbr_mat("Chrome", (0.82, 0.84, 0.86, 1.0), roughness=0.14, metallic=0.92)
    mat_tire = make_pbr_mat("Tire", (0.06, 0.06, 0.07, 1.0), roughness=0.82)
    mat_glass = make_pbr_mat("LampGlass", (1.0, 0.94, 0.78, 1.0), roughness=0.08, ior=1.5, emission=(1.0, 0.92, 0.68, 1.0), emission_strength=7.5)

    # Village road + reflective wet puddle
    add_box("Road", (0, 0, -0.05), (14, 24, 0.1), mat_asphalt)
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=1.25, depth=0.008, location=(0.45, -1.65, 0.005))
    pud = bpy.context.active_object
    pud.scale = (1.35, 0.85, 1.0)
    pud.data.materials.append(mat_puddle)

    # Upgraded old motor bebek Mbak Ratna
    mx, my = -0.32, -0.35
    add_box("MotorFrame", (mx, my, 0.56), (1.28, 0.36, 0.34), mat_motor, bevel=0.04)
    add_box("MotorFront", (mx - 0.50, my, 0.88), (0.28, 0.34, 0.64), mat_motor, rot=(0, 0.18, 0), bevel=0.03)
    add_box("MotorSeat", (mx + 0.12, my, 0.76), (0.64, 0.32, 0.12), mat_tire, bevel=0.03)
    for wx in (mx - 0.56, mx + 0.56):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.26, minor_radius=0.065, location=(wx, my, 0.32), rotation=(math.pi * 0.5, 0, 0))
        bpy.context.active_object.data.materials.append(mat_tire)
        add_cyl("Rim", (wx, my, 0.32), 0.19, 0.06, mat_chrome, rot=(math.pi * 0.5, 0, 0))
    # Handlebar + mirrors + exhaust + glass headlight + soft beam
    add_cyl("Handlebar", (mx - 0.44, my, 1.18), 0.025, 0.66, mat_chrome, rot=(math.pi * 0.5, 0, 0))
    for sy in (-0.30, 0.30):
        add_cyl("MirrorStem", (mx - 0.44, my + sy, 1.29), 0.012, 0.22, mat_chrome)
        add_box("MirrorHead", (mx - 0.44, my + sy, 1.40), (0.04, 0.13, 0.09), mat_chrome)
    add_cyl("Exhaust", (mx + 0.35, my - 0.22, 0.34), 0.048, 0.92, mat_chrome, rot=(0, math.pi * 0.5 - 0.08, 0))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.095, location=(mx - 0.62, my, 0.96))
    bpy.context.active_object.data.materials.append(mat_glass)
    add_point_light((mx - 0.92, my - 0.15, 0.94), energy=95.0, color=(1.0, 0.90, 0.66), radius=0.16)
    add_light_cone((mx - 1.85, my, 0.72), rot=(0, 1.38, 0), r1=0.08, r2=0.95, depth=2.3, opacity=0.065)

    # Multi-tier slatted wooden veggie rack behind seat
    rx, ry = mx + 0.58, my
    for z_tier in (0.78, 1.08):
        add_box("RackFloor", (rx, ry, z_tier), (0.62, 0.62, 0.04), mat_wood)
        for sx in (-0.28, 0.28):
            add_box("RackSlat", (rx + sx, ry, z_tier + 0.10), (0.04, 0.62, 0.14), mat_wood)
    veg_mats = [
        make_pbr_mat("Spinach", (0.14, 0.56, 0.18, 1.0), roughness=0.72),
        make_pbr_mat("Carrot", (0.94, 0.38, 0.08, 1.0), roughness=0.66),
        make_pbr_mat("Cabbage", (0.78, 0.88, 0.64, 1.0), roughness=0.68),
        make_pbr_mat("Tomato", (0.86, 0.12, 0.10, 1.0), roughness=0.35),
        make_pbr_mat("Bag", (0.92, 0.88, 0.24, 1.0), roughness=0.45),
    ]
    for i, vm in enumerate(veg_mats):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.12, location=(rx - 0.18 + (i % 3) * 0.18, ry - 0.14 + (i // 3) * 0.24, 0.90 if i < 3 else 1.20))
        bpy.context.active_object.data.materials.append(vm)

    # Houses, bamboo fence, power pole + cables, layered trees, potted plants
    add_village_house((-3.2, 4.6, 0.0), wall_mat=mat_wall, roof_mat=mat_roof, win_mat=mat_win)
    add_village_house((3.2, 5.2, 0.0), wall_mat=mat_wall, roof_mat=mat_roof, win_mat=mat_win)
    for fx in range(-4, 5):
        add_cyl("FencePost", (fx * 0.9, 2.5, 0.55), 0.045, 1.1, mat_bamboo)
    add_box("FenceRail1", (0, 2.5, 0.85), (8.2, 0.05, 0.06), mat_bamboo)
    add_box("FenceRail2", (0, 2.5, 0.42), (8.2, 0.05, 0.06), mat_bamboo)
    add_cyl("PowerPole", (-2.2, 2.8, 2.7), 0.09, 5.4, mat_chrome)
    add_cyl("Cable", (0.2, 2.8, 4.7), 0.015, 7.0, mat_tire, rot=(0, math.pi * 0.5, 0))
    add_point_light((-2.1, 2.2, 4.4), energy=150.0, color=(1.0, 0.86, 0.56), radius=0.22)
    add_light_cone((-2.1, 2.2, 2.2), r1=0.10, r2=1.8, depth=4.4, opacity=0.06)

    add_tropical_tree((-3.8, 2.6, 0.0), scale=1.15, mat_trunk=mat_wood, mat_leaf=mat_leaf)
    add_tropical_tree((3.5, 2.8, 0.0), scale=1.22, mat_trunk=mat_wood, mat_leaf=mat_leaf)
    add_cyl("Pot1", (1.9, 1.8, 0.22), 0.22, 0.44, mat_roof)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.34, location=(1.9, 1.8, 0.62))
    bpy.context.active_object.data.materials.append(mat_leaf)

    # Characters
    add_sprite("MbakRatna", "mbak_ratna.png", (0.35, -0.05, 0.0), height=1.64)
    add_sprite("Doel", "doel_coffee.png", (1.35, 0.55, 0.0), height=1.62)
    add_sprite("BangJagoPanik", "bang_jago_panik.png", (-1.52, 0.85, 0.0), height=1.64)

    add_sun_moon(energy=0.8)
    add_camera((0.0, -5.8, 1.68), (0.0, 0.2, 1.15), lens=32.0, fstop=4.5)
    render_to("s02_jalan_desa_ratna.png")


def build_s03_rumah_pak_rt() -> None:
    reset_scene()
    setup_render(samples=32)
    setup_world(horizon=(0.03, 0.05, 0.11, 1.0), zenith=(0.01, 0.015, 0.05, 1.0), strength=0.35)

    mat_terracotta = make_pbr_mat("TerracottaGloss", (0.58, 0.19, 0.12, 1.0), roughness=0.18, coat=0.5, bump_scale=28.0, bump_strength=0.05)
    mat_plaster = make_pbr_mat("CreamPlaster", (0.82, 0.75, 0.62, 1.0), roughness=0.85, bump_scale=16.0, bump_strength=0.16)
    mat_brick = make_pbr_mat("ExposedBrick", (0.48, 0.20, 0.14, 1.0), roughness=0.88, bump_scale=24.0, bump_strength=0.28)
    mat_wood = make_pbr_mat("WoodDark", (0.30, 0.18, 0.09, 1.0), roughness=0.72, bump_scale=12.0, bump_strength=0.2)
    mat_white = make_pbr_mat("WhiteCard", (0.94, 0.92, 0.86, 1.0), roughness=0.75)
    mat_leaf = make_pbr_mat("Fern", (0.10, 0.34, 0.14, 1.0), roughness=0.62)
    mat_mug = make_pbr_mat("Mug", (0.92, 0.88, 0.80, 1.0), roughness=0.22)
    mat_jar = make_pbr_mat("CookieJar", (0.82, 0.90, 0.95, 1.0), roughness=0.12, ior=1.5, transmission=0.6)
    mat_mat = make_pbr_mat("Doormat", (0.42, 0.28, 0.16, 1.0), roughness=0.92)
    mat_iron = make_pbr_mat("Iron", (0.14, 0.15, 0.17, 1.0), roughness=0.42, metallic=0.8)

    # Glossy red terracotta floor (z = 0.0)
    add_box("TerracottaFloor", (0, 0, -0.05), (9.0, 7.0, 0.1), mat_terracotta)
    # Cream plaster back wall + lower exposed brick wainscot
    add_box("BackWall", (0, 2.2, 1.8), (9.0, 0.2, 3.6), mat_plaster)
    add_box("BrickLower", (0, 2.08, 0.42), (9.0, 0.06, 0.84), mat_brick)
    add_box("LeftWall", (-3.8, 0.0, 1.8), (0.2, 7.0, 3.6), mat_plaster)
    add_box("RightWall", (3.8, 0.0, 1.8), (0.2, 7.0, 3.6), mat_plaster)

    # Paneled wooden door + barred window + framed photo/calendar + "KETUA RT 03" plaque
    add_box("Door", (0.0, 2.08, 1.15), (1.1, 0.08, 2.3), mat_wood, bevel=0.015)
    add_box("Doormat", (0.0, 1.55, 0.015), (0.95, 0.55, 0.03), mat_mat)
    add_box("WinFrame", (-1.85, 2.08, 1.65), (1.1, 0.08, 1.1), mat_wood)
    for bx in (-2.15, -1.85, -1.55):
        add_cyl("Bar", (bx, 2.03, 1.65), 0.016, 1.05, mat_iron)
    add_box("PlaqueRT", (0.0, 2.02, 2.52), (1.18, 0.04, 0.34), mat_wood, bevel=0.01)
    add_box("PlaqueInner", (0.0, 2.00, 2.52), (1.06, 0.02, 0.24), mat_white)
    add_box("PhotoFrame", (1.65, 2.06, 1.72), (0.58, 0.04, 0.72), mat_wood)
    add_box("PhotoInner", (1.65, 2.04, 1.72), (0.46, 0.02, 0.60), mat_white)

    # 4-legged wooden table FIRMLY planted on z = 0.0 (NO floating!)
    add_box("TableTop", (0.0, -0.25, 0.72), (1.36, 0.78, 0.06), mat_wood, bevel=0.015)
    for lx in (-0.60, 0.60):
        for ly in (-0.56, 0.06):
            add_box("TableLeg", (lx, ly, 0.345), (0.075, 0.075, 0.69), mat_wood)
    # 2 wooden chairs grounded on z = 0.0
    for cx in (-1.02, 1.02):
        add_box("ChairSeat", (cx, -0.25, 0.44), (0.48, 0.46, 0.05), mat_wood)
        for dx in (-0.20, 0.20):
            for dy in (-0.19, 0.19):
                add_box("ChairLeg", (cx + dx, -0.25 + dy, 0.21), (0.05, 0.05, 0.42), mat_wood)
        add_box("ChairBack", (cx + (-0.22 if cx < 0 else 0.22), -0.25, 0.76), (0.05, 0.46, 0.62), mat_wood)

    # Props on table + veggie basket beside table + fern pot
    add_cyl("CookieJar", (-0.28, -0.22, 0.86), 0.10, 0.22, mat_jar)
    add_cyl("Ashtray", (0.05, -0.35, 0.77), 0.07, 0.035, mat_iron)
    add_cyl("Mug1", (0.28, -0.18, 0.805), 0.05, 0.11, mat_mug)
    add_cyl("Mug2", (-0.08, -0.12, 0.805), 0.05, 0.11, mat_mug)
    add_box("VeggieBasket", (0.98, 0.55, 0.22), (0.48, 0.38, 0.44), mat_mat, bevel=0.02)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.18, location=(0.98, 0.55, 0.48))
    bpy.context.active_object.data.materials.append(mat_leaf)
    add_cyl("FernPot", (-2.15, 1.35, 0.24), 0.24, 0.48, mat_brick)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.42, location=(-2.15, 1.35, 0.68))
    bpy.context.active_object.data.materials.append(mat_leaf)

    # Characters ALL clearly inside frame (camera pulled back!)
    add_sprite("BangJago", "bang_jago_panik.png", (-1.52, 0.85, 0.0), height=1.64)
    add_sprite("PakRT", "pak_rt.png", (0.0, 1.05, 0.0), height=1.68)
    add_sprite("Doel", "doel_coffee.png", (1.52, 0.85, 0.0), height=1.62)

    add_point_light((0.0, -0.2, 2.75), energy=190.0, color=(1.0, 0.88, 0.68), radius=0.35)
    add_point_light((-1.8, -1.8, 2.1), energy=85.0, color=(0.90, 0.94, 1.0), radius=0.5)
    add_camera((0.0, -6.25, 1.72), (0.0, 0.45, 1.18), lens=30.0, fstop=5.0)
    render_to("s03_rumah_pak_rt.png")


def build_s04_jalan_desa_pulang() -> None:
    reset_scene()
    setup_render(samples=28)
    setup_world(horizon=(0.06, 0.09, 0.22, 1.0), zenith=(0.015, 0.025, 0.09, 1.0), strength=0.65)

    mat_asphalt = make_pbr_mat("AsphaltDry", (0.09, 0.10, 0.13, 1.0), roughness=0.84, bump_scale=22.0, bump_strength=0.18, noise_mix=0.26)
    mat_puddle = make_pbr_mat("PuddleWet", (0.04, 0.05, 0.08, 1.0), roughness=0.05, coat=1.0, ior=1.33)
    mat_wall = make_pbr_mat("Wall", (0.64, 0.60, 0.54, 1.0), roughness=0.85)
    mat_roof = make_pbr_mat("Roof", (0.44, 0.18, 0.13, 1.0), roughness=0.68)
    mat_win = make_pbr_mat("Win", (1.0, 0.84, 0.48, 1.0), roughness=0.3, emission=(1.0, 0.80, 0.44, 1.0), emission_strength=3.4)
    mat_pole = make_pbr_mat("Pole", (0.32, 0.34, 0.38, 1.0), roughness=0.45, metallic=0.75)
    mat_wood = make_pbr_mat("Wood", (0.32, 0.20, 0.11, 1.0), roughness=0.72)
    mat_leaf = make_pbr_mat("Leaf", (0.08, 0.24, 0.11, 1.0), roughness=0.68)
    mat_moon = make_pbr_mat("Moon", (0.98, 0.96, 0.88, 1.0), roughness=0.4, emission=(0.96, 0.94, 0.84, 1.0), emission_strength=5.5)

    # Wide night village road + wet puddle patches
    add_box("Road", (0, 2, -0.05), (14, 28, 0.1), mat_asphalt)
    for px, py in ((-0.8, -1.2), (0.9, 2.2)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=1.05, depth=0.008, location=(px, py, 0.005))
        p = bpy.context.active_object
        p.scale = (1.3, 0.8, 1.0)
        p.data.materials.append(mat_puddle)

    # Crescent moon in indigo sky
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.72, location=(2.2, 16.0, 6.2))
    bpy.context.active_object.data.materials.append(mat_moon)

    # Streetlights with soft volumetric cones + overhead cable
    for sx, sy in ((-2.4, 1.2), (2.4, 5.2)):
        add_cyl("StreetPole", (sx, sy, 2.4), 0.08, 4.8, mat_pole)
        add_box("StreetArm", (sx + (-0.5 if sx > 0 else 0.5), sy, 4.65), (1.0, 0.08, 0.08), mat_pole)
        lx = sx + (-0.85 if sx > 0 else 0.85)
        add_point_light((lx, sy, 4.45), energy=155.0, color=(1.0, 0.86, 0.56), radius=0.22)
        add_light_cone((lx, sy, 2.22), r1=0.10, r2=1.9, depth=4.4, opacity=0.065)
    add_cyl("Cable", (0.0, 3.2, 4.6), 0.015, 7.6, mat_pole, rot=(0, math.pi * 0.5, 0.45))

    # Village houses left & right + trees + fence + trash bin
    add_village_house((-4.4, 4.5, 0.0), wall_mat=mat_wall, roof_mat=mat_roof, win_mat=mat_win, rot_z=0.18)
    add_village_house((4.4, 4.2, 0.0), wall_mat=mat_wall, roof_mat=mat_roof, win_mat=mat_win, rot_z=-0.18)
    add_tropical_tree((-3.8, 1.2, 0.0), scale=1.2, mat_trunk=mat_wood, mat_leaf=mat_leaf)
    add_tropical_tree((3.8, 1.8, 0.0), scale=1.18, mat_trunk=mat_wood, mat_leaf=mat_leaf)
    add_cyl("TrashBin", (-2.2, -0.4, 0.36), 0.24, 0.72, mat_pole)

    # Characters walking home relaxed
    add_sprite("BangJago", "bang_jago_pose.png", (-0.68, 0.45, 0.0), height=1.66)
    add_sprite("Doel", "doel_coffee.png", (0.68, 0.72, 0.0), height=1.62)

    add_sun_moon(energy=0.9)
    add_camera((0.0, -5.85, 1.65), (0.0, 1.8, 1.38), lens=30.0, fstop=4.5)
    render_to("s04_jalan_desa_pulang.png")


def main() -> None:
    build_s01_pos_ronda()
    build_s02_jalan_desa_ratna()
    build_s03_rumah_pak_rt()
    build_s04_jalan_desa_pulang()


if __name__ == "__main__":
    main()
