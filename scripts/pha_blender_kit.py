"""Reusable Blender parts and PBR materials for the PHA equipment models.

Imported by ``scripts/create_*.py`` inside Blender. Units are metres, Z is up,
X is the process axis and -Y is the operator side that faces the default web
camera. Parts are brand-neutral teaching representations; a caller documents
which dimensions are sourced and which are illustrative.
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

TAU = math.tau
STUDIO = Path(__file__).resolve().parents[1] / 'assets' / 'equipment' / 'studio'


# --------------------------------------------------------------------------- scene

def reset_scene(name):
    """Empty the startup scene and set metric units."""
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for block in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.actions):
        for item in list(block):
            block.remove(item)
    scene = bpy.context.scene
    scene.name = name
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    return scene


def collection():
    return bpy.context.scene.collection


def link(obj, parent=None, keep_world=False):
    collection().objects.link(obj)
    if parent is not None:
        if keep_world:
            bpy.context.view_layer.update()
            world = obj.matrix_world.copy()
            obj.parent = parent
            obj.matrix_world = world
        else:
            obj.parent = parent
    return obj


def empty(name, location=(0, 0, 0), parent=None, group=None, size=.12):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_size = size
    obj.location = location
    link(obj, parent)
    if group:
        obj['motion_group'] = group
    return obj


def reparent(obj, parent):
    """Parent while preserving the current world transform."""
    bpy.context.view_layer.update()
    world = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_world = world
    return obj


# ------------------------------------------------------------------------ materials

def srgb(hex_or_tuple):
    """Convert an sRGB colour (hex string or 0-255 tuple) to linear floats."""
    if isinstance(hex_or_tuple, str):
        value = hex_or_tuple.lstrip('#')
        rgb = [int(value[i:i + 2], 16) for i in (0, 2, 4)]
    else:
        rgb = list(hex_or_tuple)

    def channel(c):
        c = c / 255
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return tuple(channel(c) for c in rgb)


_MATERIALS = {}


def material(name, color, metallic=0.0, roughness=.5, alpha=1.0, emission=None,
             emission_strength=0.0, coat=0.0):
    """Principled material whose values survive glTF export (no procedural maps)."""
    if name in _MATERIALS:
        return _MATERIALS[name]
    mat = bpy.data.materials.new(name)
    base = srgb(color) if not isinstance(color, tuple) or max(color) > 1 else color
    mat.diffuse_color = (*base, alpha)
    mat.metallic = metallic
    mat.roughness = roughness
    try:
        mat.use_nodes = True
    except AttributeError:
        pass
    shader = mat.node_tree.nodes.get('Principled BSDF')
    values = {'Base Color': (*base, 1), 'Metallic': metallic, 'Roughness': roughness,
              'Alpha': alpha, 'Coat Weight': coat}
    if emission is not None:
        values['Emission Color'] = (*srgb(emission), 1)
        values['Emission Strength'] = emission_strength
    for key, value in values.items():
        socket = shader.inputs.get(key)
        if socket is not None:
            socket.default_value = value
    if alpha < 1:
        for attr, value in (('surface_render_method', 'BLENDED'), ('blend_method', 'BLEND')):
            try:
                setattr(mat, attr, value)
            except (AttributeError, TypeError):
                pass
        mat.use_backface_culling = False
    _MATERIALS[name] = mat
    return mat


def palette():
    """Shared brand-neutral industrial palette. Values are sRGB, PBR metal/rough."""
    return {
        'paint': material('Paint / light machine grey', '#D3D3CC', 0, .46, coat=.25),
        'paint_accent': material('Paint / forest green', '#2E5E43', 0, .42, coat=.3),
        'paint_dark': material('Paint / anthracite base', '#34393B', 0, .58),
        'paint_mid': material('Paint / slate grey', '#7C8488', 0, .5, coat=.2),
        'steel': material('Steel / machined', '#C3C6C7', 1, .36),
        'steel_dark': material('Steel / blackened', '#4A4E52', .85, .48),
        'stainless': material('Steel / brushed stainless', '#C9CACA', 1, .38),
        'chrome': material('Steel / hard chrome', '#E6E8EA', 1, .07),
        'cast': material('Cast iron / painted grey', '#7A7F80', .2, .62),
        'heater': material('Heater band / stainless mica', '#A7A39A', .75, .45),
        'ceramic': material('Heater band / ceramic', '#D8CFBD', 0, .78),
        'brass': material('Brass / fittings', '#C9A15B', 1, .32),
        'copper': material('Copper / thermocouple', '#C27A4A', 1, .35),
        'rubber': material('Rubber / black hose', '#1E1F21', 0, .82),
        'hose_blue': material('Hose / cooling supply blue', '#2D5F9E', 0, .6),
        'hose_red': material('Hose / cooling return red', '#A83A32', 0, .6),
        'cable': material('Cable / grey jacket', '#5B5F63', 0, .7),
        'glass': material('Polycarbonate / guard window', '#DDE6E6', 0, .02, alpha=.07),
        'smoked': material('Polycarbonate / smoked', '#9AA7A8', 0, .06, alpha=.28),
        'screen': material('Display / HMI glass', '#0F1D1A', 0, .12, emission='#203C34',
                           emission_strength=1.2),
        'estop': material('Button / emergency stop red', '#C1271D', 0, .35),
        'estop_base': material('Button / emergency stop yellow', '#E7B416', 0, .45),
        'lamp_red': material('Lamp / red', '#C72B22', 0, .25, alpha=.92),
        'lamp_amber': material('Lamp / amber', '#E39B19', 0, .25, alpha=.92),
        'lamp_green': material('Lamp / green', '#2E9E57', 0, .25, alpha=.92),
        'warning': material('Label / safety yellow', '#E8B612', 0, .5),
        'black': material('Plastic / black', '#141516', 0, .55),
        'section': material('Section cut / terracotta', '#9A4F24', 0, .7),
        'polymer': material('Polymer / sage green', '#3E8C5A', 0, .35),
        'polymer_marker': material('Polymer / bright marker', '#7FD39A', 0, .3,
                                   emission='#3E8C5A', emission_strength=.4),
        'pellet': material('Polymer / natural pellet', '#C9C2A4', 0, .45),
        'floor_line': material('Floor / safety line', '#D9A914', 0, .7),
    }


# ------------------------------------------------------------------- mesh plumbing

def _finish(name, bm, mat=None, parent=None, smooth_angle=None, location=None):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth_angle is not None:
        for poly in mesh.polygons:
            poly.use_smooth = True
        try:
            mesh.set_sharp_from_angle(angle=smooth_angle)
        except AttributeError:
            pass
    obj = bpy.data.objects.new(name, mesh)
    if mat is not None:
        mesh.materials.append(mat)
    if location is not None:
        obj.location = location
    return link(obj, parent)


AXES = {'X': Matrix.Rotation(math.pi / 2, 4, 'Y'), 'Y': Matrix.Rotation(-math.pi / 2, 4, 'X'),
        'Z': Matrix.Identity(4)}


def box(name, center, size, mat=None, parent=None, bevel=.004, segments=1):
    """Axis-aligned box from centre and full size; small chamfer catches highlights."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(center), verts=bm.verts)
    if bevel and min(size) > 2.5 * bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, offset_type='OFFSET',
                        segments=segments, profile=.5, affect='EDGES', clamp_overlap=True)
    return _finish(name, bm, mat, parent, smooth_angle=math.radians(50))


def span_box(name, lo, hi, mat=None, parent=None, bevel=.004):
    lo, hi = Vector(lo), Vector(hi)
    return box(name, (lo + hi) / 2, hi - lo, mat, parent, bevel)


