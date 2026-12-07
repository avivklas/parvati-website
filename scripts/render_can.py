import bpy
import bmesh
import math
import os
import sys
import json
from mathutils import Vector

# =============================================================================
# Parvati Brewing Co. — Exact 330ml Standard Beverage Can Studio Renderer (v2)
# Physical spec (EU/Israel standard 211/202 330ml can):
#   Outer body diameter : 66.0 mm  (radius = 33.0 mm)
#   Total can height    : 115.2 mm (exact H/D = 1.7455)
#   Label physical size : 205.0 mm x 85.0 mm (ratio = 2.4118, matches 2422x1004)
# Units in Blender: 1 Blender unit = 10 mm (1 cm), so R = 3.30, H = 11.52
# =============================================================================

SCALE = 0.1  # mm -> Blender cm units

R_BODY = 33.0 * SCALE          # 3.30
H_TOTAL = 115.2 * SCALE        # 11.52
LABEL_W = 205.0 * SCALE        # 20.50
LABEL_H = 85.0 * SCALE         # 8.50
Z_LABEL_BOT = 11.2 * SCALE     # 1.12 (authentic 330ml chime-to-label gap)
Z_LABEL_TOP = Z_LABEL_BOT + LABEL_H  # 9.62
R_LABEL = R_BODY + 0.04 * SCALE      # 3.304 (0.04mm thin vinyl wrap)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def create_can_profile_mm():
    """
    Exact millimeter-accurate 2D revolve profile (radius_mm, z_mm)
    for a standard 330ml 211/202 aluminum beverage can.
    """
    pts = [
        # Bottom concave dome (inside base)
        (0.0,   7.0),
        (8.0,   6.7),
        (15.5,  5.5),
        (20.5,  3.5),
        (23.3,  1.0),
        # Standing chime ring (touches z = 0)
        (24.5,  0.15),
        (25.2,  0.0),
        (25.9,  0.15),
        # Authentic compact lower tapered base chime (0 -> 9.8 mm)
        (26.9,  0.8),
        (28.5,  2.2),
        (30.3,  4.2),
        (31.8,  6.4),
        (32.65, 8.2),
        (32.95, 9.4),
        (33.0,  10.2),
        # Straight cylindrical wall (10.2 mm -> 99.2 mm = 89.0 mm straight wall)
        (33.0,  11.2),
        (33.0,  54.0),
        (33.0,  96.2),
        (33.0,  99.2),
        # Smooth multi-stage die-necked shoulder taper (99.2 -> 112.2 mm)
        (32.92, 100.2),
        (32.60, 101.4),
        (31.95, 102.9),
        (30.95, 104.6),
        (29.70, 106.4),
        (28.45, 108.1),
        (27.40, 109.7),
        (26.70, 110.9),
        (26.32, 111.8),
        (26.24, 112.3),
        # Outer rolled double-seam rim (202 end: ~54.4 mm outer seam diameter)
        (26.85, 112.6),
        (27.24, 113.2),
        (27.32, 113.9),
        (27.22, 114.6),
        (26.90, 115.05),
        (26.45, 115.2),   # Exact top of can = 115.2 mm
        (25.95, 115.05),
        (25.62, 114.6),
        # Countersunk chuck wall stepping down to lid deck
        (25.42, 113.5),
        (25.25, 112.3),
        (24.90, 111.9),
        (24.30, 111.85),
        # Subtle lid bead step & flat top panel
        (23.50, 112.15),
        (22.50, 112.2),
        (14.00, 112.2),
        (0.0,   112.2),
    ]
    return [(r * SCALE, z * SCALE) for r, z in pts]


