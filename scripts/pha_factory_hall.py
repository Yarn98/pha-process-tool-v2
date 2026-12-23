"""Factory hall around the equipment models (Blender module, metres, Z up).

``build_hall`` models a portal-frame processing hall: panel walls, window band, skylights, LED high-bay lights,
overhead crane, pallet racks, silos and parked process lines. ``create_studio_assets.py`` renders it once as the
web viewer's surroundings and ``render_equipment_stills.py`` uses the same hall for the still images, so the
interactive model and the stills share one place and one light. All geometry is original and brand-neutral.
"""
import math
import random
from pathlib import Path

import bpy
from mathutils import Vector

import pha_blender_kit as kit

ROOT = Path(__file__).resolve().parents[1]
STUDIO = ROOT / 'assets' / 'equipment' / 'studio'
HALF_X, HALF_Y, EAVES, RIDGE = 24.0, 15.0, 7.6, 9.2
BAY = 6.0


def _principled(name, color, metallic=0.0, roughness=.6, emission=None, strength=0.0):
    return kit.material('Hall / ' + name, color, metallic, roughness, emission=emission, emission_strength=strength)


def floor_material(clear=None):
    """Epoxy-coated slab from the shared 4 m tile, as the web viewer uses it."""
    mat = bpy.data.materials.new('Hall / epoxy slab')
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes['Principled BSDF']
    coords = nodes.new('ShaderNodeTexCoord')
    scale = nodes.new('ShaderNodeMapping')
    scale.inputs['Scale'].default_value = (.25, .25, .25)
    links.new(coords.outputs['Object'], scale.inputs['Vector'])
    images = {}
    for key, space in (('floor-color', 'sRGB'), ('floor-detail', 'Non-Color')):
        node = nodes.new('ShaderNodeTexImage')
        node.image = bpy.data.images.load(str(STUDIO / (key + '.webp')), check_existing=True)
        node.image.colorspace_settings.name = space
        links.new(scale.outputs['Vector'], node.inputs['Vector'])
        images[key] = node
    split = nodes.new('ShaderNodeSeparateColor')
    links.new(images['floor-detail'].outputs['Color'], split.inputs['Color'])
    links.new(images['floor-color'].outputs['Color'], shader.inputs['Base Color'])
    links.new(split.outputs['Red'], shader.inputs['Roughness'])
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .06
    links.new(images['floor-color'].outputs['Color'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], shader.inputs['Normal'])
    return mat


def _ribbed_wall(name, a, b, z0, z1, inward, mat):
    """Horizontal micro-rib sandwich panel between floor points ``a`` and ``b``; ribs face ``inward``."""
    a, b, inward = Vector((*a, 0)), Vector((*b, 0)), Vector((*inward, 0))
    parts, pitch = [], .30
    for k in range(int((z1 - z0) / pitch)):
        z = z0 + pitch * (k + .5)
        mid = (a + b) / 2 + Vector((0, 0, z)) - inward * .03
        size = [abs(b.x - a.x) or .06, abs(b.y - a.y) or .06, pitch - .012]
        parts.append(kit.box(name, mid, size, mat, bevel=.004))
    backing = (a + b) / 2 + Vector((0, 0, (z0 + z1) / 2)) - inward * .10
    parts.append(kit.box(name + ' backing', backing, [abs(b.x - a.x) or .06, abs(b.y - a.y) or .06, z1 - z0], mat, bevel=0))
    return kit.join(parts, name)


def _i_beam(name, a, b, depth, width, mat, up=(0, 0, 1)):
    a, b = Vector(a), Vector(b)
    axis = (b - a).normalized()
    length, mid = (b - a).length, (a + b) / 2
    rot = axis.to_track_quat('X', 'Z' if abs(axis.z) < .9 else 'Y')
    parts = []
    for offset, size in (((0, 0, depth / 2), (length, width, .014)), ((0, 0, -depth / 2), (length, width, .014)), ((0, 0, 0), (length, .010, depth))):
        part = kit.box(name, offset, size, mat, bevel=0)
        parts.append(part)
    beam = kit.join(parts, name)
    beam.rotation_mode = 'QUATERNION'
    beam.rotation_quaternion = rot
    beam.location = mid
    return beam