def cylinder(name, center, radius, length, axis='X', mat=None, parent=None, segments=32,
             radius2=None, smooth=True):
    """Cylinder or frustum centred on ``center`` along a principal axis."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments, radius1=radius,
                          radius2=radius if radius2 is None else radius2, depth=length,
                          matrix=Matrix.Translation(Vector(center)) @ AXES[axis])
    return _finish(name, bm, mat, parent, smooth_angle=math.radians(40) if smooth else None)


def between(name, a, b, radius, mat=None, parent=None, segments=16, radius2=None):
    """Cylinder whose axis runs from point ``a`` to point ``b``."""
    a, b = Vector(a), Vector(b)
    direction = b - a
    rot = direction.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius,
                          radius2=radius if radius2 is None else radius2, depth=direction.length,
                          matrix=Matrix.Translation((a + b) / 2) @ rot)
    return _finish(name, bm, mat, parent, smooth_angle=math.radians(40))


def ring(name, x0, x1, r_in, r_out, center=(0, 0), mat=None, parent=None, segments=48,
         arc=(0, TAU), cap_mat=None):
    """Hollow cylinder (or partial arc) along X between x0 and x1.

    ``center`` is the (y, z) of the axis. With a partial ``arc`` the exposed cut
    faces receive ``cap_mat`` (e.g. the section colour) for a cutaway look.
    Angles are measured from +Y toward +Z.
    """
    full = abs(arc[1] - arc[0] - TAU) < 1e-6
    n = segments if full else max(4, int(segments * (arc[1] - arc[0]) / TAU))
    count = n if full else n + 1
    angles = [arc[0] + (arc[1] - arc[0]) * i / n for i in range(count)]
    bm = bmesh.new()
    rings = []
    for x, r in ((x0, r_in), (x1, r_in), (x0, r_out), (x1, r_out)):
        rings.append([bm.verts.new((x, center[0] + r * math.cos(a), center[1] + r * math.sin(a)))
                      for a in angles])
    inner0, inner1, outer0, outer1 = rings
    faces = []
    for i in range(n):
        j = (i + 1) % count
        faces.append((bm.faces.new((inner0[j], inner1[j], inner1[i], inner0[i])), 'side'))
        faces.append((bm.faces.new((outer0[i], outer1[i], outer1[j], outer0[j])), 'side'))
        faces.append((bm.faces.new((inner0[i], outer0[i], outer0[j], inner0[j])), 'end'))
        faces.append((bm.faces.new((inner1[j], outer1[j], outer1[i], inner1[i])), 'end'))
    if not full:
        for k in (0, count - 1):
            face = bm.faces.new((inner0[k], inner1[k], outer1[k], outer0[k]))
            faces.append((face, 'cut'))
    for face, kind in faces:
        face.material_index = 1 if (kind == 'cut' and cap_mat is not None) else 0
        face.smooth = kind == 'side'
    bmesh.ops.recalc_face_normals(bm, faces=[f for f, _ in faces])
    obj = _finish(name, bm, mat, parent)
    if cap_mat is not None:
        obj.data.materials.append(cap_mat)
    return obj


def hexagon(name, center, across_flats, length, axis='X', mat=None, parent=None):
    """Hexagonal prism (nuts, socket recesses) with a light edge chamfer."""
    radius = across_flats / math.sqrt(3)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=radius, radius2=radius, depth=length,
                          matrix=Matrix.Translation(Vector(center)) @ AXES[axis] @
                          Matrix.Rotation(math.pi / 6, 4, 'Z'))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(length, across_flats) * .06, segments=1,
                    affect='EDGES', clamp_overlap=True)
    return _finish(name, bm, mat, parent)


def cap_screw(name, center, axis='X', d=.016, sign=1, mat=None, parent=None):
    """Socket-head cap screw head (ISO 4762 proportions: head Ø1.5d, height d)."""
    head = cylinder(name, center, .75 * d, d, axis, mat, parent, segments=20)
    offset = Vector({'X': (1, 0, 0), 'Y': (0, 1, 0), 'Z': (0, 0, 1)}[axis]) * sign * (d * .5 + .0005)
    socket = hexagon(name + ' socket', Vector(center) + offset * .98, .43 * d, .002, axis,
                     palette()['black'], parent)
    return join([head, socket], name)


def nut(name, center, axis='X', thread_d=.08, height=None, mat=None, parent=None):
    """Hex nut sized from thread diameter (across flats ~1.5d, height ~0.8d)."""
    return hexagon(name, center, 1.5 * thread_d, height or .8 * thread_d, axis, mat, parent)


def tube_path(name, points, radius, mat=None, parent=None, resolution=6, bevel_resolution=3,
              smooth=True):
    """Sweep a circle along a smooth path through ``points`` (hoses, cables, pipes)."""
    curve = bpy.data.curves.new(name + ' path', 'CURVE')
    curve.dimensions = '3D'
    curve.resolution_u = resolution
    curve.bevel_depth = radius
    curve.bevel_resolution = bevel_resolution
    curve.use_fill_caps = True
    spline = curve.splines.new('BEZIER')
    spline.bezier_points.add(len(points) - 1)
    for point, co in zip(spline.bezier_points, points):
        point.co = co
        point.handle_left_type = point.handle_right_type = 'AUTO'
    holder = bpy.data.objects.new(name + ' curve', curve)
    collection().objects.link(holder)
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(holder.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(holder, do_unlink=True)
    bpy.data.curves.remove(curve)
    mesh.name = name
    if smooth:
        for poly in mesh.polygons:
            poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    if mat is not None:
        mesh.materials.clear()
        mesh.materials.append(mat)
    return link(obj, parent)


def hose(name, a, b, radius, mat, sag=.12, parent=None, bulge=(0, 0, 0)):
    """Flexible hose hanging between two fittings."""
    a, b = Vector(a), Vector(b)
    mid = (a + b) / 2 + Vector((0, 0, -sag)) + Vector(bulge)
    return tube_path(name, [a, a.lerp(mid, .55), mid, b.lerp(mid, .55), b], radius, mat, parent)


def join(objects, name):
    """Join meshes (keeps material slots) to reduce draw calls in the web viewer. Labels among the objects or their
    children (see decal) stay separate, because only they carry texture coordinates, and follow the joined mesh."""
    objects = [o for o in objects if o is not None and o.type == 'MESH']
    labels = [o for o in objects if o.get('decal')] + [c for o in objects for c in o.children if c.get('decal')]
    objects = [o for o in objects if not o.get('decal')]
    if not objects:
        return None
    target = objects[0]
    for label in labels:
        reparent(label, target)
    if len(objects) > 1:
        with bpy.context.temp_override(active_object=target, object=target,
                                       selected_objects=objects, selected_editable_objects=objects):
            bpy.ops.object.join()
    target.name = name
    target.data.name = name
    return target


def boolean_cut(obj, center, size, cap_mat=None):
    """Remove a box region from ``obj``; new cut faces take the section material."""
    cutter = box(obj.name + ' cutter', center, size, cap_mat or palette()['section'], bevel=0)
    mod = obj.modifiers.new('Cutaway', 'BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.object = cutter
    mod.solver = 'EXACT'
    mod.material_mode = 'TRANSFER'
    with bpy.context.temp_override(object=obj, active_object=obj):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)
    return obj


# ------------------------------------------------------------------ labels and screens
# Flat rectangles with texture coordinates: safety signs, name plates and dials from the shared atlas
# (scripts/create_surface_textures.py) and the operator display that the web players draw live.

FACES = {'-Y': ((1, 0, 0), (0, 0, 1)), '+Y': ((-1, 0, 0), (0, 0, 1)), '+X': ((0, 1, 0), (0, 0, 1)),
         '-X': ((0, -1, 0), (0, 0, 1)), '+Z': ((1, 0, 0), (0, 1, 0))}


def image_material(name, file, emission=0.0):
    """Material showing an image of the studio folder. The GLB leaves the image out: the player adds it by name."""
    if name in _MATERIALS:
        return _MATERIALS[name]
    mat = material(name, '#FFFFFF', 0, .45)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    texture = nodes.new('ShaderNodeTexImage')
    texture.image = bpy.data.images.load(str(STUDIO / file), check_existing=True)
    shader = nodes['Principled BSDF']
    if emission:
        shader.inputs['Base Color'].default_value = (.01, .012, .012, 1)
        shader.inputs['Roughness'].default_value = .12
        shader.inputs['Emission Strength'].default_value = emission
        links.new(texture.outputs['Color'], shader.inputs['Emission Color'])
    else:
        links.new(texture.outputs['Color'], shader.inputs['Base Color'])
        links.new(texture.outputs['Alpha'], shader.inputs['Alpha'])
    return mat


def picture(name, center, width, height, face, mat, rect=(0, 0, 1, 1), parent=None, lift=.0012):
    """Textured rectangle on a surface: ``face`` is a key of FACES or a (right, up) vector pair and ``rect`` the image
    part (u0, v0, u1, v1) with v upwards."""
    right, up = [Vector(v).normalized() for v in (FACES[face] if isinstance(face, str) else face)]
    middle = Vector(center) + right.cross(up) * lift
    bm = bmesh.new()
    layer = bm.loops.layers.uv.new('UVMap')
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    quad = bm.faces.new([bm.verts.new(middle + right * a * width / 2 + up * b * height / 2) for a, b in corners])
    for loop, (a, b) in zip(quad.loops, corners):
        loop[layer].uv = (rect[0] if a < 0 else rect[2], rect[1] if b < 0 else rect[3])
    obj = _finish(name, bm, mat, parent)
    obj['decal'] = 1
    return obj


def decal(key, center, width, face='-Y', parent=None):
    """Label ``key`` of the atlas, ``width`` metres wide, on a surface point."""
    atlas = json.loads((STUDIO / 'decals.json').read_text(encoding='utf-8'))
    x, y, w, h = atlas['rects'][key]
    full, tall = atlas['size']
    return picture('Decal ' + key, center, width, width * h / w, face, image_material('Decal / atlas', 'decals.webp'),
                   (x / full, 1 - (y + h) / tall, (x + w) / full, 1 - y / tall), parent)


def plate(name, points, thickness, mat):
    """Flat polygon through ``points`` with ``thickness`` along its normal (gussets, brackets)."""
    points = [Vector(p) for p in points]
    normal = (points[1] - points[0]).cross(points[2] - points[0]).normalized() * thickness / 2
    bm = bmesh.new()
    a, b = [bm.verts.new(p - normal) for p in points], [bm.verts.new(p + normal) for p in points]
    bm.faces.new(list(reversed(a)))
    bm.faces.new(b)
    for i in range(len(points)):
        j = (i + 1) % len(points)
        bm.faces.new((a[i], a[j], b[j], b[i]))
    return _finish(name, bm, mat)


def torus(name, center, radius, thickness, axis='X', mat=None, segments=20, sides=8):
    """Ring of round section about a principal axis (lifting eyes, hand wheels, hose clamps)."""
    bm = bmesh.new()
    rows = [[bm.verts.new(Vector(center) + AXES[axis] @ Vector(((radius + thickness * math.cos(b)) * math.cos(a),
                                                               (radius + thickness * math.cos(b)) * math.sin(a), thickness * math.sin(b))))
             for b in [TAU * k / sides for k in range(sides)]] for a in [TAU * i / segments for i in range(segments)]]
    for i in range(segments):
        for k in range(sides):
            bm.faces.new((rows[i][k], rows[(i + 1) % segments][k], rows[(i + 1) % segments][(k + 1) % sides], rows[i][(k + 1) % sides]))
    return _finish(name, bm, mat, smooth_angle=math.radians(60))


def stand(name, x0, x1, y0, y1, top, mats, bays=1, post=.045, mat='paint_dark', tie=.18, feet=True, front_tie=False):
    """Welded square-tube stand as a list of parts: posts at x0..x1 and y0/y1 (centres), top and low tie rails, corner
    gussets and levelling feet. ``top`` is the upper face. The operator side stays open unless ``front_tie``."""
    m, parts = mats[mat], []
    xs = [x0 + (x1 - x0) * i / bays for i in range(bays + 1)] if x1 - x0 > post else [x0]
    foot = .035 if feet else 0
    for x in xs:
        for y in (y0, y1):
            parts.append(box(name + ' post', (x, y, (top + foot) / 2), (post, post, top - foot), m, bevel=.003))
            if feet:
                parts += [cylinder(name + ' foot', (x, y, .006), post * .95, .012, 'Z', mats['rubber'], segments=18),
                          cylinder(name + ' foot cup', (x, y, .017), post * .8, .010, 'Z', mats['steel_dark'], segments=18, radius2=post * .5),
                          cylinder(name + ' foot stud', (x, y, .032), .007, .022, 'Z', mats['steel'], segments=10),
                          hexagon(name + ' foot nut', (x, y, .029), .02, .008, 'Z', mats['steel'])]
        for z in (top - post / 2, tie):
            parts.append(box(name + ' cross rail', (x, (y0 + y1) / 2, z), (post * .9, abs(y1 - y0) - post, post * .9), m, bevel=.003))
    for y in (y0, y1):
        for z in (top - post / 2, tie):
            if len(xs) < 2 or (z == tie and y == y0 and not front_tie):
                continue
            for a, b in zip(xs, xs[1:]):
                parts.append(box(name + ' rail', ((a + b) / 2, y, z), (b - a - post, post * .9, post * .9), m, bevel=.003))
        leg = min(.11, (top - tie) * .3)
        for a, b in zip(xs, xs[1:]):
            for x, d in ((a + post / 2, 1), (b - post / 2, -1)):
                corner = Vector((x, y, top - post * .95))
                parts.append(plate(name + ' gusset', [corner, corner + Vector((d * leg, 0, 0)), corner + Vector((0, 0, -leg))], .006, m))
    return parts


def cable(name, points, mat, radius=.005):
    """Flexible lead or hose through ``points`` (low resolution: many of them are drawn)."""
    return tube_path(name, points, radius, mat, resolution=4, bevel_resolution=1)


def pipe_run(name, points, radius, mat, mats, clamps=0):
    """Rigid pipe with elbows: straight runs joined by swept bends; ``clamps`` adds that many clips per run."""
    pts, r = [Vector(p) for p in points], radius * 2.6
    parts, start = [], pts[0]
    for i in range(1, len(pts)):
        end, bend = pts[i], None
        if i < len(pts) - 1:
            before, after = (pts[i] - pts[i - 1]).normalized(), (pts[i + 1] - pts[i]).normalized()
            end, leave = pts[i] - before * r, pts[i] + after * r
            bend = [end.lerp(pts[i], t).lerp(pts[i].lerp(leave, t), t) for t in (0, .2, .4, .6, .8, 1)]
        parts.append(between(name, start, end, radius, mat, segments=14))
        for k in range(clamps):
            middle, along = start.lerp(end, (k + .5) / clamps), (end - start).normalized() * .012
            parts.append(between(name + ' clamp', middle - along, middle + along, radius * 1.22, mats['steel'], segments=14))
        if bend:
            parts.append(tube_path(name + ' bend', bend, radius, mat, resolution=1, bevel_resolution=2))
            start = leave
    return parts


def ball_valve(name, center, radius, axis, mats, color='hose_red'):
    """Hand valve on a pipe along ``axis``: hex body, stem and lever on top."""
    c = Vector(center)
    lever = {'X': (.10, .018, .006), 'Y': (.018, .10, .006), 'Z': (.10, .018, .006)}[axis]
    side = Vector((0, 0, 1)) if axis != 'Z' else Vector((0, -1, 0))
    tip = c + side * radius * 2.3
    grip = Vector({'X': (.045, 0, 0), 'Y': (0, .045, 0), 'Z': (.045, 0, 0)}[axis])
    return [hexagon(name, c, radius * 3.0, radius * 3.6, axis, mats['brass']), between(name + ' stem', c, tip, radius * .35, mats['steel'], segments=10),
            box(name + ' lever', tip + grip, lever, mats[color], bevel=.002)]


# ---------------------------------------------------------------------- components

def plate_with_holes(name, x0, x1, half_w, half_h, holes, z_axis, mat, face_mat=None,
                     hole_r=.045, parent=None, bevel=.01):
    """Platen-like plate on the YZ plane with round through holes (tie bars)."""
    body = box(name, ((x0 + x1) / 2, 0, z_axis), (x1 - x0, 2 * half_w, 2 * half_h), mat, parent,
               bevel=bevel, segments=2)
    for i, (y, z) in enumerate(holes):
        cutter = cylinder(name + ' hole %d' % i, ((x0 + x1) / 2, y, z), hole_r, (x1 - x0) * 1.4,
                          'X', face_mat or mat)
        mod = body.modifiers.new('Hole %d' % i, 'BOOLEAN')
        mod.operation, mod.object, mod.solver = 'DIFFERENCE', cutter, 'EXACT'
        with bpy.context.temp_override(object=body, active_object=body):
            bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cutter, do_unlink=True)
    return body


def heater_band(name, x, radius, width, mat, terminal_mat, center=(0, 0), parent=None,
                angle=math.pi / 2, cap_mat=None, arc=(0, TAU), lead=None):
    """Clamp-on band heater with terminal box at ``angle`` (from +Y toward +Z), clamp lugs and, when ``lead`` gives a
    raceway point, an armoured supply lead."""
    y0, z0 = center
    mats = palette()
    ty, tz = math.cos(angle), math.sin(angle)
    at = lambda r, dx=0.0: (x + dx, y0 + r * ty, z0 + r * tz)
    parts = [ring(name, x - width / 2, x + width / 2, radius, radius + .012, center, mat, arc=arc, cap_mat=cap_mat)]
    for dx in (-width * .32, width * .32):                 # tightening straps of the band
        if width > .05:
            parts.append(ring(name + ' strap', x + dx - .005, x + dx + .005, radius + .012, radius + .0145, center, mats['steel'], arc=arc))
    parts += [box(name + ' terminal', at(radius + .03), (min(width * .6, .07), .034, .034), terminal_mat, bevel=.004),
              box(name + ' clamp', (x, y0 - (radius + .016) * ty, z0 - (radius + .016) * tz), (width * .5, .02, .02), mat, bevel=.002)]
    if lead is not None:
        start, end = Vector(at(radius + .046)), Vector(lead)
        out = Vector((0, ty, tz)) * .05
        parts += [between(name + ' gland', at(radius + .044), at(radius + .058), .008, mats['brass'], segments=10),
                  cable(name + ' lead', [start, start + out, end.lerp(start, .45) + Vector((0, 0, .05)), end], mats['cable'], .0055)]
    obj = join(parts, name)
    if parent is not None:
        obj.parent = parent
    return obj


def hydraulic_cylinder(name, start, end, bore_r, rod_r, mats, parent=None, rod_parent=None,
                       rod_length=None, ports=True, rod_inset=None):
    """Tie-rod hydraulic cylinder from ``start`` (cap end) to ``end`` (rod end) on X.

    Returns (body, rod). The rod reaches ``rod_length`` outward from ``end`` along +X or -X and
    ``rod_inset`` (default 0.6 of the body) back inside it; it is a separate object so a mechanism
    can move it. A rod that retracts by a stroke s needs rod_inset + s inside the body.
    """
    (x0, y, z), (x1, _, _) = start, end
    direction = 1 if x1 > x0 else -1
    length = abs(x1 - x0)
    mid = (x0 + x1) / 2
    parts = [cylinder(name + ' barrel', (mid, y, z), bore_r, length * .86, 'X', mats['paint_accent'])]
    for xc in (x0 + direction * length * .04, x1 - direction * length * .04):
        parts.append(box(name + ' end cap', (xc, y, z), (length * .08, bore_r * 2.4, bore_r * 2.4),
                         mats['steel_dark'], bevel=.004))
    for dy in (-1, 1):
        for dz in (-1, 1):
            parts.append(cylinder(name + ' tie rod', (mid, y + dy * bore_r * .98, z + dz * bore_r * .98),
                                  bore_r * .09, length, 'X', mats['steel'], segments=10))
    if ports:
        for xc in (x0 + direction * length * .1, x1 - direction * length * .1):
            parts.append(cylinder(name + ' port', (xc, y, z + bore_r * 1.3), bore_r * .22, bore_r * .5,
                                  'Z', mats['brass'], segments=12))
    body = join(parts, name)
    if parent is not None:
        body.parent = parent
    rod_length = rod_length or length * .9
    inset = length * .6 if rod_inset is None else rod_inset
    rod = cylinder(name + ' rod', (x1 + direction * (rod_length - inset) / 2, y, z),
                   rod_r, rod_length + inset, 'X', mats['chrome'], parent=rod_parent)
    return body, rod


def motor(name, center, radius, length, axis_dir, mats, parent=None, fins=None, feet=False):
    """Totally enclosed fan-cooled motor along X: finned frame, end shields, fan cover with grille, terminal box with
    cable gland, rating plate and, for floor-mounted sizes, feet and a lifting eye.

    ``axis_dir`` is +1 when the output flange faces +X.
    """
    x, y, z = center
    paint, dark = mats['paint_accent'], mats['steel_dark']
    fins = fins or max(16, min(36, round(TAU * radius / .024)))
    depth, body = radius * .11, length * .74
    parts = [cylinder(name + ' frame', center, radius, body, 'X', paint, segments=40)]
    for i in range(fins):
        a = TAU * (i + .5) / fins
        if math.sin(a) > .93 or (feet and math.sin(a) < -.86):       # the terminal box and the feet take these places
            continue
        fin = box(name + ' fin', (0, radius + depth / 2 - .001, 0), (body * .97, depth, max(.0022, radius * .035)), paint, bevel=0)
        fin.rotation_euler.x, fin.location = a, center
        parts.append(fin)
    for d in (-1, 1):                                                # bolted end shields
        parts.append(cylinder(name + ' end shield', (x + d * (body / 2 + length * .055), y, z), radius * 1.06, length * .11, 'X', paint,
                              segments=40, radius2=radius * (1.06 if d == -axis_dir else 1.0)))
        for k in range(4):
            a = TAU * (k + .5) / 4
            parts.append(hexagon(name + ' shield bolt', (x + d * (body / 2 + length * .11 + .002), y + radius * .9 * math.cos(a), z + radius * .9 * math.sin(a)),
                                 radius * .12, .006, 'X', mats['steel']))
    xf = x - axis_dir * (length / 2 + .02)
    parts.append(cylinder(name + ' fan cover', (xf - axis_dir * .012, y, z), radius * 1.08, .10, 'X', dark, segments=40,
                          radius2=radius * 1.08))
    face = xf - axis_dir * .064
    parts.append(cylinder(name + ' fan shadow', (face + axis_dir * .001, y, z), radius * .92, .003, 'X', mats['black'], segments=32))
    for r in [radius * f for f in (.18, .36, .54, .72, .9)]:
        parts.append(ring(name + ' grille', face - .003, face + .003, r, r + radius * .03 + .001, (y, z), dark, segments=28))
    for k in range(4):
        spoke = box(name + ' grille spoke', (0, 0, 0), (.004, radius * 1.84, radius * .035), dark, bevel=0)
        spoke.rotation_euler.x, spoke.location = math.pi * k / 4, (face, y, z)
        parts.append(spoke)
    tw, tz = min(length * .34, .16), z + radius + radius * .24
    parts += [box(name + ' terminal box', (x, y, tz), (tw, radius * .8, radius * .5), paint, bevel=.006, segments=2),
              box(name + ' terminal lid', (x, y, tz + radius * .27), (tw * 1.04, radius * .84, radius * .07), paint, bevel=.003),
              cylinder(name + ' cable gland', (x, y + radius * .46, tz), radius * .1, radius * .16, 'Y', mats['brass'], segments=12),
              cylinder(name + ' flange', (x + axis_dir * (length / 2 + .010), y, z), radius * 1.05, .02, 'X', dark, segments=40),
              box(name + ' rating plate', (x - length * .16, y - radius - depth - .001, z), (min(.10, length * .3), .003, min(.06, radius * .5)),
                  mats['steel'], bevel=0)]
    if radius > .1:
        parts.append(decal('plate_motor', (x - length * .16, y - radius - depth - .0025, z), min(.098, length * .29)))
    if feet:
        for d in (-1, 1):
            parts.append(box(name + ' foot', (x + d * body * .36, y, z - radius - .012), (body * .2, radius * 2.0, .024), paint, bevel=.004))
            for dy in (-1, 1):
                parts.append(box(name + ' foot web', (x + d * body * .36, y + dy * radius * .62, z - radius * .82), (body * .16, .012, radius * .42), paint, bevel=.002))
                parts.append(hexagon(name + ' foot bolt', (x + d * body * .36, y + dy * radius * .86, z - radius + .006), .02, .012, 'Z', mats['steel']))
        parts.append(torus(name + ' lifting eye', (x + length * .28, y, z + radius + .035), .022, .006, 'Y', mats['steel']))
    obj = join(parts, name)
    if parent is not None:
        obj.parent = parent
    return obj


def drying_hopper(name, x, y, z_flange, mats, parent=None, radius=.19):
    """Insulated drying hopper: slide gate and grate magnet, bolted cone, clean-out door, sight glass, level sensors,
    clamped lid and a vacuum loader with a clear receiver (see material_bin for its conveying hose)."""
    steel, skin, dark = mats['steel'], mats['stainless'], mats['steel_dark']
    p = [box(name + ' slide gate', (x, y, z_flange + .025), (.2, .2, .05), dark),
         box(name + ' slide gate blade', (x + .15, y, z_flange + .03), (.14, .10, .006), steel, bevel=.001),
         cylinder(name + ' slide gate knob', (x + .23, y, z_flange + .03), .014, .03, 'X', mats['black'], segments=16),
         box(name + ' magnet drawer', (x, y - .12, z_flange + .025), (.10, .05, .04), steel, bevel=.004),
         cylinder(name + ' magnet knob', (x, y - .155, z_flange + .025), .012, .025, 'Y', mats['black'], segments=16),
         cylinder(name + ' neck', (x, y, z_flange + .09), .06, .08, 'Z', skin),
         cylinder(name + ' cone flange', (x, y, z_flange + .125), .095, .012, 'Z', steel, segments=36),
         cylinder(name + ' cone', (x, y, z_flange + .22), .065, .18, 'Z', skin, radius2=radius, segments=48)]
    for k in range(8):
        a = TAU * k / 8
        p.append(hexagon(name + ' flange bolt', (x + .08 * math.cos(a), y + .08 * math.sin(a), z_flange + .134), .013, .007, 'Z', steel))
    body_h = .5
    zb = z_flange + .31 + body_h / 2
    p.append(cylinder(name + ' insulated body', (x, y, zb), radius, body_h, 'Z', skin, segments=56))
    for dz in (-.235, 0, .235):
        p.append(cylinder(name + ' band', (x, y, zb + dz), radius + .005, .018, 'Z', steel, segments=56))
        p.append(box(name + ' band latch', (x - (radius + .012) * .5, y - (radius + .012) * .866, zb + dz), (.035, .02, .024), dark, bevel=.003))
    fy = y - radius
    p += [box(name + ' sight frame', (x, fy - .003, zb - .06), (.062, .016, .30), steel, bevel=.006, segments=2),
          box(name + ' sight glass', (x, fy - .009, zb - .06), (.036, .008, .26), mats['smoked'], bevel=.002),
          box(name + ' pellets behind glass', (x, fy - .0065, zb - .095), (.034, .006, .19), mats['pellet'], bevel=0),
          box(name + ' temperature display', (x + radius * .62, y - radius * .80, zb + .12), (.07, .03, .05), mats['black'], bevel=.004)]
    for dz in (-.16, .16):
        p.append(cylinder(name + ' level sensor', (x + radius + .025, y, zb + dz), .013, .06, 'X', mats['brass'], segments=14))
        p.append(cable(name + ' sensor lead', [(x + radius + .05, y, zb + dz), (x + radius + .10, y + .04, zb + dz - .05), (x + radius + .05, y + radius * .7, zb - .24)],
                       mats['cable'], .004))
    lid = zb + body_h / 2
    p += [cylinder(name + ' lid', (x, y, lid + .015), radius * 1.05, .03, 'Z', steel, segments=56),
          cylinder(name + ' lid dome', (x, y, lid + .045), radius * .96, .03, 'Z', skin, radius2=radius * .6, segments=56)]
    for k in range(4):
        a = TAU * (k + .5) / 4
        p.append(box(name + ' lid clamp', (x + radius * 1.05 * math.cos(a), y + radius * 1.05 * math.sin(a), lid + .008), (.028, .028, .045), dark, bevel=.004))
    # Vacuum loader: clear receiver below, filter head above
    p += [cylinder(name + ' receiver ring', (x, y, lid + .068), .098, .016, 'Z', steel, segments=32),
          cylinder(name + ' receiver', (x, y, lid + .125), .088, .10, 'Z', mats['smoked'], segments=32),
          cylinder(name + ' receiver ring', (x, y, lid + .180), .098, .014, 'Z', steel, segments=32),
          cylinder(name + ' loader', (x, y, lid + .245), .09, .12, 'Z', skin, segments=32),
          cylinder(name + ' loader cap', (x, y, lid + .322), .098, .036, 'Z', dark, segments=32),
          cylinder(name + ' loader inlet', (x - .11, y + .02, lid + .235), .021, .07, 'X', steel, segments=18),
          cylinder(name + ' vacuum port', (x + .03, y + .11, lid + .32), .018, .05, 'Y', steel, segments=18)]
    p.append(cylinder(name + ' dry air inlet', (x, y + radius + .03, zb - .18), .03, .07, 'Y', steel))
    p.append(cylinder(name + ' air return', (x, y + radius + .03, zb + .2), .03, .07, 'Y', steel))
    p.append(decal('hot', (x - radius * .5, y - radius * .866 - .004, zb + .12), .11, ((.866, -.5, 0), (0, 0, 1))))
    obj = join(p, name)
    if parent is not None:
        obj.parent = parent
    top = lid + .34
    return obj, {'inlet': (x, y + radius + .07, zb - .18), 'return': (x, y + radius + .07, zb + .2),
                 'loader': (x - .145, y + .02, lid + .235)}


def guard_panel(name, x0, x1, z0, z1, y, mats, parent=None, window=True, handle=False,
                frame=.035, depth=.03, label=None):
    """Interlocked guard: painted frame with a polycarbonate window; a door (``handle``) also gets hinges, an interlock
    switch and a warning sign (``label``, default the nip-point sign)."""
    p = []
    for zc, h in ((z0 + frame / 2, frame), (z1 - frame / 2, frame)):
        p.append(box(name + ' rail', ((x0 + x1) / 2, y, zc), (x1 - x0, depth, h), mats['paint'], bevel=.004))
    for xc in (x0 + frame / 2, x1 - frame / 2):
        p.append(box(name + ' stile', (xc, y, (z0 + z1) / 2), (frame, depth, z1 - z0), mats['paint'],
                     bevel=.004))
    side = -1 if y < 0 else 1
    if window:
        p.append(box(name + ' window', ((x0 + x1) / 2, y, (z0 + z1) / 2),
                     (x1 - x0 - frame * 1.6, .006, z1 - z0 - frame * 1.6), mats['glass'], bevel=0))
        for zc, w, h in ((z0 + frame + .003, x1 - x0 - 2 * frame, .008), (z1 - frame - .003, x1 - x0 - 2 * frame, .008)):
            p.append(box(name + ' glazing bead', ((x0 + x1) / 2, y + side * .008, zc), (w, .010, h), mats['rubber'], bevel=0))
        for xc in (x0 + frame + .003, x1 - frame - .003):
            p.append(box(name + ' glazing bead', (xc, y + side * .008, (z0 + z1) / 2), (.008, .010, z1 - z0 - 2 * frame), mats['rubber'], bevel=0))
    else:
        p.append(box(name + ' sheet', ((x0 + x1) / 2, y, (z0 + z1) / 2),
                     (x1 - x0 - frame, .004, z1 - z0 - frame), mats['paint'], bevel=0))
    if handle:
        hx, grip = x0 + frame / 2, min(.16, (z1 - z0) * .3)
        p.append(between(name + ' handle', (hx, y + side * .05, (z0 + z1) / 2 - grip),
                         (hx, y + side * .05, (z0 + z1) / 2 + grip), .010, mats['black']))
        for dz in (-grip, grip):
            p.append(box(name + ' handle post', (hx, y + side * .03, (z0 + z1) / 2 + dz), (.02, .05, .02),
                         mats['black'], bevel=.004))
        for f in (.16, .84):
            zc = z0 + (z1 - z0) * f
            p.append(cylinder(name + ' hinge', (x1 - .006, y + side * depth * .62, zc), .008, .06, 'Z', mats['steel'], segments=12))
        p += [box(name + ' interlock switch', (x0 + frame * 1.9, y + side * depth * .65, z1 - frame * .55), (.07, .024, .028), mats['black'], bevel=.004),
              box(name + ' interlock tongue', (x0 + frame * .7, y + side * depth * .6, z1 - frame * .55), (.03, .012, .020), mats['steel'], bevel=.002)]
        if window and side < 0:
            p.append(decal(label or 'rollers', (x1 - frame - .075, y - .0045, z1 - frame - .05), .12))
    obj = join(p, name)
    if parent is not None:
        obj.parent = parent
    return obj


def stack_light(name, base, mats, parent=None, segments=('lamp_red', 'lamp_amber', 'lamp_green')):
    """Signal tower (IEC 60073 colours: red fault, amber attention, green running)."""
    x, y, z = base
    p = [cylinder(name + ' base', (x, y, z + .015), .035, .03, 'Z', mats['black'], radius2=.026),
         cylinder(name + ' pole', (x, y, z + .1), .012, .14, 'Z', mats['steel'])]
    zc = z + .19
    for key in segments:
        p.append(cylinder(name + ' ' + key, (x, y, zc), .03, .055, 'Z', mats[key], segments=24))
        p.append(cylinder(name + ' divider', (x, y, zc + .03), .0315, .007, 'Z', mats['black'], segments=24))
        zc += .062
    p.append(cylinder(name + ' cap', (x, y, zc), .031, .02, 'Z', mats['black'], segments=24, radius2=.024))
    obj = join(p, name)
    if parent is not None:
        obj.parent = parent
    return obj


def hmi_pedestal(name, foot, screen_center, mats, parent=None, width=.5, height=.38, tilt=.18):
    """Operator controller on a floor column: bolted foot, cable riser, tilting enclosure with a 16:10 touch display
    (drawn live by the web player), illuminated push buttons, selector and emergency stop."""
    fx, fy, fz = foot
    sx, sy, sz = screen_center
    neck = sz - height / 2 - .06
    p = [box(name + ' foot plate', (fx, fy, fz + .008), (.34, .34, .016), mats['paint_dark'], bevel=.004),
         box(name + ' column', (fx, fy, (fz + .016 + neck) / 2), (.10, .08, neck - fz - .016), mats['paint'], bevel=.010, segments=2),
         box(name + ' column door', (fx, fy - .041, fz + .55), (.07, .004, .34), mats['paint_mid'], bevel=.001),
         cylinder(name + ' swivel', (fx, fy, neck + .012), .055, .045, 'Z', mats['steel_dark']),
         cable(name + ' cable', [(fx + .03, fy + .045, neck - .05), (fx + .05, fy + .14, neck - .30), (fx + .02, fy + .09, fz + .45), (fx, fy + .12, fz + .03), (fx, fy + .40, fz + .012)],
               mats['rubber'], .010)]
    for dx in (-.13, .13):
        for dy in (-.13, .13):
            p.append(hexagon(name + ' anchor bolt', (fx + dx, fy + dy, fz + .022), .022, .012, 'Z', mats['steel']))
            p.append(plate(name + ' foot gusset', [(fx + dx * .38, fy + dy * .30, fz + .016), (fx + dx * .85, fy + dy * .72, fz + .016), (fx + dx * .38, fy + dy * .30, fz + .11)],
                           .006, mats['paint_dark']))
    front, display = sy - .056, (width - .04, (width - .04) / 1.6)
    zd = sz + (height + .16) / 2 - .035 - display[1] / 2
    head = [box(name + ' enclosure', (sx, sy, sz), (width + .06, .11, height + .16), mats['paint'], bevel=.016, segments=3),
            box(name + ' rear housing', (sx, sy + .07, sz - .02), (width * .7, .06, height * .8), mats['paint_dark'], bevel=.012, segments=2),
            box(name + ' bezel', (sx, front, zd), (display[0] + .035, .010, display[1] + .035), mats['black'], bevel=.004),
            box(name + ' display glass', (sx, front - .005, zd), (display[0], .004, display[1]), mats['screen'], bevel=0),
            picture(name + ' display', (sx, front - .007, zd), display[0], display[1], '-Y', image_material('Display / HMI live', 'hmi-still.webp', 1.1))]
    zk = sz - (height + .16) / 2 + .055
    for i, key in enumerate(('lamp_green', 'black', 'paint', 'lamp_amber', 'black')):
        kx = sx - width / 2 + .045 + i * .062
        head += [cylinder(name + ' button ring', (kx, front - .004, zk), .016, .012, 'Y', mats['steel'], segments=20),
                 cylinder(name + ' button', (kx, front - .012, zk), .0115, .010, 'Y', mats[key], segments=20)]
    head += [box(name + ' selector', (sx - width / 2 + .045 + 5 * .062, front - .010, zk), (.007, .018, .028), mats['black'], bevel=.002),
             cylinder(name + ' selector ring', (sx - width / 2 + .045 + 5 * .062, front - .003, zk), .016, .010, 'Y', mats['steel'], segments=20)]
    ex = sx + width / 2 - .015
    head += [box(name + ' e-stop plate', (ex, front - .001, zk), (.062, .006, .062), mats['estop_base'], bevel=.002),
             cylinder(name + ' e-stop collar', (ex, front - .010, zk), .015, .018, 'Y', mats['black']),
             cylinder(name + ' e-stop', (ex, front - .025, zk), .021, .016, 'Y', mats['estop'], radius2=.018)]
    head = join(head, name + ' head')
    pivot = empty(name + ' tilt', (sx, sy, sz), parent)
    reparent(head, pivot)
    pivot.rotation_euler.x = -tilt
    base = join(p, name + ' stand')
    if parent is not None:
        base.parent = parent
    return base, head


def cabinet(name, lo, hi, mats, parent=None, doors=2):
    """Electrical cabinet with its doors toward the line (-Y): plinth, gutter roof, hinged doors with swing handles,
    filter fan, main switch, pilot lamps, signs, side cooling unit and cable entry on the roof."""
    lo, hi = Vector(lo), Vector(hi)
    w, y = hi.x - lo.x, lo.y
    p = [span_box(name + ' plinth', (lo.x + .01, lo.y + .02, lo.z), (hi.x - .01, hi.y - .02, lo.z + .10), mats['paint_dark'], bevel=.004),
         span_box(name, (lo.x, lo.y + .018, lo.z + .10), (hi.x, hi.y, hi.z - .02), mats['paint'], bevel=.006),
         span_box(name + ' roof', (lo.x - .012, lo.y - .012, hi.z - .02), (hi.x + .012, hi.y + .012, hi.z), mats['paint'], bevel=.006)]
    z0, z1 = lo.z + .115, hi.z - .035
    width = w / doors
    for i in range(doors):
        a, b = lo.x + i * width + .005, lo.x + (i + 1) * width - .005
        hinge = a if i % 2 == 0 else b
        lock = b - .045 if i % 2 == 0 else a + .045
        p.append(span_box(name + ' door', (a, y, z0), (b, y + .018, z1), mats['paint'], bevel=.006))
        for f in (.12, .5, .88):
            p.append(cylinder(name + ' hinge', (hinge, y - .002, z0 + (z1 - z0) * f), .008, .07, 'Z', mats['steel_dark'], segments=12))
        zc = z0 + (z1 - z0) * .52
        p += [box(name + ' handle plate', (lock, y - .004, zc), (.032, .010, .19), mats['black'], bevel=.004),
              box(name + ' handle', (lock, y - .016, zc + .02), (.020, .016, .13), mats['steel_dark'], bevel=.005, segments=2),
              cylinder(name + ' lock', (lock, y - .011, zc - .07), .009, .008, 'Y', mats['steel'], segments=14)]
        cx = (a + b) / 2
        if z1 - z0 > .8:
            for z in ([z0 + .17] if i else [z0 + .17, z1 - .60]):          # filter fan below, outlet filter above
                p += [box(name + ' filter', (cx, y - .006, z), (.17, .014, .17), mats['paint_mid'], bevel=.004)]
                p += [box(name + ' filter slot', (cx, y - .014, z - .06 + .02 * k), (.13, .003, .008), mats['black'], bevel=0) for k in range(7)]
    first, second = lo.x + width * .5, lo.x + width * 1.5 if doors > 1 else lo.x + width * .5
    top = z1 - .15
    p += [decal('electric', (first, y, top), .16), cylinder(name + ' main switch', (second, y - .004, top + .02), .034, .010, 'Y', mats['estop_base'], segments=28),
          box(name + ' main switch knob', (second, y - .018, top + .02), (.016, .024, .052), mats['estop'], bevel=.003)]
    for k, key in enumerate(('lamp_green', 'lamp_amber', 'lamp_red')):
        p += [cylinder(name + ' pilot ring', (second - .06 + .06 * k, y - .004, top - .09), .014, .010, 'Y', mats['steel'], segments=18),
              cylinder(name + ' pilot', (second - .06 + .06 * k, y - .010, top - .09), .010, .010, 'Y', mats[key], segments=18)]
    if hi.z - lo.z > 1.5:                                                   # cooling unit on the end wall, cable entry on top
        z = lo.z + 1.15
        p += [span_box(name + ' cooling unit', (hi.x, lo.y + .06, z), (hi.x + .13, hi.y - .06, z + .62), mats['paint_mid'], bevel=.010)]
        p += [box(name + ' cooling slot', (hi.x + .131, (lo.y + hi.y) / 2, z + .10 + .024 * k), (.004, (hi.y - lo.y) * .5, .009), mats['black'], bevel=0) for k in range(9)]
        p += [span_box(name + ' cable entry', (hi.x - .34, lo.y + .12, hi.z), (hi.x - .10, hi.y - .08, hi.z + .06), mats['paint_dark'], bevel=.004)]
    obj = join(p, name)
    if parent is not None:
        obj.parent = parent
    return obj


def leveling_mount(name, center, mats, r=.06):
    x, y, z = center
    return join([cylinder(name + ' pad', (x, y, z + .010), r, .02, 'Z', mats['rubber'], segments=28),
                 cylinder(name + ' cup', (x, y, z + .034), r * .92, .028, 'Z', mats['steel_dark'], segments=28, radius2=r * .55),
                 cylinder(name + ' stud', (x, y, z + .09), r * .23, .09, 'Z', mats['steel'], segments=16),
                 hexagon(name + ' nut', (x, y, z + .062), r * .62, .018, 'Z', mats['steel']),
                 hexagon(name + ' lock nut', (x, y, z + .100), r * .62, .014, 'Z', mats['steel'])], name)


def louvre_panel(name, x0, x1, z0, z1, y, mats, slots=9, mat='paint_mid', pitch=.62, side=None):
    """Removable base covers on the machine side at ``y``: folded sheets with shadow gaps, a pressed louvre field and
    quarter-turn fasteners. Long bases are divided into panels of about ``pitch``; ``side`` -1 faces the operator (-Y)."""
    side = side or (-1 if y < 0 else 1)
    count = max(1, round((x1 - x0) / pitch))
    wide, tall = (x1 - x0) / count, z1 - z0
    p = [box(name, ((x0 + x1) / 2, y - side * .004, (z0 + z1) / 2), (x1 - x0, .004, tall), mats['black'], bevel=0)]
    step = min(.024, tall * .55 / slots)
    for k in range(count):
        a, b = x0 + wide * k + .005, x0 + wide * (k + 1) - .005
        cx = (a + b) / 2
        p.append(span_box(name + ' cover', (a, min(y, y + side * .014), z0 + .005), (b, max(y, y + side * .014), z1 - .005), mats[mat], bevel=.005))
        for i in range(slots):
            z = z1 - tall * .16 - step * i
            p.append(box(name + ' louvre gap', (cx, y + side * .0145, z - step * .22), ((b - a) * .5, .002, step * .36), mats['black'], bevel=0))
            lip = box(name + ' louvre', (0, 0, 0), ((b - a) * .5, .010, .0025), mats[mat], bevel=0)
            lip.rotation_euler.x, lip.location = side * .6, (cx, y + side * .018, z + step * .10)
            p.append(lip)
        for dx in (.035, b - a - .035):
            for dz in (.04, tall - .04):
                p += [cylinder(name + ' fastener', (a + dx, y + side * .0155, z0 + dz), .010, .004, 'Y', mats['steel'], segments=16),
                      box(name + ' fastener slot', (a + dx, y + side * .0178, z0 + dz), (.013, .001, .0025), mats['black'], bevel=0)]
    return join(p, name)


def floor(name, x0, x1, y0, y1, mats, margin=.25, line=.05):
    """Yellow keep-clear line painted on the hall floor around the machine footprint."""
    lx0, lx1, ly0, ly1 = x0 - margin, x1 + margin, y0 - margin, y1 + margin
    return join([box(name + ' line', (cx, cy, .0005), (sx, sy, .001), mats['floor_line'], bevel=0) for cx, cy, sx, sy in (
        ((lx0 + lx1) / 2, ly0, lx1 - lx0 + line, line), ((lx0 + lx1) / 2, ly1, lx1 - lx0 + line, line),
        (lx0, (ly0 + ly1) / 2, line, ly1 - ly0 - line), (lx1, (ly0 + ly1) / 2, line, ly1 - ly0 - line))], name)


def gearbox(name, lo, hi, axis_z, mats):
    """Cast helical gearbox with a split line at the shaft axis: flanged and bolted halves, ribs, foot flange, breather,
    lifting eyes, oil level glass, drain, cooling lines and rating plate. Returns a list of parts."""
    lo, hi = Vector(lo), Vector(hi)
    x, y = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
    w, d = hi.x - lo.x, hi.y - lo.y
    body, steel = mats['paint'], mats['steel']
    p = [span_box(name + ' lower half', (lo.x + .015, lo.y + .015, lo.z), (hi.x - .015, hi.y - .015, axis_z), body, bevel=.014),
         box(name + ' upper half', (x, y, (axis_z + hi.z) / 2), (w - .03, d - .03, hi.z - axis_z), body, bevel=.026, segments=3),
         box(name + ' split flange', (x, y, axis_z), (w + .006, d + .006, .032), body, bevel=.004),
         box(name + ' split line', (x, y, axis_z), (w + .008, d + .008, .0018), mats['black'], bevel=0),
         box(name + ' foot flange', (x, y, lo.z + .013), (w + .05, d + .06, .026), body, bevel=.005)]
    for side, wall in ((-1, lo.y), (1, hi.y)):
        for k in range(5):
            bx = lo.x + .03 + (w - .06) * k / 4
            p += [hexagon(name + ' flange bolt', (bx, wall - side * .004, axis_z + .021), .018, .011, 'Z', steel),
                  box(name + ' rib', (bx, wall - side * .010, (lo.z + axis_z) / 2), (.012, .022, axis_z - lo.z - .05), body, bevel=.003)]
        for bx in (lo.x + .02, hi.x - .02):
            p.append(hexagon(name + ' anchor bolt', (bx, wall + side * .014, lo.z + .032), .024, .014, 'Z', steel))
    zc = (lo.z + axis_z) / 2
    p += [cylinder(name + ' breather', (x - w * .22, y, hi.z + .02), .016, .04, 'Z', mats['brass'], segments=16),
          cylinder(name + ' breather cap', (x - w * .22, y, hi.z + .046), .022, .016, 'Z', steel, segments=16),
          torus(name + ' lifting eye', (x + w * .28, y - d * .28, hi.z + .022), .020, .006, 'X', steel),
          torus(name + ' lifting eye', (x + w * .28, y + d * .28, hi.z + .022), .020, .006, 'X', steel),
          cylinder(name + ' oil level ring', (x - w * .27, lo.y + .010, zc - .02), .024, .016, 'Y', mats['brass'], segments=24),
          cylinder(name + ' oil level glass', (x - w * .27, lo.y + .002, zc - .02), .016, .006, 'Y', mats['smoked'], segments=20),
          hexagon(name + ' drain plug', (x + w * .36, lo.y + .006, lo.z + .06), .026, .016, 'Y', mats['brass'])]
    return p


def belt_cover(name, a, b, ra, rb, y, depth, mat):
    """Closed guard over a belt drive between two pulleys at ``a`` and ``b`` (x, z), ``depth`` along Y from ``y``."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    heading, spread = math.degrees(math.atan2(dz, dx)), math.degrees(math.acos((ra - rb) / math.hypot(dx, dz)))
    outline = arc_xz(*a, ra, heading + spread, heading + 360 - spread, 12, y + depth / 2)
    return plate(name, outline + arc_xz(*b, rb, heading - spread, heading + spread, 12, y + depth / 2), depth, mat)