def build_aluminum_can(mat_metal, mat_lid_dark):
    profile = create_can_profile_mm()
    segs = 160

    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r <= 1e-6:
            v = bm.verts.new((0.0, 0.0, z))
            rings.append([v])
        else:
            ring = []
            for i in range(segs):
                ang = (2.0 * math.pi * i) / segs
                ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
            rings.append(ring)

    for j in range(len(rings) - 1):
        r0 = rings[j]
        r1 = rings[j + 1]
        if len(r0) == 1 and len(r1) > 1:
            c = r0[0]
            for i in range(segs):
                bm.faces.new((c, r1[(i + 1) % segs], r1[i]))
        elif len(r0) > 1 and len(r1) == 1:
            c = r1[0]
            for i in range(segs):
                bm.faces.new((r0[i], r0[(i + 1) % segs], c))
        elif len(r0) > 1 and len(r1) > 1:
            for i in range(segs):
                ni = (i + 1) % segs
                bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True

    mesh = bpy.data.meshes.new("CanBodyMesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("CanBody", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_metal)

    # Stay-on pull tab & center rivet on the recessed lid deck
    z_lid = 112.2 * SCALE
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=32, radius=1.8 * SCALE, depth=0.6 * SCALE,
        location=(0.0, 0.0, z_lid + 0.25 * SCALE)
    )
    rivet = bpy.context.active_object
    rivet.name = "CanRivet"
    bpy.ops.object.shade_smooth()
    rivet.data.materials.append(mat_metal)

    bpy.ops.mesh.primitive_cube_add(
        size=1.0,
        location=(0.0, 4.5 * SCALE, z_lid + 0.55 * SCALE)
    )
    tab = bpy.context.active_object
    tab.name = "CanTab"
    tab.scale = (11.5 * SCALE, 19.0 * SCALE, 0.55 * SCALE)
    bpy.ops.object.transform_apply(scale=True)
    bev = tab.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.25 * SCALE
    bev.segments = 3
    bev.affect = "EDGES"
    bpy.ops.object.shade_smooth()
    tab.data.materials.append(mat_lid_dark)

    return [obj, rivet, tab]