def _rack(name, x, y, bays, mats, rng, facing=1):
    """Pallet rack along X with sacks, cartons and drums."""
    steel, orange = mats['rack_post'], mats['rack_beam']
    parts, w, d = [], 2.7, 1.05
    for k in range(bays + 1):
        for dy in (-d / 2, d / 2):
            parts.append(kit.box(name + ' post', (x + k * w, y + dy, 2.4), (.09, .07, 4.8), steel, bevel=0))
        for z in (.4, 1.2, 2.0, 2.8, 3.6):
            parts.append(kit.box(name + ' brace', (x + k * w, y, z), (.03, d, .03), steel, bevel=0))
    for k in range(bays):
        for z in (1.55, 3.10, 4.60):
            for dy in (-d / 2, d / 2):
                parts.append(kit.box(name + ' beam', (x + (k + .5) * w, y + dy, z), (w - .09, .045, .11), orange, bevel=0))
        for z in (0.0, 1.61, 3.16):
            for j in range(2):
                if rng.random() < .14:
                    continue
                px, h = x + (k + .27 + .47 * j) * w, rng.uniform(.55, 1.05)
                parts.append(kit.box(name + ' pallet', (px, y, z + .07), (1.12, 1.0, .13), mats['wood'], bevel=0))
                mat = mats[rng.choice(['sack', 'sack', 'carton', 'wrap', 'drum'])]
                if mat is mats['drum']:
                    for ox in (-.28, .28):
                        for oy in (-.25, .25):
                            parts.append(kit.cylinder(name + ' drum', (px + ox, y + oy, z + .57), .25, .86, 'Z', mat, segments=20))
                else:
                    layers = max(3, round(h / .16))
                    for q in range(layers):
                        parts.append(kit.box(name + ' load', (px + rng.uniform(-.012, .012), y, z + .14 + (q + .5) * h / layers),
                                             (1.06, .94, h / layers - .012), mat, bevel=.03))
    return kit.join(parts, name)


def _silo(x, y, radius, height, mats):
    parts = [kit.cylinder('Silo shell', (x, y, 1.9 + height / 2), radius, height, 'Z', mats['stainless'], segments=48),
             kit.cylinder('Silo cone', (x, y, 1.35), .14, 1.1, 'Z', mats['stainless'], radius2=radius, segments=48),
             kit.cylinder('Silo roof', (x, y, 1.9 + height + .15), radius, .3, 'Z', mats['stainless'], radius2=radius * .3, segments=48)]
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        parts.append(kit.cylinder('Silo leg', (x + radius * .92 * math.cos(a), y + radius * .92 * math.sin(a), 1.0), .06, 2.0, 'Z', mats['steel_white']))
    for z in (2.4, 2.4 + height / 2, 1.6 + height):
        parts.append(kit.cylinder('Silo band', (x, y, z), radius + .012, .05, 'Z', mats['steel_white'], segments=48))
    return kit.join(parts, 'Silo')