def cross_motor(name, x, y, z, radius, length, mats):
    """Motor lying across the line behind the machine: output flange face at ``y``, facing the operator (-Y)."""
    unit = motor(name, (0, 0, 0), radius, length, 1, mats)
    unit.rotation_euler.z, unit.location = -math.pi / 2, (x, y + length / 2 + .02, z)
    return unit


def button_box(name, x, y, z, mats, keys=('lamp_green', 'black', 'estop')):
    """Push-button box facing the operator, its front at ``y``: one button per material key, from the top down."""
    height = .05 + .045 * len(keys)
    parts = [box(name, (x, y + .03, z), (.08, .06, height), mats['paint'], bevel=.006)]
    for k, key in enumerate(keys):
        at = z + height / 2 - .045 - .045 * k
        if key == 'estop':
            parts.append(box(name + ' e-stop plate', (x, y - .001, at), (.048, .004, .042), mats['estop_base'], bevel=.001))
        parts += [cylinder(name + ' button ring', (x, y - .003, at), .014, .008, 'Y', mats['steel'], segments=18),
                  cylinder(name + ' button', (x, y - .010, at), .016 if key == 'estop' else .010, .010, 'Y', mats[key], segments=18)]
    return parts


def radial_blower(name, x, y, z, mats, r=.05):
    """Barrel-zone cooling blower: volute with its axis along Y, operator-side motor and a square outlet upwards."""
    return [cylinder(name + ' volute', (x, y, z), r, r * .9, 'Y', mats['paint_mid'], segments=28),
            cylinder(name + ' volute rim', (x, y - r * .45, z), r * 1.05, .006, 'Y', mats['steel'], segments=28),
            box(name + ' outlet', (x + r * .5, y, z + r * .7), (r * .9, r * .86, r * 1.1), mats['paint_mid'], bevel=.004),
            cylinder(name + ' motor', (x, y - r * .95, z), r * .58, r * 1.05, 'Y', mats['black'], segments=22),
            cylinder(name + ' motor cap', (x, y - r * 1.5, z), r * .60, r * .14, 'Y', mats['steel_dark'], segments=22, radius2=r * .5)]


