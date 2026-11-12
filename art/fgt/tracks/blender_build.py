"""blender_build.py — SUPERFORGE GT tracks: build the scene in Blender and
render it top-down.

    blender -b --factory-startup -P blender_build.py -- scene.npz out.png [out.blend]

Reads the scene description written by scene_core.save_scene (a stack of
triangle-mesh layers, each with one flat or patterned material), builds one
mesh object per layer at its own height, gives every material an emission
shader, and renders 4096 x 4096 through an orthographic camera looking
straight down: 1 pixel = 1 texel, north up.

The render is deliberately UN-antialiased: one Cycles sample through a
0.01-px pixel filter, i.e. a point sample at (very nearly) the pixel centre.
A Mode 7 texel is a flat colour; an antialiased edge would mint thousands of
in-between colours and unique tiles that the 80-colour / 256-tile floor
cannot hold. The camera is offset a fraction of a texel so no 45-degree edge
passes exactly through a pixel centre (ties would resolve differently at
different places and break tile repetition).
"""
import json
import sys

import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
scene_path, out_png = argv[0], argv[1]
out_blend = argv[2] if len(argv) > 2 else None

data = np.load(scene_path)
meta = json.loads(bytes(data["meta"]).decode())
WORLD = meta["world"]          # tools/fgt/geometry.py WORLD_PX, via the scene file


def srgb_to_linear(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


# render colours: scene_core.render_colours, restated here because Blender's
# python does not import the project (kept in step by the driver's check that
# every rendered pixel snaps to a material within 1/255).
NUDGES = [(4, 4, 4), (1, 4, 4), (7, 4, 4), (4, 1, 4), (4, 7, 4), (4, 4, 1),
          (4, 4, 7), (1, 1, 4), (7, 7, 4)]
seen = {}
colours = []
for name, c, surf in meta["mats"]:
    c = tuple(c)
    k = seen.get(c, 0)
    seen[c] = k + 1
    colours.append(tuple((c[i] << 3) + NUDGES[k][i] for i in range(3)))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def flat_material(i):
    m = bpy.data.materials.new(f"flat_{meta['mats'][i][0]}")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*[srgb_to_linear(v) for v in colours[i]], 1.0)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def pattern_material(name):
    a = data["pat_" + name]
    h, w = a.shape
    img = bpy.data.images.new(f"pat_{name}", w, h, alpha=False, float_buffer=True)
    img.colorspace_settings.name = "Non-Color"
    lut = np.array([[srgb_to_linear(v) for v in col] + [1.0] for col in colours],
                   dtype=np.float32)
    # Blender image rows run bottom-up; world +y (south) is image-down
    img.pixels.foreach_set(lut[a[::-1]].reshape(-1))
    img.pack()
    m = bpy.data.materials.new(f"pat_{name}")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0 / w, 1.0 / h, 1.0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Closest"
    tex.extension = "REPEAT"
    em = nt.nodes.new("ShaderNodeEmission")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


mat_cache = {}


def material(key):
    if key not in mat_cache:
        mat_cache[key] = flat_material(key) if isinstance(key, int) else pattern_material(key)
    return mat_cache[key]


coll = bpy.data.collections.new("track")
scene.collection.children.link(coll)
n_tris = 0
for i, key in enumerate(meta["batches"]):
    v2 = data[f"v{i}"]
    t = data[f"t{i}"]
    n_tris += len(t)
    v3 = np.empty((len(v2), 3), dtype=np.float32)
    v3[:, 0] = v2[:, 0]
    v3[:, 1] = -v2[:, 1]                   # world +y is south; Blender +Y is north
    v3[:, 2] = i * 0.05                    # stack order
    me = bpy.data.meshes.new(f"layer{i:03d}")
    me.vertices.add(len(v3))
    me.vertices.foreach_set("co", v3.reshape(-1))
    me.loops.add(len(t) * 3)
    me.loops.foreach_set("vertex_index", t.reshape(-1))
    me.polygons.add(len(t))
    me.polygons.foreach_set("loop_start", np.arange(len(t), dtype=np.int32) * 3)
    me.polygons.foreach_set("loop_total", np.full(len(t), 3, dtype=np.int32))
    me.update()
    me.materials.append(material(key))
    ob = bpy.data.objects.new(me.name, me)
    coll.objects.link(ob)

cam_data = bpy.data.cameras.new("top")
cam_data.type = "ORTHO"
cam_data.ortho_scale = WORLD
cam_data.clip_start = 1.0
cam_data.clip_end = 2000.0
cam = bpy.data.objects.new("top", cam_data)
# +0.11 / +0.04 texel: breaks ties on 45-degree edges, see the module docstring
cam.location = (WORLD / 2 + 0.11, -WORLD / 2 - 0.04, 1000.0)
scene.collection.objects.link(cam)
scene.camera = cam

world = bpy.data.worlds.new("black")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0, 0, 0, 1)
scene.world = world

r = scene.render
r.engine = "CYCLES"
r.resolution_x = r.resolution_y = WORLD
r.resolution_percentage = 100
r.dither_intensity = 0.0
r.film_transparent = False
r.threads_mode = "FIXED"
r.threads = 6
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGB"
r.image_settings.color_depth = "8"
r.image_settings.compression = 15
r.filepath = out_png
c = scene.cycles
c.device = "CPU"
c.samples = 1
c.use_adaptive_sampling = False
c.use_denoising = False
c.pixel_filter_type = "BLACKMAN_HARRIS"
c.filter_width = 0.01
c.max_bounces = 0
c.seed = 0
c.use_auto_tile = True
c.tile_size = 1024
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.view_settings.exposure = 0.0
scene.view_settings.gamma = 1.0
scene.display_settings.display_device = "sRGB"

print(f"blender_build: {len(meta['batches'])} layers, {n_tris} triangles")
if out_blend:
    bpy.ops.wm.save_as_mainfile(filepath=out_blend, compress=True)
bpy.ops.render.render(write_still=True)
print(f"blender_build: wrote {out_png}")