def _parked_line(path, location, turn=0.0):
    """An earlier export of one of our own machines, parked far behind the subject."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    added = set(bpy.data.objects) - before
    for obj in added:                                      # labels and screens keep their images outside the GLB
        for slot in obj.material_slots:
            if slot.material and slot.material.name.startswith('Decal'):
                slot.material = kit.image_material('Decal / atlas', 'decals.webp')
            elif slot.material and slot.material.name.startswith('Display / HMI live'):
                slot.material = kit.image_material('Display / HMI live', 'hmi-still.webp', 1.1)
    roots = [o for o in added if o.parent is None]
    holder = kit.empty('Parked ' + path.stem, location)
    for obj in roots:
        obj.parent = holder
    holder.rotation_euler.z = turn
    return holder


def build_hall(parked=(), front_wall=True, center_x=0.0):
    """Model the hall centred on (center_x, 0). ``parked`` lists (glb path, location, turn)."""
    before = set(bpy.data.objects)
    rng = random.Random(20261224)
    mats = {
        'wall': _principled('insulated panel', '#C9CDCC', 0, .55), 'plinth': _principled('concrete plinth', '#8D8E8A', 0, .85),
        'steel_white': _principled('structural steel', '#A9AFB0', .1, .5), 'roof': _principled('roof deck', '#B9BDBC', .2, .55),
        'crane': _principled('crane yellow', '#D9A213', 0, .42), 'dark': _principled('dark steel', '#3C4144', .3, .5),
        'rack_post': _principled('rack blue', '#24507D', .1, .5), 'rack_beam': _principled('rack orange', '#C65A1B', 0, .5),
        'wood': _principled('pallet wood', '#A07C50', 0, .85), 'sack': _principled('resin sack', '#D8D6CC', 0, .6),
        'carton': _principled('carton', '#A98358', 0, .8), 'wrap': _principled('wrapped load', '#BFCBD0', .1, .25),
        'drum': _principled('drum blue', '#1F4F86', 0, .4), 'stainless': _principled('stainless', '#C6C9CA', 1, .32),
        'duct': _principled('galvanised duct', '#B4BABC', .9, .38), 'lane': _principled('walkway green', '#4F7F63', 0, .55),
        'line': _principled('safety yellow', '#D9A914', 0, .55), 'door': _principled('roller door', '#D5D6D1', .1, .5),
        'pipe_blue': _principled('chilled water', '#2C6096', 0, .5), 'pipe_red': _principled('water return', '#9C3E33', 0, .5),
        'sky': _principled('daylight glazing', '#EAF2F7', 0, .3, emission='#DCEBF7', strength=5.0),
        'window': _principled('window daylight', '#EAF2F7', 0, .3, emission='#E3EEF6', strength=6.5),
        'lamp': _principled('LED high bay', '#FFFFFF', 0, .4, emission='#FFF6E8', strength=95.0),
        'exit': _principled('exit sign', '#1D8A4B', 0, .4, emission='#1D8A4B', strength=2.5),
        'red': _principled('extinguisher', '#B3221C', 0, .35),
    }
    slab = kit.box('Hall slab', (0, 0, -.05), (HALF_X * 2, HALF_Y * 2, .1), floor_material(), bevel=0)
    sides = [1, -1] if front_wall else [1]
    for s in sides:
        kit.box('Plinth', (0, s * (HALF_Y - .1), .55), (HALF_X * 2, .2, 1.1), mats['plinth'], bevel=.01)
        _ribbed_wall('Side wall', (-HALF_X, s * HALF_Y), (HALF_X, s * HALF_Y), 1.1, 4.7, (0, -s), mats['wall'])
        _ribbed_wall('Side wall upper', (-HALF_X, s * HALF_Y), (HALF_X, s * HALF_Y), 6.2, EAVES, (0, -s), mats['wall'])
        kit.box('Window band', (0, s * (HALF_Y - .02), 5.45), (HALF_X * 2, .04, 1.5), mats['window'], bevel=0)
        for k in range(int(HALF_X * 2 / 1.5) + 1):
            kit.box('Mullion', (-HALF_X + k * 1.5, s * (HALF_Y - .07), 5.45), (.05, .07, 1.5), mats['steel_white'], bevel=0)
        for z in (4.72, 6.18, 5.45):
            kit.box('Transom', (0, s * (HALF_Y - .07), z), (HALF_X * 2, .07, .05), mats['steel_white'], bevel=0)
    for s in (1, -1):
        kit.box('End plinth', (s * (HALF_X - .1), 0, .55), (.2, HALF_Y * 2, 1.1), mats['plinth'], bevel=.01)
        _ribbed_wall('End wall', (s * HALF_X, -HALF_Y), (s * HALF_X, HALF_Y), 1.1, RIDGE - .2, (-s, 0), mats['wall'])
    # Portal frames, purlins, roof with skylight strips
    for k in range(int(HALF_X * 2 / BAY) + 1):
        x = -HALF_X + k * BAY
        for s in sides:
            y = s * (HALF_Y - .32)
            _i_beam('Column', (x, y, 0), (x, y, EAVES), .36, .22, mats['steel_white'])
            for z in (.15, .45, .75, 1.05):
                kit.box('Column guard', (x, y, z), (.30, .44, .15), mats['line'] if round(z * 10) % 6 < 3 else mats['dark'], bevel=.01)
        for s in (1, -1):
            _i_beam('Rafter', (x, s * (HALF_Y - .3), EAVES), (x, 0, RIDGE), .42, .22, mats['steel_white'])
    slope = math.atan2(RIDGE - EAVES, HALF_Y)
    for s in (1, -1):
        for k in range(8):
            f = (k + .5) / 8
            kit.box('Purlin', (0, s * HALF_Y * (1 - f), EAVES + (RIDGE - EAVES) * f + .25), (HALF_X * 2, .08, .16), mats['steel_white'], bevel=0)
        deck = kit.box('Roof deck', (0, 0, 0), (HALF_X * 2, HALF_Y / math.cos(slope), .05), mats['roof'], bevel=0)
        deck.rotation_euler.x, deck.location = -s * slope, (0, s * HALF_Y / 2, (EAVES + RIDGE) / 2 + .38)
        for x in range(-21, 22, 6):
            light = kit.box('Skylight', (0, 0, 0), (1.5, 6.5, .04), mats['sky'], bevel=0)
            light.rotation_euler.x, light.location = -s * slope, (x, s * HALF_Y / 2, (EAVES + RIDGE) / 2 + .33)
    # LED high bays, three rows between the frames
    for y in (-8.5, 0.0, 8.5):
        for x in range(-21, 22, 6):
            z = 6.7
            kit.box('High bay body', (x, y, z + .06), (.62, .34, .10), mats['dark'], bevel=.01)
            kit.box('High bay', (x, y, z), (.56, .28, .02), mats['lamp'], bevel=0)
            for dx in (-.25, .25):
                kit.cylinder('High bay wire', (x + dx, y, z + .9), .006, 1.6, 'Z', mats['dark'], segments=6)
    # Overhead crane across the hall
    cx = -10.5
    for dx in (-.7, .7):
        kit.box('Crane girder', (cx + dx, 0, 6.05), (.32, HALF_Y * 2 - 1.4, .62), mats['crane'], bevel=.02)
    kit.box('Crane trolley', (cx, 4.2, 6.55), (1.9, 1.1, .45), mats['dark'], bevel=.03)
    kit.cylinder('Crane rope', (cx, 4.2, 5.3), .018, 2.2, 'Z', mats['dark'], segments=8)
    kit.box('Crane hook block', (cx, 4.2, 4.1), (.26, .2, .42), mats['crane'], bevel=.03)
    for s in sides:
        _i_beam('Crane runway', (-HALF_X, s * (HALF_Y - .75), 5.6), (HALF_X, s * (HALF_Y - .75), 5.6), .44, .26, mats['steel_white'])
    # Services along the back wall: duct, chilled water, cable tray
    kit.cylinder('Exhaust duct', (0, HALF_Y - 1.7, 6.5), .38, HALF_X * 2, 'X', mats['duct'], segments=40)
    for x in range(-21, 22, 3):
        kit.cylinder('Duct flange', (x, HALF_Y - 1.7, 6.5), .40, .04, 'X', mats['duct'], segments=40)
    for k, key in enumerate(('pipe_blue', 'pipe_red', 'duct')):
        kit.cylinder('Service pipe', (0, HALF_Y - .55, 3.9 - k * .22), .06, HALF_X * 2, 'X', mats[key], segments=20)
    kit.box('Cable tray', (0, HALF_Y - .62, 4.35), (HALF_X * 2, .40, .07), mats['duct'], bevel=0)
    # Door, exit, extinguishers
    for x in (15.0,):
        for k in range(16):
            kit.box('Roller door', (x, HALF_Y - .16, .15 + k * .25), (4.2, .05, .24), mats['door'], bevel=.01)
        for dx in (-2.2, 2.2):
            kit.box('Door frame', (x + dx, HALF_Y - .2, 2.1), (.16, .2, 4.3), mats['line'], bevel=0)
        kit.box('Door head', (x, HALF_Y - .25, 4.3), (4.6, .4, .4), mats['steel_white'], bevel=0)
    kit.box('Exit sign', (9.4, HALF_Y - .22, 2.7), (.62, .06, .24), mats['exit'], bevel=.01)
    kit.box('Exit door', (9.4, HALF_Y - .18, 1.1), (1.0, .06, 2.2), mats['steel_white'], bevel=.01)
    for x in (-15.0, -3.0, 9.0):
        kit.cylinder('Extinguisher', (x + 1.1, HALF_Y - .32, .95), .08, .5, 'Z', mats['red'], segments=20)
    # Stock, silos and parked lines
    _rack('Rack back', -22.5, HALF_Y - 1.9, 3, mats, rng)
    _rack('Rack back 2', -1.8, HALF_Y - 1.9, 3, mats, rng)
    if front_wall:
        _rack('Rack front', -20.5, -HALF_Y + 1.9, 5, mats, rng)
        _rack('Rack front 2', 4.0, -HALF_Y + 1.9, 5, mats, rng)
    for y in (-8.6, -6.0, -3.4):
        _silo(HALF_X - 2.2, y, 1.05, 3.6, mats)
    # Walkway and bay lines beyond the area the viewer's own floor covers
    for y in (6.6, -6.6):
        kit.box('Walkway', (0, y + math.copysign(.6, y), .001), (HALF_X * 2 - 2, 1.0, .002), mats['lane'], bevel=0)
        for dy in (0, 1.2):
            kit.box('Walkway line', (0, y + math.copysign(dy, y), .002), (HALF_X * 2 - 2, .09, .003), mats['line'], bevel=0)
    for path, location, turn in parked:
        if Path(path).exists():
            _parked_line(Path(path), location, turn)
    for obj in set(bpy.data.objects) - before:
        if obj.parent is None:
            obj.location.x += center_x
    world = bpy.context.scene.world or bpy.data.worlds.new('World')
    bpy.context.scene.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (.55, .62, .70, 1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = .35
    return slab


def use_gpu():
    """Path-trace on OptiX/CUDA when present; the CPU gives the same image more slowly."""
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for backend in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
        try:
            prefs.compute_device_type = backend
        except TypeError:
            continue
        prefs.get_devices()
        devices = [d for d in prefs.devices if d.type == backend]
        if devices:
            for device in prefs.devices:
                device.use = device.type == backend
            bpy.context.scene.cycles.device = 'GPU'
            return backend
    bpy.context.scene.cycles.device = 'CPU'
    return 'CPU'