def machine_base(name, x0, x1, y0, y1, top, mats, skirt=.10):
    """Closed machine frame under a drive or barrel: anthracite carcass on levelling mounts, a bed plate with a drip
    edge, and removable covers on both long sides. Returns a list of parts."""
    z0, z1 = skirt, top - .035
    p = [span_box(name + ' carcass', (x0 + .02, y0 + .012, z0), (x1 - .02, y1 - .012, z1), mats['paint_dark'], bevel=.006),
         span_box(name + ' bed plate', (x0, y0 - .012, z1), (x1, y1 + .012, top), mats['paint_dark'], bevel=.006),
         louvre_panel(name + ' covers', x0 + .04, x1 - .04, z0 + .035, z1 - .025, y0 + .008, mats, side=-1),
         louvre_panel(name + ' rear covers', x0 + .04, x1 - .04, z0 + .035, z1 - .025, y1 - .008, mats, side=1)]
    count = max(2, round((x1 - x0) / .95) + 1)
    for i in range(count):
        for y in (y0 + .06, y1 - .06):
            p.append(leveling_mount(name + ' mount', (x0 + .10 + (x1 - x0 - .20) * i / (count - 1), y, 0), mats, r=.05))
    return p


def dryer(name, x, y, mats, ports):
    """Desiccant dryer cart feeding the hopper: cabinet with display and castors, twin towers and insulated hoses to the
    hopper's ``ports`` (dry air inlet and return)."""
    w, d, h = .55, .62, 1.05
    front = y - d / 2
    p = [span_box(name, (x - w / 2, y - d / 2, .14), (x + w / 2, y + d / 2, h), mats['paint'], bevel=.012),
         span_box(name + ' chassis', (x - w / 2 - .01, y - d / 2 - .01, .10), (x + w / 2 + .01, y + d / 2 + .01, .15), mats['paint_dark'], bevel=.004),
         louvre_panel(name + ' cover', x - w / 2 + .03, x + w / 2 - .03, .19, .66, front, mats, slots=10, side=-1),
         box(name + ' controller', (x - .10, front - .006, .84), (.20, .018, .13), mats['black'], bevel=.005),
         box(name + ' controller screen', (x - .10, front - .016, .855), (.13, .003, .06), mats['screen'], bevel=0),
         cylinder(name + ' switch', (x + .14, front - .008, .84), .020, .016, 'Y', mats['estop'], segments=20),
         decal('hot', (x + .13, front, .73), .13)]
    for dx in (-w / 2 + .06, w / 2 - .06):
        for dy in (-d / 2 + .06, d / 2 - .06):
            p += [cylinder(name + ' castor', (x + dx, y + dy, .045), .045, .03, 'Y', mats['rubber'], segments=20),
                  box(name + ' castor fork', (x + dx, y + dy, .085), (.05, .05, .03), mats['steel'], bevel=.003)]
    for dx, z in ((-.13, h), (.13, h)):
        p += [cylinder(name + ' desiccant tower', (x + dx, y + .10, z + .16), .095, .32, 'Z', mats['stainless'], segments=28),
              cylinder(name + ' tower cap', (x + dx, y + .10, z + .335), .07, .03, 'Z', mats['steel'], segments=28)]
    supply, back = Vector(ports['inlet']), Vector(ports['return'])
    for tag, port, dx in (('dry air', supply, -.13), ('return air', back, .13)):
        start = Vector((x + dx, y - .16, h))
        p.append(cylinder(name + ' ' + tag + ' spigot', start + Vector((0, 0, .03)), .034, .06, 'Z', mats['steel'], segments=20))
        out = port + Vector((0, .16, 0))
        p.append(tube_path(name + ' ' + tag + ' hose', [start + Vector((0, 0, .05)), start + Vector((0, 0, .30)), start.lerp(out, .55) + Vector((0, 0, .32)), out, port],
                           .036, mats['rubber'], resolution=8))
    return join(p, name)


