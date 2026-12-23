"""Render the factory hall as the web viewer's surroundings.

Outputs (assets/equipment/studio/):
  hall-backdrop.webp  4096 x 2048 display-referred panorama seen behind the machine
  hall-light.webp     1024 x 512 log2-encoded linear radiance for image-based lighting:
                      radiance = 2 ** (value * LOG_RANGE + LOG_MIN)
  studio.json         panorama eye point, encoding constants and the coarse hall shape (room outline and boxes of
                      racks, silos and parked lines) on which the viewer projects the panorama

Run: blender -b --factory-startup --python-exit-code 1 --python scripts/create_studio_assets.py [-- --draft]
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pha_blender_kit as kit   # noqa: E402
import pha_factory_hall as hall  # noqa: E402

OUT = hall.STUDIO
EYE = (0.0, -4.0, 4.2)          # panorama eye, near the viewer's usual camera so little of the hall is hidden from it
LIGHT_EYE = (0.0, 0.0, 1.5)     # reflections are taken where the machine stands
LOG_MIN, LOG_RANGE = -9.0, 15.0
DRAFT = '--draft' in sys.argv

scene = kit.reset_scene('PHA factory hall')
kit._MATERIALS.clear()
lines = hall.ROOT / 'assets' / 'equipment'
hall.build_hall(parked=[(lines / 'injection-motion.glb', (-13.5, 9.6, 0), 0.0), (lines / 'castfilm-motion.glb', (5.5, 9.4, 0), 0.0),
                        (lines / 'compounding-motion.glb', (-8.0, -10.2, 0), math.pi), (lines / 'sheet-motion.glb', (14.0, -9.8, 0), math.pi),
                        (lines / 'injection-motion.glb', (-18.5, -2.5, 0), math.pi / 2)])



def coarse_boxes(prefixes, slice_width=1.0):
    """Boxes [centre xyz, size xyz] in the viewer's Y-up axes that follow the listed objects in slices along X."""
    bpy.context.view_layer.update()
    boxes = []
    for holder in [o for o in bpy.data.objects if o.parent is None and o.name.startswith(prefixes)]:
        points = []
        for obj in [holder, *holder.children_recursive]:
            if obj.type != 'MESH' or obj.hide_render:
                continue
            co = np.empty(len(obj.data.vertices) * 3, np.float32)
            obj.data.vertices.foreach_get('co', co)
            world = np.array(obj.matrix_world)
            points.append(co.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3])
        points = np.concatenate(points)
        x0, x1 = points[:, 0].min(), points[:, 0].max()
        count = max(1, round((x1 - x0) / slice_width)) if holder.name.startswith('Parked') else 1
        edges = np.linspace(x0, x1, count + 1)
        for left, right in zip(edges, edges[1:]):
            part = points[(points[:, 0] >= left - 1e-4) & (points[:, 0] <= right + 1e-4)]
            if len(part) < 3:
                continue
            (_, ya, _), (_, yb, top) = part.min(0), part.max(0)
            boxes.append([round(float(v), 2) for v in ((left + right) / 2, top / 2, -(ya + yb) / 2, right - left, top, max(.1, yb - ya))])
    return boxes


camera = bpy.data.objects.new('Panorama', bpy.data.cameras.new('Panorama'))
bpy.context.scene.collection.objects.link(camera)
camera.data.type = 'PANO'
camera.data.panorama_type = 'EQUIRECTANGULAR'
# Three.js reads u = atan2(z, x) / 2pi + .5 on a Y-up world (x, z) = (Blender x, -y): the image centre looks along +X.
camera.rotation_euler = (math.pi / 2, 0, -math.pi / 2)
scene.camera = camera
print('Cycles device:', hall.use_gpu())
scene.render.engine = 'CYCLES'
scene.cycles.use_denoising = True
scene.cycles.sample_clamp_indirect = 12
scene.cycles.max_bounces = 8
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.view_settings.exposure = .25


def panorama(name, eye, width, samples):
    """Path-trace one panorama and return its image and linear pixels (bottom row first)."""
    camera.location = eye
    scene.cycles.samples = samples
    scene.render.resolution_x, scene.render.resolution_y = width, width // 2
    scene.render.image_settings.file_format, scene.render.image_settings.color_depth = 'OPEN_EXR', '32'
    path = Path(bpy.app.tempdir) / (name + '.exr')
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path))
    pixels = np.empty(width * width // 2 * 4, np.float32)
    image.pixels.foreach_get(pixels)
    return image, pixels.reshape(width // 2, width, 4)[..., :3]


backdrop, _ = panorama('backdrop', EYE, 2048 if DRAFT else 4096, 48 if DRAFT else 384)
_, radiance = panorama('light', LIGHT_EYE, 1024, 64 if DRAFT else 512)
encoded = np.clip((np.log2(np.maximum(radiance, 2.0 ** LOG_MIN)) - LOG_MIN) / LOG_RANGE, 0, 1)
light = bpy.data.images.new('hall-light', 1024, 512, float_buffer=False)
light.colorspace_settings.name = 'Non-Color'
rgba = np.ones((512, 1024, 4), np.float32)
rgba[..., :3] = encoded
light.pixels.foreach_set(rgba.ravel())


def save_webp(image, path, quality, as_render):
    settings = scene.render.image_settings
    settings.file_format, settings.color_mode, settings.quality = 'WEBP', 'RGB', quality
    if as_render:
        image.save_render(str(path), scene=scene)
    else:
        image.filepath_raw, image.file_format = str(path), 'WEBP'
        image.save(quality=quality)


save_webp(light, OUT / 'hall-light.webp', 96, False)
save_webp(backdrop, OUT / 'hall-backdrop.webp', 82, True)
mean = radiance.mean((0, 1))
(OUT / 'studio.json').write_text(json.dumps({
    'eye_m': [EYE[0], EYE[2], -EYE[1]], 'room': {'half_x': hall.HALF_X, 'half_z': hall.HALF_Y, 'eaves': hall.EAVES, 'ridge': hall.RIDGE},
    'boxes': coarse_boxes(('Rack', 'Silo', 'Parked')), 'log_min': LOG_MIN, 'log_range': LOG_RANGE, 'mean_radiance': [round(float(v), 4) for v in mean],
    'source': 'scripts/pha_factory_hall.py, rendered in Blender ' + bpy.app.version_string}, separators=(',', ':')) + '\n', encoding='utf-8', newline='\n')
print('HALL_OK mean', mean, 'max', radiance.max())