def build_label_sleeve(mat_label, center_u=0.5):
    """
    Exact cylindrical wrap sleeve matching the 205mm x 85mm printed label
    with 1:1 physical UV mapping (zero stretching, zero mirroring).
    """
    u_segs = 180
    v_segs = 20
    wrap_rad = LABEL_W / R_LABEL  # ~6.2046 rad (355.5 deg)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    grid = []
    for j in range(v_segs + 1):
        v = j / v_segs
        z = Z_LABEL_BOT + v * LABEL_H
        row = []
        for i in range(u_segs + 1):
            u = i / u_segs
            theta = (u - center_u) * wrap_rad
            x = R_LABEL * math.sin(theta)
            y = -R_LABEL * math.cos(theta)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)

    for j in range(v_segs):
        v0 = j / v_segs
        v1 = (j + 1) / v_segs
        for i in range(u_segs):
            u0 = i / u_segs
            u1 = (i + 1) / u_segs
            v_bl = grid[j][i]
            v_br = grid[j][i + 1]
            v_tr = grid[j + 1][i + 1]
            v_tl = grid[j + 1][i]
            face = bm.faces.new((v_bl, v_br, v_tr, v_tl))
            face.smooth = True
            uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            for loop, uv in zip(face.loops, uvs):
                loop[uv_layer].uv = uv

    mesh = bpy.data.meshes.new("LabelSleeveMesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("LabelSleeve", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_label)
    return obj


def make_materials(label_path, transparent_label=False):
    # 1. Brushed Aluminum Material
    mat_metal = bpy.data.materials.new("BrushedAluminum")
    mat_metal.use_nodes = True
    nt = mat_metal.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.87, 0.88, 0.895, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.98
    bsdf.inputs["Roughness"].default_value = 0.19
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.55
    if "Anisotropic Rotation" in bsdf.inputs:
        bsdf.inputs["Anisotropic Rotation"].default_value = 0.25

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0, 1.0, 120.0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 6.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.3
    ramp.color_ramp.elements[0].color = (0.14, 0.14, 0.14, 1.0)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (0.26, 0.26, 0.26, 1.0)

    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # 2. Tab aluminum
    mat_tab = mat_metal.copy()
    mat_tab.name = "TabAluminum"
    for n in mat_tab.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            n.inputs["Base Color"].default_value = (0.76, 0.77, 0.79, 1.0)

    # 3. Printed Craft Label Material (opaque white vinyl OR clear transparent film over aluminum)
    mat_label = bpy.data.materials.new("PrintedLabel")
    mat_label.use_nodes = True
    nt = mat_label.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(label_path)
    img.colorspace_settings.name = "sRGB"
    tex.image = img
    tex.extension = "EXTEND"
    tex.interpolation = "Cubic"

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.36 if transparent_label else 0.42
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.34
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.08 if transparent_label else 0.05
        bsdf.inputs["Coat Roughness"].default_value = 0.26

    if transparent_label:
        # Clear film BOPP sticker: transparent where alpha=0 so brushed aluminum gleams through!
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix_shader = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex.outputs["Alpha"], mix_shader.inputs["Fac"])
        nt.links.new(transp.outputs["BSDF"], mix_shader.inputs[1])
        nt.links.new(bsdf.outputs["BSDF"], mix_shader.inputs[2])
        nt.links.new(mix_shader.outputs["Shader"], out.inputs["Surface"])
    else:
        # Opaque white vinyl stock: composite any transparent areas over pure white
        mix_white = nt.nodes.new("ShaderNodeMix")
        mix_white.data_type = "RGBA"
        mix_white.inputs[6].default_value = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(tex.outputs["Alpha"], mix_white.inputs["Factor"])
        nt.links.new(tex.outputs["Color"], mix_white.inputs[7])
        nt.links.new(mix_white.outputs[2], bsdf.inputs["Base Color"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    return mat_metal, mat_tab, mat_label


def setup_studio_world():
    """
    Commercial product studio environment:
    Crisp softboxes + negative fill contrast strips for authentic brushed aluminum,
    balanced cleanly so Standard color management preserves 100% true label ink colors.
    """
    world = bpy.data.worlds.new("StudioWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.58

    tc = nt.nodes.new("ShaderNodeTexCoord")

    base_col = nt.nodes.new("ShaderNodeRGB")
    base_col.outputs["Color"].default_value = (0.42, 0.415, 0.405, 1.0)

    def add_softbox(prev_socket, direction, width_low, width_high, intensity, color=(1.0, 0.99, 0.97)):
        v = nt.nodes.new("ShaderNodeVectorMath")
        v.operation = "DOT_PRODUCT"
        vec = Vector(direction).normalized()
        v.inputs[1].default_value = (vec.x, vec.y, vec.z)
        nt.links.new(tc.outputs["Generated"], v.inputs[0])

        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.interpolation_type = "SMOOTHSTEP"
        mr.inputs["From Min"].default_value = width_low
        mr.inputs["From Max"].default_value = width_high
        mr.inputs["To Min"].default_value = 0.0
        mr.inputs["To Max"].default_value = intensity
        nt.links.new(v.outputs["Value"], mr.inputs["Value"])

        sc = nt.nodes.new("ShaderNodeVectorMath")
        sc.operation = "SCALE"
        sc.inputs[0].default_value = color
        nt.links.new(mr.outputs["Result"], sc.inputs["Scale"])

        add = nt.nodes.new("ShaderNodeVectorMath")
        add.operation = "ADD"
        nt.links.new(prev_socket, add.inputs[0])
        nt.links.new(sc.outputs["Vector"], add.inputs[1])
        return add.outputs["Vector"]

    def add_dark_flag(prev_socket, direction, width_low, width_high, darkness=0.78):
        v = nt.nodes.new("ShaderNodeVectorMath")
        v.operation = "DOT_PRODUCT"
        vec = Vector(direction).normalized()
        v.inputs[1].default_value = (vec.x, vec.y, vec.z)
        nt.links.new(tc.outputs["Generated"], v.inputs[0])

        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.interpolation_type = "SMOOTHSTEP"
        mr.inputs["From Min"].default_value = width_low
        mr.inputs["From Max"].default_value = width_high
        mr.inputs["To Min"].default_value = 1.0
        mr.inputs["To Max"].default_value = 1.0 - darkness
        nt.links.new(v.outputs["Value"], mr.inputs["Value"])

        sc = nt.nodes.new("ShaderNodeVectorMath")
        sc.operation = "SCALE"
        nt.links.new(prev_socket, sc.inputs[0])
        nt.links.new(mr.outputs["Result"], sc.inputs["Scale"])
        return sc.outputs["Vector"]

    acc = base_col.outputs["Color"]
    # Negative fill dark contrast bands -> crisp metallic depth on shoulder & rim
    acc = add_dark_flag(acc, (-0.18, -0.96, 0.14), 0.72, 0.94, darkness=0.76)
    acc = add_dark_flag(acc, (0.86, -0.35, 0.10), 0.65, 0.92, darkness=0.72)

    # Tall key softbox front-left
    acc = add_softbox(acc, (-0.76, -0.60, 0.24), 0.78, 0.95, 3.6, (1.0, 0.99, 0.96))
    # Soft fill strip front-right
    acc = add_softbox(acc, (0.68, -0.68, 0.20), 0.76, 0.94, 1.8, (0.96, 0.985, 1.0))
    # Overhead studio boom (illuminates rolled double-seam top lip)
    acc = add_softbox(acc, (-0.15, -0.35, 0.92), 0.74, 0.95, 2.4, (1.0, 0.995, 0.98))
    # Crisp rim lights on both back edges
    acc = add_softbox(acc, (0.88, 0.44, 0.22), 0.78, 0.95, 2.8, (1.0, 0.985, 0.95))
    acc = add_softbox(acc, (-0.90, 0.40, 0.20), 0.80, 0.96, 2.0, (0.96, 0.99, 1.0))

    nt.links.new(acc, bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def aim_at(obj, target):
    direction = target - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def setup_studio_lights():
    # Key softbox (front-left, tall vertical strip -> silky 3D cylindrical wrap, zero clipping)
    bpy.ops.object.light_add(type="AREA", location=(-10.8, -13.5, 9.2))
    key = bpy.context.active_object
    key.name = "KeySoftbox"
    key.data.shape = "RECTANGLE"
    key.data.size = 6.8
    key.data.size_y = 18.0
    key.data.energy = 660
    key.data.color = (1.0, 0.99, 0.97)
    key.data.spread = math.radians(84)
    aim_at(key, Vector((0, 0, H_TOTAL * 0.50)))

    # Soft fill (front-right, gentler so right edge wraps gracefully into subtle shadow)
    bpy.ops.object.light_add(type="AREA", location=(13.0, -12.0, 7.2))
    fill = bpy.context.active_object
    fill.name = "FillSoftbox"
    fill.data.shape = "RECTANGLE"
    fill.data.size = 9.0
    fill.data.size_y = 16.0
    fill.data.energy = 260
    fill.data.color = (0.96, 0.985, 1.0)
    aim_at(fill, Vector((0, 0, H_TOTAL * 0.50)))

    # Overhead rim softbox (gleam on rolled aluminum double-seam top)
    bpy.ops.object.light_add(type="AREA", location=(-2.0, -5.0, 21.0))
    top = bpy.context.active_object
    top.name = "TopSoftbox"
    top.data.shape = "RECTANGLE"
    top.data.size = 11.0
    top.data.size_y = 11.0
    top.data.energy = 320
    top.data.color = (1.0, 0.995, 0.98)
    aim_at(top, Vector((0, 0, H_TOTAL * 0.85)))

    # Gentle front bounce fill so label ink reads rich, true, and grounded
    bpy.ops.object.light_add(type="AREA", location=(-1.0, -18.5, 6.0))
    front = bpy.context.active_object
    front.name = "FrontBounce"
    front.data.shape = "RECTANGLE"
    front.data.size = 12.0
    front.data.size_y = 13.0
    front.data.energy = 175
    front.data.color = (1.0, 1.0, 1.0)
    aim_at(front, Vector((0, 0, H_TOTAL * 0.48)))

    # Subtle right-back rim light to crisply separate right edge
    bpy.ops.object.light_add(type="AREA", location=(12.5, 6.0, 7.5))
    rim = bpy.context.active_object
    rim.name = "RimKicker"
    rim.data.shape = "RECTANGLE"
    rim.data.size = 4.0
    rim.data.size_y = 15.0
    rim.data.energy = 340
    rim.data.color = (1.0, 0.99, 0.97)
    aim_at(rim, Vector((0, 0, H_TOTAL * 0.52)))


def setup_camera():
    bpy.ops.object.camera_add(location=(0.0, -44.0, 9.2))
    cam = bpy.context.active_object
    cam.name = "StudioCamera"
    cam.data.lens = 105.0          # Telephoto 105mm = zero perspective distortion!
    cam.data.sensor_width = 36.0
    cam.data.clip_start = 0.1
    cam.data.clip_end = 500.0
    aim_at(cam, Vector((0.0, 0.0, H_TOTAL * 0.495)))
    bpy.context.scene.camera = cam
    return cam


def configure_render(output_path, width=840, height=1160, samples=44):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 1
    scene.cycles.transparent_max_bounces = 2
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.render.filepath = output_path

    # Standard view transform preserves 100% true-to-original printed label RGB colors!
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.35


def render_single(label_path, output_path, center_u=0.5, width=840, height=1160, samples=44, transparent_label=False):
    clear_scene()
    mat_metal, mat_tab, mat_label = make_materials(label_path, transparent_label=transparent_label)
    build_aluminum_can(mat_metal, mat_tab)
    sleeve = build_label_sleeve(mat_label, center_u=center_u)
    if transparent_label:
        sleeve.visible_shadow = False
    setup_studio_world()
    setup_studio_lights()
    setup_camera()
    configure_render(output_path, width=width, height=height, samples=samples)
    bpy.context.scene.cycles.transparent_max_bounces = 4
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    argv = sys.argv
    if "--" in argv:
        args = argv[argv.index("--") + 1:]
    else:
        args = []
    cfg = json.loads(args[0])
    for job in cfg["jobs"]:
        render_single(
            label_path=job["label"],
            output_path=job["output"],
            center_u=job.get("center_u", 0.5),
            width=job.get("width", 840),
            height=job.get("height", 1160),
            samples=job.get("samples", 44),
            transparent_label=job.get("transparent_label", False),
        )