def vacuum_pump(name, x, y, mats, z=0.0):
    """Liquid-ring vacuum pump set on a base plate (about 0.46 x 0.26 x 0.42 m): motor, pump head, separator and gauge."""
    base = z + .05
    p = [box(name + ' base plate', (x, y, z + .035), (.48, .26, .03), mats['paint_dark'], bevel=.005),
         motor(name + ' motor', (x - .11, y, base + .10), .072, .20, 1, mats),
         cylinder(name + ' head', (x + .055, y, base + .10), .095, .09, 'X', mats['cast'], segments=36),
         cylinder(name + ' head cover', (x + .107, y, base + .10), .080, .016, 'X', mats['cast'], segments=36),
         cylinder(name + ' separator', (x + .175, y, base + .16), .050, .26, 'Z', mats['stainless'], segments=24),
         cylinder(name + ' separator cap', (x + .175, y, base + .297), .044, .016, 'Z', mats['steel'], segments=24, radius2=.02),
         cylinder(name + ' suction port', (x + .055, y, base + .215), .020, .07, 'Z', mats['steel'], segments=18),
         cylinder(name + ' suction flange', (x + .055, y, base + .250), .034, .012, 'Z', mats['steel'], segments=24),
         cylinder(name + ' gauge', (x + .175, y - .060, base + .20), .030, .018, 'Y', mats['black'], segments=26),
         decal('gauge_bar', (x + .175, y - .0695, base + .20), .054)]
    for dx in (-.20, .20):
        for dy in (-.10, .10):
            p.append(cylinder(name + ' mount', (x + dx, y + dy, z + .010), .024, .02, 'Z', mats['rubber'], segments=16))
    for k in range(6):
        a = TAU * k / 6
        p.append(hexagon(name + ' head bolt', (x + .117, y + .066 * math.cos(a), base + .10 + .066 * math.sin(a)), .013, .008, 'X', mats['steel']))
    return join(p, name)


def water_unit(name, x, y, mats, size=(.55, .50, .80)):
    """Temperature-control or chilled-water unit on castors, controls toward the line (-Y). Hoses start at the two
    fittings on its roof: returns (object, supply point, return point)."""
    w, d, h = size
    front = y - d / 2
    p = [span_box(name, (x - w / 2, front, .13), (x + w / 2, y + d / 2, h), mats['paint'], bevel=.012),
         span_box(name + ' chassis', (x - w / 2 - .008, front - .008, .09), (x + w / 2 + .008, y + d / 2 + .008, .14), mats['paint_dark'], bevel=.004),
         louvre_panel(name + ' cover', x - w / 2 + .03, x + w / 2 - .03, .17, h - .27, front, mats, slots=9, side=-1),
         box(name + ' controller', (x - w * .16, front - .006, h - .13), (w * .42, .018, .13), mats['black'], bevel=.005),
         box(name + ' controller screen', (x - w * .16, front - .016, h - .115), (w * .30, .003, .055), mats['screen'], bevel=0),
         cylinder(name + ' gauge', (x + w * .26, front - .008, h - .13), .038, .018, 'Y', mats['black'], segments=28),
         decal('gauge_bar', (x + w * .26, front - .0175, h - .13), .068)]
    for dx in (-w / 2 + .06, w / 2 - .06):
        for dy in (-d / 2 + .06, d / 2 - .06):
            p += [cylinder(name + ' castor', (x + dx, y + dy, .042), .042, .028, 'Y', mats['rubber'], segments=20),
                  box(name + ' castor fork', (x + dx, y + dy, .080), (.045, .045, .03), mats['steel'], bevel=.003)]
    points = []
    for tag, dx in (('supply', -w * .22), ('return', w * .22)):
        c = Vector((x + dx, y + d * .18, h))
        p += [cylinder(name + ' fitting', c + Vector((0, 0, .025)), .017, .05, 'Z', mats['brass'], segments=16),
              hexagon(name + ' fitting nut', c + Vector((0, 0, .012)), .046, .022, 'Z', mats['brass'])]
        points.append(c + Vector((0, 0, .05)))
    return join(p, name), points[0], points[1]


def material_bin(name, x, y, mats, loader):
    """Open raw-material bin on castors with pellets and the suction lance and hose of the hopper loader. Returns
    (bin, hose): the hose is separate because it follows a hopper that moves."""
    w, h, t = .44, .72, .012
    p = [box(name + ' floor', (x, y, .15), (w, w, .02), mats['paint_mid'], bevel=.003), box(name + ' pellets', (x, y, h - .13), (w - 2 * t, w - 2 * t, .02), mats['pellet'], bevel=0)]
    for dx, dy, sx, sy in ((0, -1, w, t), (0, 1, w, t), (-1, 0, t, w), (1, 0, t, w)):
        p.append(box(name + ' wall', (x + dx * (w - t) / 2, y + dy * (w - t) / 2, (h + .14) / 2), (sx, sy, h - .14), mats['paint_mid'], bevel=.002))
        p.append(box(name + ' rim', (x + dx * w / 2, y + dy * w / 2, h), (sx + (.03 if dy else .006), sy + (.03 if dx else .006), .02), mats['paint_dark'], bevel=.004))
    for dx in (-.16, .16):
        for dy in (-.16, .16):
            p += [cylinder(name + ' castor', (x + dx, y + dy, .045), .045, .03, 'Y', mats['rubber'], segments=18),
                  box(name + ' castor fork', (x + dx, y + dy, .105), (.05, .05, .07), mats['steel'], bevel=.003)]
    start, top = Vector(loader), Vector((x + .05, y, h + .16))
    line = [tube_path(name + ' conveying hose', [start, start + Vector((-.14, .02, .02)), Vector((x + .02, y - .04, start.z - .32)), top + Vector((0, 0, .25)), top],
                      .021, mats['smoked'], resolution=8),
            between(name + ' suction lance', top + Vector((0, 0, .02)), top - Vector((0, 0, .38)), .018, mats['stainless'], segments=16),
            between(name + ' lance collar', top + Vector((0, 0, .05)), top - Vector((0, 0, .02)), .026, mats['black'], segments=16)]
    return join(p, name), join(line, name + ' hose')


def plant_services(name, x0, x1, y, mats, height=2.35, drops=()):
    """Pipe rack behind the line: posts with brackets, chilled-water supply and return, compressed air, a cable ladder
    and, at each x in ``drops``, valved droppers with a service manifold."""
    p, count = [], max(2, round((x1 - x0) / 2.6) + 1)
    for i in range(count):
        x = x0 + .15 + (x1 - x0 - .30) * i / (count - 1)
        p += [box(name + ' post', (x, y, height / 2), (.07, .07, height), mats['paint_mid'], bevel=.004),
              box(name + ' post foot', (x, y, .008), (.20, .20, .016), mats['paint_mid'], bevel=.003),
              box(name + ' bracket', (x, y - .06, height - .12), (.05, .46, .05), mats['paint_mid'], bevel=.003),
              box(name + ' bracket', (x, y - .06, height - .40), (.05, .40, .05), mats['paint_mid'], bevel=.003)]
        p += [hexagon(name + ' post anchor', (x + dx, y + dy, .022), .02, .012, 'Z', mats['steel']) for dx in (-.075, .075) for dy in (-.075, .075)]
    pipes = [('hose_blue', -.20, .034, 'supply'), ('hose_red', -.10, .034, 'return'), ('stainless', .02, .022, 'air')]
    zp = height - .375
    for key, dy, r, tag in pipes:
        p.append(between(name + ' ' + tag, (x0, y + dy, zp + r), (x1, y + dy, zp + r), r, mats[key], segments=18))
    for dy in (-.26, .12):                                                  # cable ladder
        p.append(box(name + ' ladder rail', ((x0 + x1) / 2, y + dy, height - .06), (x1 - x0, .014, .07), mats['stainless'], bevel=0))
    for k in range(int((x1 - x0) / .30)):
        p.append(box(name + ' ladder rung', (x0 + .15 + .30 * k, y - .07, height - .085), (.03, .36, .012), mats['stainless'], bevel=0))
    for k, r in enumerate((.014, .010, .016, .009, .012, .015)):
        p.append(between(name + ' tray cable', (x0 + .02, y - .20 + .045 * k, height - .078 + r), (x1 - .02, y - .20 + .045 * k, height - .078 + r), r,
                         mats['rubber' if k % 2 else 'cable'], segments=8))
    for x in drops:
        for i, (key, dy, r, tag) in enumerate(pipes):
            px, small, under = x + (i - 1) * .13, r * .55, zp - .09           # the branch passes below the other mains
            p += pipe_run(name + ' dropper', [(px, y + dy, zp + r), (px, y + dy, under), (px, y - .30, under), (px, y - .30, .72)], small, mats[key], mats)
            p.append(between(name + ' dropper clamp', (px, y - .30, 1.348), (px, y - .30, 1.372), small * 1.22, mats['steel'], segments=14))
            p += ball_valve(name + ' valve', (px, y - .30, 1.05), small, 'Z', mats, 'estop_base' if tag == 'air' else 'hose_red')
        p += [box(name + ' manifold', (x, y - .30, .68), (.42, .07, .09), mats['steel'], bevel=.006), box(name + ' manifold post', (x, y - .27, .32), (.05, .05, .64), mats['paint_mid']),
              decal('supply', (x - .13, y - .336, .69), .10), decal('return', (x, y - .336, .665), .10), decal('air', (x + .13, y - .336, .69), .10)]
        for k in range(3):
            p.append(cylinder(name + ' manifold outlet', (x - .13 + .13 * k, y - .35, .65), .012, .04, 'Y', mats['brass'], segments=12))
    return join(p, name)


def single_flight_screw(name, x_tip, D, length, zones=(.5, .25, .25), h_feed=.15, h_meter=.06,
                        pitch=None, land=.1, center=(0, 0), mat=None, parent=None, samples_per_turn=36):
    """Three-zone injection/extrusion screw with a helical flight.

    The screw extends from ``x_tip`` toward -X. ``h_feed``/``h_meter`` are channel
    depths as fractions of D; their ratio approximates the compression ratio.
    """
    pitch = pitch or D
    y0, z0 = center
    feed, comp, _ = zones
    x_end = x_tip - length

    def root_r(x):
        f = (x_tip - x) / length  # 0 at tip, 1 at rear
        depth_feed, depth_meter = h_feed * D, h_meter * D
        if f > 1 - feed:
            depth = depth_feed
        elif f > 1 - feed - comp:
            t = (f - (1 - feed - comp)) / comp
            depth = depth_meter + (depth_feed - depth_meter) * t
        else:
            depth = depth_meter
        return D / 2 - depth

    bm = bmesh.new()
    rings, xs = [], [x_end + length * i / 60 for i in range(61)]
    for x in xs:
        r = root_r(x)
        rings.append([bm.verts.new((x, y0 + r * math.cos(a), z0 + r * math.sin(a)))
                      for a in [TAU * i / 32 for i in range(32)]])
    for a_ring, b_ring in zip(rings, rings[1:]):
        for i in range(32):
            j = (i + 1) % 32
            f = bm.faces.new((a_ring[i], a_ring[j], b_ring[j], b_ring[i]))
            f.smooth = True
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    turns = length / pitch
    samples = max(16, int(turns * samples_per_turn))
    width = land * D
    prev = None
    for i in range(samples + 1):
        x = x_end + length * i / samples
        a = TAU * turns * i / samples
        r0, r1 = root_r(x) - .001, D / 2 - .0008
        quad = [bm.verts.new((x + dx, y0 + r * math.cos(a), z0 + r * math.sin(a)))
                for dx, r in ((-width / 2, r0), (-width / 2, r1), (width / 2, r1), (width / 2, r0))]
        if prev:
            for k in range(4):
                face = bm.faces.new((prev[k], prev[(k + 1) % 4], quad[(k + 1) % 4], quad[k]))
                face.smooth = k == 1
        prev = quad
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return _finish(name, bm, mat, parent)


# --------------------------------------------------------------- mesh helpers / motion

def subtract(obj, cutters):
    """Boolean-difference each cutter from ``obj`` and delete the cutters."""
    for cutter in cutters:
        mod = obj.modifiers.new('Cut', 'BOOLEAN')
        mod.operation, mod.object, mod.solver = 'DIFFERENCE', cutter, 'EXACT'
        mod.material_mode = 'TRANSFER'
        with bpy.context.temp_override(object=obj, active_object=obj):
            bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cutter, do_unlink=True)
    return obj


def prism(name, outline, x0, x1, mat):
    """Extrude a closed (y, z) outline along X from x0 to x1."""
    bm = bmesh.new()
    a = [bm.verts.new((x0, y, z)) for y, z in outline]
    b = [bm.verts.new((x1, y, z)) for y, z in outline]
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(list(reversed(a)))
    bm.faces.new(b)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return _finish(name, bm, mat)


def spin(owner, group, turns, frames, sign=-1):
    """Key a seamless rotation about the owner's local X axis: ``turns`` per loop of ``frames``."""
    owner['motion_group'] = group
    for frame in range(frames + 1):
        owner.rotation_euler.x = sign * TAU * turns * frame / frames
        owner.keyframe_insert('rotation_euler', index=0, frame=frame)


def catmull(points, samples=8):
    """Dense smooth path through control points (shared by meshes and the markers that ride them)."""
    pts = [Vector(p) for p in points]
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for s in range(samples):
            t = s / samples
            out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                             + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1])
    return out


def point_at(path, s):
    """Point at arc length ``s`` along a polyline."""
    for a, b in zip(path, path[1:]):
        length = (b - a).length
        if s <= length:
            return a.lerp(b, s / max(length, 1e-9))
        s -= length
    return path[-1].copy()


def path_length(path):
    return sum((b - a).length for a, b in zip(path, path[1:]))


def ride(name, path, count, spacing, travel, mat, radius, frames, shape='sphere', group='flow'):
    """Flow markers on a path, seamless over a loop of ``frames``.

    Marker i sits at (i * spacing + travel * frame / frames) mod (count * spacing); a marker past the path end
    is hidden, so markers can move at a physical speed that is not a whole number of path lengths per loop.
    Equal markers share one mesh, which keeps the GLB small.
    """
    length, wrap = path_length(path), count * spacing
    key = 'Marker %s %s %.5f' % (shape, mat.name, radius)
    mesh = bpy.data.meshes.get(key)
    for i in range(count):
        if mesh is None:
            if shape == 'sphere':
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=radius)
            else:
                bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=radius, depth=radius * 2)
            obj = bpy.context.object
            mesh = obj.data
            mesh.name = key
            mesh.materials.append(mat)
        else:
            obj = link(bpy.data.objects.new(name, mesh))
        obj.name = '%s%02d' % (name, i)
        if shape != 'sphere':
            obj.rotation_euler = (math.pi / 2, 0, 0)
        obj['motion_group'] = group
        for frame in range(frames + 1):
            s = (i * spacing + travel * frame / frames) % wrap
            obj.location = point_at(path, min(s, length))
            obj.scale = (1, 1, 1) if s <= length else (.001, .001, .001)
            obj.keyframe_insert('location', frame=frame)
            obj.keyframe_insert('scale', frame=frame)


def single_screw_extruder(name, D, ld, die_x, axis_z, mats, frames, turns, zones=5, frame_top=None):
    """Brand-neutral single-screw extruder ending at ``die_x`` (barrel front flange), axis at ``axis_z``.

    Inline motor, gearbox with thrust housing, water-cooled feed throat with hopper, ``ld``*D barrel with
    ``zones`` band heaters and cooling blowers, an operator-side (front-top) cutaway and a three-zone screw
    that turns ``turns`` times per loop (negative about +X, conveying toward the die). Proportions follow
    Pack B (D45 30D: motor 450, gearbox 350, shaft height 1000); they are teaching values, not a drawing.
    Returns anchor points for the line builder.
    """
    L = ld * D
    r_out = 1.1 * D
    x_barrel = die_x - L
    x_throat = x_barrel - 3 * D
    x_gear = x_throat - .35
    x_motor = x_gear - .47
    frame_top = frame_top or axis_z - r_out - .16
    cut = (math.pi, math.pi * 2.5)            # keeps everything except the front-top quadrant
    duct_y, duct_z = r_out + .13, axis_z - .02         # wiring raceway behind the barrel
    parts = machine_base(name + ' base', x_motor - .12, die_x + .03, -.31, .31, frame_top, mats)
    parts.append(motor(name + ' motor', (x_motor + .2, 0, axis_z - .02), .16, .40, 1, mats, feet=True))
    parts.append(box(name + ' motor base', (x_motor + .2, 0, (frame_top + axis_z - .204) / 2),
                     (.40, .36, axis_z - .204 - frame_top), mats['paint_dark'], bevel=.004))
    parts.append(ring(name + ' coupling guard', x_gear - .07, x_gear + .004, .066, .074, (0, axis_z - .02), mats['warning'], segments=28))
    parts += [box(name + ' coupling guard slot', (x_gear - .033, .075 * math.cos(t), axis_z - .02 + .075 * math.sin(t)), (.040, .006, .006), mats['black'], bevel=0)
              for t in [math.pi * k / 6 for k in range(13)]]
    parts += gearbox(name + ' gearbox', (x_gear, -.20, frame_top), (x_gear + .35, .20, axis_z + .2), axis_z, mats)
    parts.append(decal('plate_extruder', (x_gear + .175, -.1865, axis_z + .10), .15))
    parts.append(cylinder(name + ' thrust housing', (x_throat - .03, 0, axis_z), .085, .06, 'X', mats['cast'], segments=40))
    for k in range(8):
        t = TAU * (k + .5) / 8
        parts.append(cap_screw(name + ' thrust bolt', (x_throat - .006, .07 * math.cos(t), axis_z + .07 * math.sin(t)), 'X', .010, 1, mats['steel']))
    parts.append(box(name + ' feed throat', (x_throat + 1.5 * D, 0, axis_z), (3 * D, 2.4 * D, 2.4 * D), mats['cast'],
                     bevel=.008, segments=2))
    for z, mat in ((axis_z - .025, 'hose_blue'), (axis_z + .025, 'hose_red')):
        fitting = Vector((x_throat + 1.5 * D, 1.2 * D + .01, z))
        parts += [cylinder(name + ' throat water fitting', fitting, .008, .03, 'Y', mats['brass']),
                  cable(name + ' throat water hose', [fitting, fitting + Vector((0, .07, -.01)), (fitting.x - .05, .25, frame_top + .08), (fitting.x - .07, .28, frame_top + .005)], mats[mat], .008)]
    parts.append(ring(name + ' barrel', x_barrel, die_x - .01, D / 2 + .0008, r_out, (0, axis_z), mats['steel'], arc=cut,
                      cap_mat=mats['section']))
    parts.append(cylinder(name + ' barrel flange', (die_x - .015, 0, axis_z), r_out + .02, .03, 'X', mats['steel_dark'], segments=40))
    for k in range(8):
        t = TAU * (k + .5) / 8
        parts.append(cap_screw(name + ' barrel flange bolt', (die_x - .032, (r_out + .010) * math.cos(t), axis_z + (r_out + .010) * math.sin(t)), 'X', .008, -1, mats['steel']))
    parts.append(box(name + ' wiring duct', ((x_barrel + die_x) / 2, duct_y, duct_z), (L - .02, .06, .07), mats['paint_mid'], bevel=.004))
    for x in (x_barrel + .1 * L, x_barrel + .5 * L, x_barrel + .9 * L):
        parts.append(box(name + ' duct bracket', (x, duct_y, (frame_top + duct_z - .035) / 2), (.03, .012, duct_z - .035 - frame_top), mats['paint_dark']))
    zone_len = (L - 2 * D) / zones
    for k in range(zones):
        xc = x_barrel + D + zone_len * (k + .5)
        parts.append(heater_band(name + ' heater', xc, r_out + .002, zone_len * .78, mats['heater'], mats['ceramic'],
                                 (0, axis_z), angle=math.pi / 2 - .35, arc=cut, cap_mat=mats['section'], lead=(xc + .03, duct_y, duct_z + .036)))
        zb = axis_z - r_out - .098
        parts += radial_blower(name + ' cooling blower', xc - .02, 0, max(frame_top + .052, zb), mats, r=.05)
        parts.append(ring(name + ' cooling shroud', xc - zone_len * .30, xc + zone_len * .30, r_out + .018, r_out + .021, (0, axis_z), mats['stainless'],
                          arc=(math.pi * 1.12, math.pi * 1.88), segments=36))
        probe = Vector((xc + zone_len * .45, .02, axis_z + r_out))
        parts += [cylinder(name + ' thermocouple', probe + Vector((0, 0, .018)), .004, .036, 'Z', mats['copper'], segments=10),
                  hexagon(name + ' thermocouple nut', probe + Vector((0, 0, .006)), .014, .010, 'Z', mats['steel']),
                  cable(name + ' thermocouple lead', [probe + Vector((0, 0, .036)), probe + Vector((0, .02, .075)), (probe.x, duct_y - .02, duct_z + .10), (probe.x, duct_y, duct_z + .036)],
                        mats['copper'], .003),
                  decal('z%d' % (k + 1), (xc, -.311 - .0125, frame_top - .018), .044)]
    parts.append(decal('hot', (x_barrel + L * .62, -.311 - .0125, frame_top - .019), .070))
    for x in (x_barrel + .2 * L, x_barrel + .75 * L):
        parts += [box(name + ' barrel support', (x, 0, (frame_top + axis_z - r_out) / 2), (.03, .11, axis_z - r_out - frame_top), mats['paint_dark']),
                  box(name + ' barrel support foot', (x, 0, frame_top + .008), (.07, .19, .016), mats['paint_dark'], bevel=.003)]
    body = join(parts, name)
    hopper, ports = drying_hopper(name + ' hopper', x_throat + 1.5 * D, 0, axis_z + 1.2 * D, mats, radius=.17)
    material_bin(name + ' material bin', x_throat + 1.5 * D - .44, .64, mats, ports['loader'])
    owner = empty(name + ' screw', (0, 0, axis_z), group='screw')
    screw = single_flight_screw(name + ' screw flight', die_x - .004, D * .99, L + 3 * D - .01, zones=(.33, .33, .34),
                                center=(0, axis_z), mat=mats['chrome'])
    reparent(screw, owner)
    spin(owner, 'screw', turns, frames)
    heaters = [(x_barrel + D + zone_len * k + zone_len * .11, x_barrel + D + zone_len * (k + 1) - zone_len * .11) for k in range(zones)]
    return {'body': body, 'hopper': hopper, 'screw': owner, 'die': (die_x, 0, axis_z), 'throat_x': x_throat + 1.5 * D,
            'hopper_ports': ports, 'x_rear': x_motor - .1, 'frame_top': frame_top, 'r_out': r_out, 'heaters': heaters,
            'axis_z': axis_z}


# ------------------------------------------------------------------ heat-map zone metadata
# Zone descriptors for the web heat overlay (machine-viewer.js createHeatOverlay), in glTF/three.js Y-up
# coordinates of the rest pose. ``field`` is the input the zone reads; ``group`` "melt" or "tool" picks the
# colour scale. Bands and boxes cover the non-operator half so the cutaways stay open; parts without a cutaway
# (flat dies, heads, adapters) are wrapped whole so the colour reads from the operator side.

def heat_band(key, field, label, x0, x1, r, axis_z, group='melt', parent=None, full=False):
    """Band around a horizontal (X) axis: barrel heater zones (rear half), round dies and adapters (``full``)."""
    zone = {'key': key, 'field': field, 'label': label, 'group': group, 'shape': 'half_band', 'x': [round(x0, 5), round(x1, 5)],
            'r': round(r, 5), 'center': [round(axis_z, 5), 0.0], 'parent': parent}
    return {**zone, 'full': True} if full else zone


def heat_box(key, field, label, lo, hi, group='melt', parent=None, half=True):
    """Box from Blender corners ``lo``/``hi`` (Z-up), clipped to the non-operator half (Blender +Y) unless ``half`` is False."""
    y0 = max(lo[1], 0.0) if half else lo[1]
    a, b = (lo[0], hi[2], -y0), (hi[0], lo[2], -hi[1])
    return {'key': key, 'field': field, 'label': label, 'group': group, 'shape': 'box', 'parent': parent,
            'min': [round(min(a[i], b[i]), 5) for i in range(3)], 'max': [round(max(a[i], b[i]), 5) for i in range(3)]}


def heat_roll_ends(key, field, label, x, z, r, face, group='tool', width=.04):
    """Bands at both ends of a roll whose axis runs along Blender Y (the face itself stays visible)."""
    return {'key': key, 'field': field, 'label': label, 'group': group, 'shape': 'roll_ends', 'x': round(x, 5), 'y': round(z, 5),
            'r': round(r, 5), 'z': [round(-face / 2, 5), round(face / 2, 5)], 'width': width}


def heat_vband(key, field, label, x, y, z0, z1, r, group='melt', parent=None, full=False):
    """Band around a vertical axis at Blender (x, y) between heights z0 and z1 (annular dies, heads): the rear half,
    or all round (``full``) on a body without a cutaway."""
    zone = {'key': key, 'field': field, 'label': label, 'group': group, 'shape': 'vband', 'center': [round(x, 5), round(-y, 5)],
            'y': [round(z0, 5), round(z1, 5)], 'r': round(r, 5), 'parent': parent}
    return {**zone, 'full': True} if full else zone


def extruder_heat(ext, fields):
    """One half band per heater zone of single_screw_extruder, numbered from the hopper (zone 1) to the die."""
    assert len(fields) == len(ext['heaters']), (fields, len(ext['heaters']))
    return [heat_band('Z%d' % (i + 1), field, ['존 %d' % (i + 1), 'Zone %d' % (i + 1)], x0, x1, ext['r_out'] + .012, ext['axis_z'])
            for i, (field, (x0, x1)) in enumerate(zip(fields, ext['heaters']))]


def camera_view(key, label, target, offset=None, zoom=1.0):
    """Player view (three.js coordinates): look at Blender ``target`` from ``target + offset``; without an offset the
    player uses its oblique front view."""
    three = lambda v: [round(v[0], 4), round(v[2], 4), round(-v[1], 4)]
    view = {'key': key, 'label': label, 'center': three(target), 'zoom': zoom}
    if offset is not None:
        view['position'] = three([t + o for t, o in zip(target, offset)])
    return view


# ------------------------------------------------------------------ start-up (threading) sequence
# Continuous lines start the way real ones do: the screw pushes the extrudate out of the die and the operator leads it
# to the haul-off, an actuator closes the nip on it, and the haul-off draws it on to the cutter or the winder. The player
# (equipment-motion.js) grows the product along its path, moves the actuator carrier and refuses steps out of order:
# - product segments carry 'thread_s' = [s0, s1], their span in metres along the product path from the die lip;
#   'thread_extra' segments lie beyond the first cut and exist only until that cut;
# - an actuator carrier (motion group 'nip' unless stated) is keyed open at frame 0 and closed at the last frame;
#   its cylinder rods are children of the carrier, so the exposed rod length follows the stroke.

def three(v):
    """Blender Z-up point as a glTF/three.js Y-up list."""
    return [round(v[0], 5), round(v[2], 5), round(-v[1], 5)]


def thread_mark(obj, s0, s1, extra=False):
    """Tag a product segment with its arc-length span from the die lip."""
    obj['thread_s'] = [round(s0, 5), round(s1, 5)]
    if extra:
        obj['thread_extra'] = 1
    return obj


def split_path(path, step):
    """Consecutive chunks of about ``step`` arc length along a polyline: [(s0, s1, points)], ends shared exactly."""
    path = [Vector(p) for p in path]
    total = path_length(path)
    count = max(1, round(total / step))
    breaks = [total * k / count for k in range(count + 1)]
    return [(s0, s1, path_slice(path, s0, s1)) for s0, s1 in zip(breaks, breaks[1:])]


def path_slice(path, s0, s1):
    """The part of a polyline between arc lengths ``s0`` and ``s1``, with exact end points."""
    path = [Vector(p) for p in path]
    points, s = [point_at(path, s0)], 0.0
    for a, b in zip(path, path[1:]):
        s += (b - a).length
        if s0 + 1e-9 < s < s1 - 1e-9:
            points.append(b.copy())
    return points + [point_at(path, s1)]


def thread_tubes(name, paths, radius, mat, step=.1, s_from=0.0, extra_from=None, r_in=None, curved=False,
                 segments=24):
    """Product strands (profile, strands, straws) built as segments of about ``step`` along parallel ``paths`` of equal
    length; segment k joins the k-th piece of every path and is tagged with its span (``s_from`` at the path start).
    Straight paths along X use solid cylinders, or hollow tubes when ``r_in`` is given; ``curved`` paths sweep a circle."""
    paths = [[Vector(p) for p in path] for path in paths]
    chunked = [split_path(path, step) for path in paths]
    parts = []
    for k, (s0, s1, _) in enumerate(chunked[0]):
        pieces = []
        for points, chunks in zip(paths, chunked):
            if curved:
                pieces.append(tube_path(name + ' piece', chunks[k][2], radius, mat, resolution=1, bevel_resolution=1))
            else:
                a, b = point_at(points, s0), point_at(points, s1)
                if r_in is not None:
                    pieces.append(ring(name + ' piece', a.x, b.x, r_in, radius, (a.y, a.z), mat, segments=segments))
                else:
                    pieces.append(between(name + ' piece', a, b, radius, mat, segments=segments))
        segment = join(pieces, '%s%03d' % (name, k))
        thread_mark(segment, s_from + s0, s_from + s1, extra_from is not None and s_from + s0 >= extra_from - 1e-6)
        parts.append(segment)
    return parts


def thread_web(name, path, width, thickness, mat, step=.1, s_from=0.0, extra_from=None):
    """Sheet or film along ``path`` (see web) as tagged segments of about ``step`` arc length."""
    parts = []
    for k, (s0, s1, points) in enumerate(split_path(path, step)):
        segment = web('%s%03d' % (name, k), points, width, thickness, mat)
        thread_mark(segment, s_from + s0, s_from + s1, extra_from is not None and s_from + s0 >= extra_from - 1e-6)
        parts.append(segment)
    return parts


def path_slice_pair(path, alt, s0, s1):
    """path_slice of ``path`` between arc lengths ``s0`` and ``s1`` with the matching points of ``alt``, a second pose
    of the same polyline (equal vertex count): every point sits at the same segment fraction in both poses."""
    path, alt = [Vector(p) for p in path], [Vector(p) for p in alt]
    assert len(path) == len(alt), (len(path), len(alt))

    def at(s):
        for i, (a, b) in enumerate(zip(path, path[1:])):
            length = (b - a).length
            if s <= length or i == len(path) - 2:
                f = min(1.0, s / max(length, 1e-9))
                return a.lerp(b, f), alt[i].lerp(alt[i + 1], f)
            s -= length

    first, last = at(s0), at(s1)
    points, others, s = [first[0]], [first[1]], 0.0
    for i, (a, b) in enumerate(zip(path, path[1:])):
        s += (b - a).length
        if s0 + 1e-9 < s < s1 - 1e-9:
            points.append(b.copy())
            others.append(alt[i + 1].copy())
    return points + [last[0]], others + [last[1]]


def thread_web_keyed(name, path, alt, width, thickness, mat, family, key, step=.1, s_from=0.0):
    """Tagged web segments (see thread_web) whose mesh is the ``alt`` pose of the path with a shape key ``key`` (value
    1) to the ``path`` pose, for a web that follows a moving roll (e.g. a dancer). Segments that differ between the
    poses join the morph ``family`` the start-up drives; the arc lengths (``thread_s``) are those of ``path``."""
    path = [Vector(p) for p in path]
    total = path_length(path)
    count = max(1, round(total / step))
    breaks = [total * k / count for k in range(count + 1)]
    parts = []
    for k, (s0, s1) in enumerate(zip(breaks, breaks[1:])):
        points, others = path_slice_pair(path, alt, s0, s1)
        segment = web('%s%03d' % (name, k), others, width, thickness, mat)
        if max((a - b).length for a, b in zip(points, others)) > 1e-7:
            target = web(name + ' pose', points, width, thickness, mat)
            segment.shape_key_add(name='Basis')
            block = segment.shape_key_add(name=key, from_mix=False)
            for vertex, source in zip(block.data, target.data.vertices):
                vertex.co = source.co
            block.value = 1.0
            segment['morph'] = family
            mesh = target.data
            bpy.data.objects.remove(target, do_unlink=True)
            bpy.data.meshes.remove(mesh)
        thread_mark(segment, s_from + s0, s_from + s1)
        parts.append(segment)
    return parts


def carrier(name, group='nip'):
    """Empty at the world origin carrying the moving half of an actuator; parts reparented to it keep their pose."""
    return empty(name, (0, 0, 0), group=group, size=.05)


def mount(objects, owner):
    """Reparent ``objects`` to a carrier (built in the closed pose), keeping their world transforms."""
    for obj in objects:
        if obj is not None:
            reparent(obj, owner)


def actuate(owner, frames, open_offset):
    """Key the carrier open (translated by ``open_offset``) at frame 0 and closed (at rest) at ``frames``."""
    for frame, offset in ((0, open_offset), (frames, (0, 0, 0))):
        owner.location = offset
        owner.keyframe_insert('location', frame=frame)
    owner['open_offset'] = [round(v, 5) for v in open_offset]


def turn_about(owner, frames, center, axis, angle_of):
    """Key a carrier at the world origin so that everything mounted on it turns about the world ``axis`` ('X', 'Y' or
    'Z') through ``center``: ``angle_of(f)`` is the angle (rad) at the clip fraction f = frame / frames. Every frame
    holds the rotation R and the location center - R center, so the carrier stays an origin carrier, at identity
    wherever the angle is 0 (the rest pose that the player pins and a still render holds)."""
    center = Vector(center)
    index = 'XYZ'.index(axis)
    for frame in range(frames + 1):
        angle = angle_of(frame / frames)
        owner.rotation_euler = (0, 0, 0)
        owner.rotation_euler[index] = angle
        owner.location = center - Matrix.Rotation(angle, 3, axis) @ center
        owner.keyframe_insert('location', frame=frame)
        owner.keyframe_insert('rotation_euler', index=index, frame=frame)
    # Not named 'pivot': three.js r185 GLTFLoader reads a node's extras.pivot as its own pivot pattern and moves the node.
    owner['turn_center'] = [round(v, 5) for v in center]
    owner['turn_axis'] = axis


def smoothstep(x):
    """0 -> 1 with zero slope at both ends (indexing and reversing drives start and stop gently)."""
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def action_fcurves(action):
    """Every F-curve of an action (layered actions in Blender 4.4+, plain actions before)."""
    curves = [curve for layer in getattr(action, 'layers', []) for strip in layer.strips
              for bag in strip.channelbags for curve in bag.fcurves]
    return curves or list(getattr(action, 'fcurves', []))


def hold_closed(owners, hide=(), keys=()):
    """For a still render of the running line: mute the actuator carriers at rest (closed, or at identity for a
    carrier keyed by turn_about), hold the shape-key blocks ``keys`` at their running value 1 and hide start-up-only
    objects. Returns a function that undoes all three before the rig is saved and exported."""
    curves = [curve for owner in owners for curve in action_fcurves(owner.animation_data.action)]
    curves += [curve for block in keys for curve in action_fcurves(block.id_data.animation_data.action)
               if curve.data_path == 'key_blocks["%s"].value' % block.name]
    for curve in curves:
        curve.mute = True
    for owner in owners:
        owner.location = (0, 0, 0)
        owner.rotation_euler = (0, 0, 0)
    for block in keys:
        block.value = 1.0
    for obj in hide:
        obj.hide_render = True

    def release():
        for curve in curves:
            curve.mute = False
        for obj in hide:
            obj.hide_render = False
    return release


def linked_cylinder(name, cap, end, attach, bore_r, rod_r, mats, owner, inset=None):
    """Pneumatic or hydraulic cylinder: the body is fixed from ``cap`` to ``end``; the rod runs from ``inset`` inside the
    body out through ``end`` to a clevis at ``attach`` on the carrier ``owner`` (all in the closed pose). The rod and
    clevis ride with the carrier. The rod records the body ends ('bore', world) for the linkage checks."""
    cap, end, attach = Vector(cap), Vector(end), Vector(attach)
    axis = (end - cap).normalized()
    length = (end - cap).length
    inset = length * .3 if inset is None else inset
    assert abs((attach - end).normalized().dot(axis) - 1) < 1e-6, (name, 'rod must leave along the cylinder axis')
    side = axis.orthogonal().normalized() * bore_r * 1.25
    body = join([between(name + ' barrel', cap + axis * length * .06, end - axis * length * .06, bore_r, mats['paint_accent'], segments=24),
                 between(name + ' cap', cap, cap + axis * length * .1, bore_r * 1.22, mats['steel_dark'], segments=24),
                 between(name + ' head', end - axis * length * .1, end, bore_r * 1.22, mats['steel_dark'], segments=24),
                 between(name + ' port', cap + axis * length * .2, cap + axis * length * .2 + side, bore_r * .22, mats['brass'], segments=10),
                 between(name + ' port', end - axis * length * .2, end - axis * length * .2 + side, bore_r * .22, mats['brass'], segments=10)],
                name)
    rod = between(name + ' rod', end - axis * inset, attach, rod_r, mats['chrome'], segments=16)
    rod['bore'] = [[round(v, 5) for v in cap], [round(v, 5) for v in end]]
    rod['rod_r'] = rod_r
    clevis = between(name + ' clevis', attach - axis * rod_r * 1.5, attach + axis * rod_r * 1.5, rod_r * 2.2, mats['steel_dark'], segments=6)
    mount([rod, clevis], owner)
    return body, rod


def step(key, label, hint, needs=(), locks=(), once=False, spin=None, move=None, thread=None, release=None, wind=None,
         morph=None, reveal=None, readout=None):
    """One start-up step for the player: a 0-100 % slider that is enabled once every step in ``needs`` is complete and
    stops ``locks`` from changing after it starts. ``spin`` turns groups ({group: [turns at 100 %, phase turns]}),
    ``move`` drives an actuator clip, ``thread`` grows the product front from s0 to s1 (m), ``release`` frees a cut piece,
    ``wind`` grows a wound roll from its core and ``morph`` drives a shape-key family (0 -> 1). ``reveal`` lists marker
    groups that appear once the step starts (e.g. hot-air flow) and ``readout`` shows the slider as a value
    ({from, to, unit, digits}) instead of %. ``once`` steps cannot be reversed (the screw does not suck melt back; a
    drawn product does not return)."""
    entry = {'key': key, 'label': label, 'hint': hint, 'needs': list(needs), 'locks': list(locks), 'once': bool(once)}
    for field, value in (('spin', spin), ('move', move), ('thread', thread), ('release', release), ('wind', wind), ('morph', morph),
                         ('reveal', reveal), ('readout', readout)):
        if value is not None:
            entry[field] = value
    if thread is not None:
        entry['thread'] = [round(thread[0], 5), round(thread[1], 5)]
    return entry


def startup(intro, steps, done, duration, pinned=None, hidden=('flow',), follow=None):
    """Start-up metadata plus the matching manual controls (one 0-100 % slider per step, in order)."""
    meta = {'intro': intro, 'steps': steps, 'done': done, 'pinned': pinned or {'nip': 1}, 'hidden': list(hidden),
            'follow': follow or {'resin': 'screw'}}
    controls = [{'key': s['key'], 'label': s['label'], 'max': 100, 'unit': '%', 'step': .1, 'range': [0, duration],
                 **({'readout': s['readout']} if 'readout' in s else {})} for s in steps]
    return meta, controls


PROCESS_HEAT_NOTE = ['공정 조건에 입력한 존 설정값을 색으로 표시합니다. 실측·용융온도가 아니며, 존 번호는 호퍼 쪽부터 다이 방향입니다. '
                     '참고 범위는 선택한 그레이드의 근거 또는 사용자 수정 범위입니다. 굵은 테두리는 범위 밖, 빗금은 미입력입니다.',
                     'Colours show the zone set points entered under process conditions, not measured or melt temperatures; zones are '
                     'numbered from the hopper toward the die. Reference bands come from the selected grade source or your edits; a '
                     'heavy outline marks values outside the band and hatching marks missing values.']


def arc_xz(cx, cz, r, a0, a1, n=24, y=0.0):
    """Points on a circle in the XZ plane, angles in degrees from +X toward +Z."""
    return [Vector((cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y,
                    cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)))) for i in range(n + 1)]


def web(name, points, width, thickness, mat):
    """Sheet or film following a path in the XZ plane, ``width`` across Y, ``thickness`` normal to the path."""
    bm = bmesh.new()
    rows = []
    for i, p in enumerate(points):
        a, b = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
        tangent = Vector((b.x - a.x, 0, b.z - a.z)).normalized()
        normal = Vector((-tangent.z, 0, tangent.x)) * thickness / 2
        rows.append([bm.verts.new(p + Vector((0, y, 0)) + normal * side) for side in (-1, 1) for y in (-width / 2, width / 2)])
    for a, b in zip(rows, rows[1:]):
        for i, j in ((0, 1), (3, 2), (2, 0), (1, 3)):
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new((rows[0][0], rows[0][2], rows[0][3], rows[0][1]))
    bm.faces.new((rows[-1][0], rows[-1][1], rows[-1][3], rows[-1][2]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return _finish(name, bm, mat)


def bearing_block(radius):
    """Default bearing block size across the axis of a roll of ``radius`` (m), in both X and Z."""
    return radius * .9 + .06


def roll(name, x, z, radius, face, mats, group, turns, frames, sign, mat=None, marks=1, joint=True, y=0.0, block=None,
         hose_drop=(.10, .25)):
    """Driven roll on bearing blocks with an axis along world +Y.

    A positive ``sign`` turns the roll about +Y: its top moves +X and its bottom -X. ``marks`` painted
    stripes make the rotation visible; set it to 0 for plain rolls whose turns per loop are not whole.
    ``joint`` adds a rotary union with temperature-control supply (blue) and return (red) hoses; they hang to the
    floor ``hose_drop`` = (dx, dy) from the union, the supply at -dx and the return at +dx. Rolls stacked on one axis
    take different drops, or their hoses run through each other.
    ``block`` is the bearing block size across the axis (default ``bearing_block(radius)``). Below a radius of 54.5 mm
    the default is wider than the roll, so two such rolls closed on the product would push their blocks into each
    other: a nip pair of small rolls takes blocks narrower than the roll diameter.
    Returns the rotating owner.
    """
    block = bearing_block(radius) if block is None else block
    owner = empty(name, (x, y, z), group=group)
    owner.rotation_euler.z = math.pi / 2           # local X (spin axis) along world +Y
    parts = [cylinder(name + ' shell', (0, 0, 0), radius, face, 'X', mat or mats['chrome'], segments=48),
             cylinder(name + ' journal', (0, 0, 0), radius * .3, face + .16, 'X', mats['steel'], segments=24)]
    for k in range(marks):
        stripe = box(name + ' mark', (0, 0, radius + .0005), (face * .98, .006, .001), mats['steel_dark'], bevel=0)
        stripe.rotation_euler.x = TAU * k / max(marks, 1)
        parts.append(stripe)
    join(parts, name + '_body').parent = owner
    spin(owner, group, turns, frames, sign)
    static = []
    for side in (-1, 1):
        yb, outer = y + side * (face / 2 + .07), y + side * (face / 2 + .11)
        static += [box(name + ' bearing block', (x, yb, z), (block, .078, block), mats['cast'], bevel=min(.02, block * .14), segments=3),
                   cylinder(name + ' bearing cover', (x, outer, z), block * .36, .012, 'Y', mats['steel_dark'], segments=32),
                   cylinder(name + ' shaft end', (x, outer + side * .008, z), radius * .22, .008, 'Y', mats['steel'], segments=20),
                   cylinder(name + ' grease nipple', (x, yb, z + block / 2 - .001), .004, .010, 'Z', mats['brass'], segments=8)]
        for k in range(6):
            a = TAU * (k + .5) / 6
            static.append(hexagon(name + ' cover bolt', (x + block * .30 * math.cos(a), outer + side * .008, z + block * .30 * math.sin(a)), max(.008, block * .07), .006, 'Y', mats['steel']))
    if joint:
        jy = y + face / 2 + .14
        static.append(cylinder(name + ' rotary union', (x, jy + .03, z), .028, .07, 'Y', mats['brass']))
        dx, dy = hose_drop
        static.append(hose(name + ' supply', (x, jy + .06, z + .01), (x - dx, jy + dy, .12), .012, mats['hose_blue'], sag=.05))
        static.append(hose(name + ' return', (x, jy + .06, z - .01), (x + dx, jy + dy, .12), .012, mats['hose_red'], sag=.05))
    join(static, name + ' stand')
    return owner


def flat_die(name, x_inlet, width, depth, height, axis_z, mats, lip_bolts=None):
    """Coat-hanger flat die: body ``depth`` along X from ``x_inlet``, ``width`` across Y, lips at the +X face,
    with cartridge-heater rows, lip adjustment bolts and end plates. Returns the lip exit point."""
    x1 = x_inlet + depth
    parts = [box(name + ' upper body', (x_inlet + depth / 2, 0, axis_z + height / 4), (depth, width, height / 2 - .002), mats['steel'],
                 bevel=.004),
             box(name + ' lower body', (x_inlet + depth / 2, 0, axis_z - height / 4), (depth, width, height / 2 - .002), mats['steel'],
                 bevel=.004),
             box(name + ' lip', (x1 + .012, 0, axis_z), (.024, width - .02, .03), mats['chrome'], bevel=.002)]
    for side in (-1, 1):
        parts.append(box(name + ' end plate', (x_inlet + depth / 2, side * (width / 2 + .006), axis_z), (depth, .012, height), mats['steel_dark']))
    count = lip_bolts or max(5, round(width / .025))
    for i in range(count):
        y = -width / 2 + .02 + (width - .04) * i / (count - 1)
        parts += [cylinder(name + ' lip bolt', (x1 - .01, y, axis_z + height / 2 + .016), .004, .032, 'Z', mats['steel'], segments=12),
                  hexagon(name + ' lip bolt nut', (x1 - .01, y, axis_z + height / 2 + .008), .013, .008, 'Z', mats['steel_dark'])]
    for i in range(max(4, round(width / .09))):
        y = -width / 2 + .04 + (width - .08) * i / (max(4, round(width / .09)) - 1)
        for dx in (.18, .62):
            parts.append(cap_screw(name + ' body bolt', (x_inlet + depth * dx, y, axis_z + height / 2 + .005), 'Z', .010, 1, mats['steel_dark']))
        end = Vector((x_inlet - .012, y, axis_z + height * .30))
        parts += [cylinder(name + ' cartridge heater', end, .006, .03, 'X', mats['brass'], segments=12),
                  cable(name + ' cartridge lead', [end + Vector((-.012, 0, 0)), end + Vector((-.035, .02, .03)), (x_inlet + depth * .25, width / 2 + .04, axis_z + height / 2 + .05)], mats['cable'], .003)]
    for z in (axis_z + height / 2 - .01, axis_z - height / 2 + .01):
        parts.append(box(name + ' heater row', (x_inlet + depth * .4, 0, z), (depth * .5, width - .04, .006), mats['heater'], bevel=0))
    parts.append(box(name + ' terminal box', (x_inlet + depth * .4, width / 2 + .04, axis_z + height / 2), (.06, .06, .05), mats['ceramic']))
    join(parts, name)
    return Vector((x1 + .024, 0, axis_z))


# ------------------------------------------------------------------- render / export

FOV = math.radians(30)                 # the web viewer's lens (machine-viewer.js)


def finish_surfaces():
    """Last mesh pass before export or rendering: sharp edges above 50 degrees, face-weighted normals (chamfers read as
    rounded edges), one label object per parent."""
    groups = {}
    for obj in [o for o in bpy.context.scene.objects if o.get('decal') and o.type == 'MESH']:
        groups.setdefault((obj.parent, obj.data.materials[0].name), []).append(obj)
    for (parent, mat), labels in groups.items():
        if len(labels) > 1:
            with bpy.context.temp_override(active_object=labels[0], object=labels[0], selected_objects=labels, selected_editable_objects=labels):
                bpy.ops.object.join()
        labels[0].name = labels[0].data.name = ('Decals ' if mat.startswith('Decal') else 'Display ') + (parent.name if parent else 'line')
    for obj in [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.get('decal')]:
        mesh = obj.data
        if mesh.shape_keys or mesh.users > 1 or mesh.has_custom_normals or not any(poly.use_smooth for poly in mesh.polygons):
            continue
        mesh.set_sharp_from_angle(angle=math.radians(50))
        mod = obj.modifiers.new('Weighted normals', 'WEIGHTED_NORMAL')
        mod.keep_sharp, mod.weight = True, 50
        with bpy.context.temp_override(object=obj, active_object=obj):
            bpy.ops.object.modifier_apply(modifier=mod.name)


def player_view(center, span, aspect, position=None, zoom=1.0, pad=1.08):
    """Camera (position, target) in Blender axes that shows what the web player shows for a view in its Y-up axes."""
    blender = lambda v: Vector((v[0], -v[2], v[1]))
    target = blender(center)
    direction = (blender(position) - target if position else Vector((5, -14, 4))).normalized()
    span_x, span_y = span if isinstance(span, (list, tuple)) else (span, 0)
    return target + direction * max(span_y, span_x / aspect) * pad / (2 * math.tan(FOV / 2)) / zoom, target


def surface_nodes():
    """Give the palette materials the same detail maps as the web viewer (box-projected, object space). Render only:
    run it after the GLB export."""
    rows = [('Paint / ', 'paint', .20, .10, .10), ('Steel / hard chrome', 'ground', .30, .02, .02), ('Steel / brushed', 'brushed', .30, .10, .06),
            ('Steel / ', 'ground', .16, .14, .08), ('Cast iron', 'cast', .14, .22, .25), ('Heater band', 'brushed', .16, .20, .06),
            ('Brass', 'ground', .10, .14, .05), ('Rubber', 'rubber', .09, .12, .10), ('Hose', 'rubber', .09, .10, .08), ('Cable', 'rubber', .09, .10, .08)]
    for mat in list(bpy.data.materials):
        row = next((r for r in rows if mat.name.startswith(r[0])), None)
        if row is None or not mat.node_tree or mat.get('pha_detail'):
            continue
        mat['pha_detail'] = 1
        _, key, tile, tone, bump = row
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes.get('Principled BSDF')
        coords, scale = nodes.new('ShaderNodeTexCoord'), nodes.new('ShaderNodeMapping')
        links.new(coords.outputs['Object'], scale.inputs['Vector'])
        scale.inputs['Scale'].default_value = (1 / tile,) * 3
        images = {}
        for name, factor in ((key, 1), ('grime', tile * .62)):
            node = nodes.new('ShaderNodeTexImage')
            node.image = bpy.data.images.load(str(STUDIO / ('surface-%s.webp' % name)), check_existing=True)
            node.image.colorspace_settings.name, node.projection, node.projection_blend = 'Non-Color', 'BOX', .3
            source = scale
            if factor != 1:
                source = nodes.new('ShaderNodeMapping')
                links.new(coords.outputs['Object'], source.inputs['Vector'])
                source.inputs['Scale'].default_value = (.62,) * 3
            links.new(source.outputs['Vector'], node.inputs['Vector'])
            split = nodes.new('ShaderNodeSeparateColor')
            links.new(node.outputs['Color'], split.inputs['Color'])
            images[name] = split

        def math_node(op, a, b, c=None):
            node = nodes.new('ShaderNodeMath')
            node.operation = op
            for socket, value in zip(node.inputs, (a, b, c)):
                if value is None:
                    continue
                if isinstance(value, (int, float)):
                    socket.default_value = value
                else:
                    links.new(value, socket)
            return node.outputs[0]
        height, stain = images[key].outputs['Red'], images['grime'].outputs['Red']
        shade = math_node('MULTIPLY_ADD', height, tone * 2, 1 - tone)
        shade = math_node('MULTIPLY', shade, math_node('MULTIPLY_ADD', stain, -.38, 1.03))
        tint = nodes.new('ShaderNodeVectorMath')
        tint.operation = 'SCALE'
        tint.inputs[0].default_value = shader.inputs['Base Color'].default_value[:3]
        links.new(shade, tint.inputs['Scale'])
        links.new(tint.outputs['Vector'], shader.inputs['Base Color'])
        rough = shader.inputs['Roughness'].default_value
        links.new(math_node('ADD', math_node('MULTIPLY_ADD', height, tone * 1.6, rough - tone * .8), math_node('MULTIPLY', stain, .16)), shader.inputs['Roughness'])
        relief, edge = nodes.new('ShaderNodeBump'), nodes.new('ShaderNodeBevel')
        edge.inputs['Radius'].default_value, edge.samples = .0012, 4
        relief.inputs['Strength'].default_value, relief.inputs['Distance'].default_value = bump, .002
        links.new(height, relief.inputs['Height'])
        links.new(edge.outputs['Normal'], relief.inputs['Normal'])
        links.new(relief.outputs['Normal'], shader.inputs['Normal'])


def render_in_hall(shots, center_x, samples=160):
    """Path-trace ``shots`` [(path, camera position, target, width, height, focal blur f-stop)] of the open scene inside
    the factory hall. Run it last: the scene keeps the hall and the render-only materials. ``-- --model-only`` on the
    command line skips the pictures."""
    import pha_factory_hall as hall
    if '--model-only' in sys.argv:
        return
    scene = bpy.context.scene
    finish_surfaces()
    surface_nodes()
    before = set(bpy.data.objects)
    hall.build_hall(center_x=center_x)
    print('Cycles device:', hall.use_gpu(), 'hall objects', len(bpy.data.objects) - len(before))
    scene.render.engine = 'CYCLES'
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.sample_clamp_indirect = samples, True, 10
    scene.render.resolution_percentage, scene.render.film_transparent = 100, False
    scene.view_settings.view_transform, scene.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
    scene.view_settings.exposure = .45
    settings = scene.render.image_settings
    camera = bpy.data.objects.new('Hall camera', bpy.data.cameras.new('Hall camera'))
    collection().objects.link(camera)
    camera.data.sensor_fit, camera.data.angle, camera.data.clip_end = 'VERTICAL', FOV, 200
    scene.camera = camera
    for path, position, target, width, height, stop in shots:
        camera.location = position
        camera.rotation_euler = (Vector(target) - Vector(position)).to_track_quat('-Z', 'Y').to_euler()
        camera.data.dof.use_dof = bool(stop)
        if stop:
            camera.data.dof.focus_distance, camera.data.dof.aperture_fstop = (Vector(target) - Vector(position)).length, stop
        scene.render.resolution_x, scene.render.resolution_y = width, height
        settings.file_format, settings.color_mode = ('WEBP', 'RGB') if str(path).endswith('.webp') else ('PNG', 'RGB')
        settings.quality = 86
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)


def publish(out, meta, running_frame, still, scope, carriers=(), hide=(), keys=()):
    """Save, export and photograph a finished line rig: <kind>-motion.blend/.glb/.json, the player poster (the running
    line in the player's own first view) and the still ``still`` = player view key for the detail pages."""
    kind, scene = meta['id'], bpy.context.scene
    scene.frame_set(0)
    scene['motion_scope'] = scope
    scene['motion_controls'] = json.dumps(meta['controls'], ensure_ascii=False)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / (kind + '-motion.blend')), compress=True)
    export_glb(out / (kind + '-motion.glb'))
    meta['blender'] = bpy.app.version_string
    meta['groups'] = sorted({obj.get('motion_group') for obj in scene.objects if obj.get('motion_group')})
    (out / (kind + '-motion.json')).write_text(json.dumps(meta, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    hold_closed(carriers, hide, keys)                    # the pictures show the running line
    scene.frame_set(running_frame)
    bpy.context.view_layer.update()
    view = next(v for v in meta['views'] if v['key'] == still)
    span = meta['span']
    render_in_hall([(out / (kind + '-motion-poster.png'), *player_view(meta['center'], span, 1280 / 720), 1280, 720, 0),
                    (out / 'render' / (kind + '.webp'), *player_view(view['center'], span, 1600 / 900, view.get('position'), view['zoom'] * .8), 1600, 900, 4)],
                   meta['center'][0])


def bake_linear():
    """Linear interpolation for per-frame baked keys (no overshoot between frames)."""
    for action in bpy.data.actions:
        for layer in getattr(action, 'layers', []):
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for point in curve.keyframe_points:
                            point.interpolation = 'LINEAR'


def export_glb(path, skip=()):
    """Export meshes/empties with the scene animation; ``skip`` objects stay out. Only labels and the operator display
    carry texture coordinates; their images are shared files that the player attaches by material name."""
    skip = set(skip)
    finish_surfaces()
    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH' and not obj.get('decal'):
            while obj.data.uv_layers:
                obj.data.uv_layers.remove(obj.data.uv_layers[0])
    for obj in bpy.context.scene.objects:
        obj.select_set(obj not in skip and obj.type in {'MESH', 'EMPTY'})
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True,
                              export_animations=True, export_animation_mode='SCENE',
                              export_force_sampling=True, export_frame_range=True,
                              export_yup=True, export_cameras=False, export_lights=False,
                              export_extras=True, export_optimize_animation_size=True,
                              export_texcoords=True, export_image_format='NONE')
