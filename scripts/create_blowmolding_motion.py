"""Real-scale continuous extrusion blow moulding (EBM) with a shuttle clamp (brand-neutral teaching model).

blender -b --factory-startup --python scripts/create_blowmolding_motion.py

Pack B EBM base (grade C teaching values; output/research/pha-equipment-realism-20261017/pack-b-answer-notes.md):
- D40 30D extruder with the axis at 1500 mm, feeding a 180 x 220 mm parison head with a 25 mm annular outlet;
- the parison hangs freely and grows continuously;
- a clamp on a shuttle carriage closes a 180 x 220 x 200 mm mould around the parison (160 mm opening). A knife
  cuts the parison (80 mm travel), and the carriage shuttles 300 mm to the blow station, where the blow pin
  enters 50 mm;
- the bottle is 180 mm tall with a 65 mm body, carries top and bottom flash and is cut away on the operator side;
- take-out drops it onto a conveyor to the deflashing station.
The model follows the Pack B 12 s teaching timeline, re-based to start at the parison cut so every manual
control maps to a forward time range: cut and shuttle 0-0.5, pin in 0.5-1.0, inflate 1.0-1.5, hold and cool
1.5-6.5, exhaust 6.5-7.0, pin out and open 7.0-7.5, take-out 7.5-8.2, return 8.2-9.0, the next parison
9.0-11.5 and capture 11.5-12.0. The parison grows during the whole cycle. A dual-shuttle machine mirrors a
second clamp; it is not shown.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import pha_blender_kit as kit  # noqa: E402
import create_line_models as lines  # noqa: E402

OUT = ROOT / 'assets/equipment'
TAU = math.tau
FPS = 24
LOOP = 12.0
FRAMES = round(LOOP * FPS)
TIMELINE = {'cut_shuttle': [0.0, 0.5], 'pin_in': [0.5, 1.0], 'inflate': [1.0, 1.5], 'hold_cool': [1.5, 6.5],
            'exhaust': [6.5, 7.0], 'pin_out_open': [7.0, 7.5], 'take_out': [7.5, 8.2], 'return': [8.2, 9.0],
            'parison': [9.0, 11.5], 'capture': [11.5, 12.0]}
ORIGINAL_OFFSET = 3.0                               # Pack B time = re-based time + 3.0 s (mod 12)

D, AX = .040, 1.50
X_H = .35                                           # head axis
X_E = -.18                                          # extruder outlet flange: its base ends clear of the clamp cell
Z_HEAD_TOP = AX + .08
Z_OUT = Z_HEAD_TOP - .22 - .02                      # outlet below the 220 mm head body and the die bushing
PARISON_R, PARISON_L = .0125, .24
MOULD_TOP = Z_OUT - .025
MOULD_H, MOULD_W, MOULD_HALF = .20, .22, .09        # mould 180 (2 x 90) x 220 x 200
OPEN = .08                                          # each half: 160 mm total opening
SHUTTLE = .30                                       # carriage travel toward the operator (-Y)
BOTTLE_H, BODY_R, NECK_R = .18, .0325, .014
BOTTLE_TOP = MOULD_TOP
PIN_STROKE = .05
PIN_UP = MOULD_TOP + .055                           # pin tip retracted
CONVEYOR_Z = .80
STATION = Vector((X_H, -SHUTTLE, 0))


def smooth(t, a, b):
    if t <= a:
        return 0.0
    if t >= b:
        return 1.0
    f = (t - a) / (b - a)
    return f * f * (3 - 2 * f)


def bottle_radius(h):
    """Container profile (h from the base): body, shoulder, neck finish (outer radius)."""
    if h < .005:
        return BODY_R * (.75 + .25 * h / .005)
    if h < .125:
        return BODY_R
    if h < .160:
        f = (h - .125) / .035
        return BODY_R + (NECK_R - BODY_R) * (f * f * (3 - 2 * f))
    return NECK_R


kit.reset_scene('PHA extrusion blow moulding')
sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 0, FRAMES
M = kit.palette()
M['bottle'] = kit.material('Polymer / bottle (translucent)', '#3E8C5A', 0, .18, alpha=.6)
M['flash'] = kit.material('Polymer / flash', '#2F6B45', 0, .4)
M['air'] = kit.material('Air / blow marker', '#8FC8E8', 0, .2, alpha=.7)

FRAME_X, FRAME_Y, FRAME_TOP = (X_H - .45, X_H + .64), (-.76, .24), 2.01      # clamp cell: post centres and top


def vertical_band(name, x, y, z, r, width, angle, lead):
    """Band heater round a vertical axis with a ceramic terminal at ``angle`` and its lead through the points ``lead``."""
    band = kit.ring(name, z - width / 2, z + width / 2, r, r + .007, (0, 0), M['heater'], segments=48)
    band.rotation_euler.y, band.location = -math.pi / 2, (x, y, 0)
    out = Vector((math.cos(angle), math.sin(angle), 0))
    at = lambda d, dz=0.0: Vector((x, y, z + dz)) + out * (r + d)
    terminal = kit.box(name + ' terminal', (0, 0, 0), (.030, .034, .030), M['ceramic'], bevel=.004)
    terminal.rotation_euler.z, terminal.location = angle, at(.020)
    return [band, terminal, kit.between(name + ' gland', at(.034), at(.050), .008, M['brass'], segments=10),
            kit.cable(name + ' lead', [at(.050), at(.080, .02), *lead], M['cable'], .0045)]


def fluid_cylinder(name, cap, end, r):
    """Fixed tie-rod cylinder body between two points, with square end caps and two ports; rods are built by the caller."""
    cap, end = Vector(cap), Vector(end)
    axis = (end - cap).normalized()
    side = Vector((0, 0, 1)) if abs(axis.z) < .5 else Vector((1, 0, 0))
    other = axis.cross(side)
    parts = [kit.between(name + ' barrel', cap, end, r, M['paint_accent'], segments=28)]
    for p, d in ((cap, 1), (end, -1)):
        block = [abs(v) * r * .5 + (1 - abs(v)) * r * 2.4 for v in axis]
        parts += [kit.box(name + ' cap', p + axis * d * r * .25, block, M['steel_dark'], bevel=.003),
                  kit.between(name + ' port', p + axis * d * r * .25, p + axis * d * r * .25 + side * r * 1.5, r * .24, M['brass'], segments=10)]
    for a in (-1, 1):
        for b in (-1, 1):
            offset = (side * a + other * b) * r * .98
            parts.append(kit.between(name + ' tie rod', cap + offset, end + offset, r * .10, M['steel'], segments=8))
    return parts


def split_window(panel, name):
    """Move the polycarbonate pane of a guard panel into its own object, so that a picture can be taken without it."""
    pane = panel.copy()
    pane.data = panel.data.copy()
    pane.name = pane.data.name = name
    bpy.context.collection.objects.link(pane)
    glass = panel.data.materials.find(M['glass'].name)
    for obj in (panel, pane):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.material_index == glass) != (obj is pane)], context='FACES')
        bm.to_mesh(obj.data)
        bm.free()
    return pane


ext = kit.single_screw_extruder('Extruder', D, 30, X_E, AX, M, FRAMES, 12, zones=3)   # 60 rpm; schema zone1-zone3

# Head: a flanged feed pipe into a 180 x 220 mm parison head with a 25 mm outlet. A split collar hangs the head on the
# support beam of the machine frame; the hydraulic actuator on top moves the mandrel for parison wall programming.
JUNCTION = Vector((X_H + .27, .165, Z_HEAD_TOP + .07))             # terminal box of the head heaters on the support beam
BEAM_Y, BEAM_Z = .23, AX - .03
head = [kit.cylinder('Adapter', (X_E + .06, 0, AX), .045, .12, 'X', M['steel'], segments=32),
        kit.tube_path('Head feed pipe', [(X_E + .12, 0, AX), (X_H - .14, 0, AX), (X_H - .09, 0, AX)], .035, M['steel']),
        kit.cylinder('Parison head', (X_H, 0, Z_HEAD_TOP - .11), .09, .22, 'Z', M['steel'], segments=48),
        kit.cylinder('Die bushing', (X_H, 0, Z_OUT + .01), .03, .02, 'Z', M['steel_dark'], segments=32),
        kit.cylinder('Head cover', (X_H, 0, Z_HEAD_TOP + .010), .096, .020, 'Z', M['steel_dark'], segments=48),
        kit.cylinder('Wall-thickness actuator rod', (X_H, 0, Z_HEAD_TOP + .06), .012, .10, 'Z', M['chrome'], segments=20),
        kit.cylinder('Actuator plate', (X_H, 0, Z_HEAD_TOP + .098), .062, .014, 'Z', M['steel'], segments=36),
        *fluid_cylinder('Wall-thickness actuator', (X_H, 0, Z_HEAD_TOP + .235), (X_H, 0, Z_HEAD_TOP + .105), .032),
        kit.cylinder('Actuator position sensor', (X_H, 0, Z_HEAD_TOP + .27), .011, .07, 'Z', M['stainless'], segments=16),
        kit.box('Actuator servo valve', (X_H - .062, 0, Z_HEAD_TOP + .17), (.044, .056, .07), M['black'], bevel=.004),
        kit.cable('Actuator sensor lead', [(X_H, 0, Z_HEAD_TOP + .305), (X_H + .02, .04, Z_HEAD_TOP + .34), (X_H + .15, .14, Z_HEAD_TOP + .22), JUNCTION], M['cable'], .004),
        kit.box('Head junction box', JUNCTION + Vector((0, .015, -.03)), (.13, .07, .10), M['paint_mid'], bevel=.005),
        kit.decal('hot', JUNCTION + Vector((0, -.020, -.03)), .10)]
for k in range(8):
    a = TAU * (k + .5) / 8
    head.append(kit.cap_screw('Head cover screw', (X_H + .080 * math.cos(a), .080 * math.sin(a), Z_HEAD_TOP + .026), 'Z', .012, 1, M['steel']))
for k in range(4):
    a = TAU * (k + .5) / 4
    head += [kit.cylinder('Actuator pillar', (X_H + .048 * math.cos(a), .048 * math.sin(a), Z_HEAD_TOP + .055), .007, .072, 'Z', M['steel'], segments=12),
             kit.between('Die centring screw', (X_H + .085 * math.cos(a), .085 * math.sin(a), Z_OUT + .026),
                         (X_H + .106 * math.cos(a), .106 * math.sin(a), Z_OUT + .026), .005, M['steel_dark'], segments=6)]
for k, z in enumerate((Z_HEAD_TOP - .05, Z_HEAD_TOP - .12, Z_HEAD_TOP - .19)):
    head += vertical_band('Head heater band', X_H, 0, z, .091, .04, math.radians(8 + 14 * k),
                          [(X_H + .23 + .02 * k, .09, z + .07), JUNCTION + Vector((-.03 + .03 * k, -.02, -.075))])
for x in (X_E + .19, X_E + .36):                    # feed pipe heaters either side of the bolted flange pair
    head.append(kit.heater_band('Feed pipe heater', x, .036, .10, M['heater'], M['ceramic'], (0, AX), angle=math.pi / 2 - .5,
                                lead=(x + .05, BEAM_Y - .02, BEAM_Z + .062)))
for dx in (-.008, .008):
    head.append(kit.cylinder('Feed pipe flange', (X_E + .275 + dx, 0, AX), .062, .014, 'X', M['steel_dark'], segments=36))
for k in range(6):
    a = TAU * k / 6
    head.append(kit.hexagon('Feed pipe flange bolt', (X_E + .275, .050 * math.cos(a), AX + .050 * math.sin(a)), .014, .050, 'X', M['steel']))
head += [kit.cylinder('Melt pressure probe', (X_E + .10, 0, AX + .085), .006, .09, 'Z', M['copper'], segments=12),
         kit.cable('Melt pressure lead', [(X_E + .10, 0, AX + .13), (X_E + .11, .04, AX + .18), (X_E + .15, .18, AX + .10), (X_E + .16, BEAM_Y - .02, BEAM_Z + .062)], M['cable'], .004)]
collar = kit.ring('Head collar', Z_HEAD_TOP - .098, Z_HEAD_TOP - .074, .0905, .114, (0, 0), M['paint_dark'], segments=48)
collar.rotation_euler.y, collar.location = -math.pi / 2, (X_H, 0, 0)
head.append(collar)
for dx in (-.075, .075):                            # collar arms onto the beam, with a stiffener under each
    head += [kit.box('Head collar arm', (X_H + dx, .135, Z_HEAD_TOP - .086), (.022, .11, .024), M['paint_dark'], bevel=.003),
             kit.plate('Head collar stiffener', [(X_H + dx, .182, Z_HEAD_TOP - .098), (X_H + dx, .182, Z_HEAD_TOP - .165), (X_H + dx, .118, Z_HEAD_TOP - .098)], .012, M['paint_dark'])]
kit.join(head, 'ParisonHead')

# Parison: hangs from the outlet; the owner sits at the outlet and scales along -Z
parison = kit.empty('ParisonLength', (X_H, 0, Z_OUT), group='parison')
tube = kit.ring('HollowParison', -PARISON_L, 0, PARISON_R - .002, PARISON_R, (0, 0), M['polymer'], segments=32)
tube.rotation_euler.y = -math.pi / 2                # local X (length) -> world -Z
tube.parent = parison
for frame in range(FRAMES + 1):                     # continuous growth, one parison length per cycle; cut at t = 0
    t = frame / FPS
    parison.scale = (1, 1, max(.001, t / LOOP)) if frame < FRAMES else (1, 1, 1)
    parison.keyframe_insert('scale', frame=frame)

# Shuttle carriage: closed base with two profile rails, carriage, clamp end plates, cylinders and the two mould halves
BASE_TOP = .685
base = kit.machine_base('Clamp base', X_H - .40, X_H + .40, -.44, .62, BASE_TOP, M)
for dx in (-.25, .25):
    base += [kit.box('Shuttle rail', (X_H + dx, -.125, BASE_TOP + .019), (.030, .65, .038), M['steel'], bevel=.003),
             kit.box('Shuttle rail end stop', (X_H + dx, .212, BASE_TOP + .022), (.05, .02, .044), M['rubber'], bevel=.003)]
# Shuttle cylinder (y .18-.55) on the base behind the carriage. Its rod is fixed to a clevis under the carriage plate
# (y .15) and runs out by the 300 mm stroke while the carriage travels to the blow station.
base += fluid_cylinder('Shuttle cylinder', (X_H, .55, .725), (X_H, .18, .725), .028)
CHAIN_X = X_H + .13                                 # energy chain: the carriage draws it out of a tray on the base
base += [kit.box('Energy chain tray', (CHAIN_X + d, .40, BASE_TOP + .030), (.004, .42, .060), M['stainless'], bevel=0) for d in (-.036, .036)]
base += [kit.box('Energy chain tray cover', (CHAIN_X, .46, BASE_TOP + .062), (.076, .30, .004), M['stainless'], bevel=0)]
for dx in (-.012, .012):                            # shuttle cylinder hoses to the power unit
    base.append(kit.cable('Shuttle cylinder hose', [(X_H, .543 if dx > 0 else .187, .77), (X_H - .05, .50 + dx, .83), (X_H - .10, .60 + dx, .80), (X_H - .12 + dx * 2, .70, .62)], M['rubber'], .008))
kit.join(base, 'ClampBase')
carriage = kit.empty('ShuttleCarriage', (0, 0, 0), group='shuttle')
z_m = MOULD_TOP - MOULD_H / 2
frame_parts = [kit.box('Carriage plate', (X_H, 0, .76), (.76, .32, .03), M['paint_mid'], bevel=.005),
               kit.box('Shuttle rod clevis', (X_H, .15, .725), (.05, .03, .05), M['steel_dark']),
               kit.box('Clamp valve block', (X_H, .135, .80), (.18, .055, .05), M['steel'], bevel=.004)]
for dx in (-.25, .25):                              # runner blocks straddle the rails
    for y in (-.115, .115):
        frame_parts += [kit.box('Runner block', (X_H + dx, y, .7365), (.07, .10, .021), M['steel_dark'], bevel=.003)]
        frame_parts += [kit.box('Runner block side', (X_H + dx + d, y, .713), (.016, .10, .032), M['steel_dark'], bevel=.003) for d in (-.027, .027)]
for k in range(3):
    frame_parts += [kit.box('Clamp valve', (X_H - .055 + .055 * k, .135, .848), (.036, .050, .046), M['black'], bevel=.004),
                    kit.box('Clamp valve coil', (X_H - .055 + .055 * k, .100, .850), (.026, .022, .030), M['paint_accent'], bevel=.003)]
frame_parts += [kit.box('Energy chain link', (CHAIN_X, .19 + .024 * k, BASE_TOP + .028), (.056, .021, .036), M['black'], bevel=.003) for k in range(14)]
kit.reparent(kit.cylinder('Shuttle cylinder rod', (X_H, .325, .725), .012, .35, 'Y', M['chrome']), carriage)
# Clamp cylinders sit on the outer faces of the end plates; each rod passes through its plate to a clevis on the
# platen and rides with that mould half (parented below), so the 80 mm stroke shows and the rod stays in its body.
CLAMP_TOP = MOULD_TOP - .010                        # below the knife, which works between the outlet and the mould
clamp_rods = {}
for side in (-1, 1):
    plate_x = X_H + side * .26
    frame_parts += [kit.box('Clamp end plate', (plate_x, 0, (.775 + CLAMP_TOP) / 2), (.05, .30, CLAMP_TOP - .775), M['cast'], bevel=.008, segments=2),
                    kit.box('Clamp end plate foot', (X_H + side * .31, 0, .785), (.13, .30, .022), M['cast'], bevel=.004),
                    kit.box('Clamp cylinder flange', (X_H + side * .292, 0, z_m), (.014, .118, .118), M['steel_dark'], bevel=.003)]
    for y in (-.12, .12):
        frame_parts.append(kit.plate('Clamp end plate gusset', [(X_H + side * .284, y, .79), (X_H + side * .37, y, .79), (X_H + side * .37, y, .82), (X_H + side * .284, y, 1.10)], .016, M['cast']))
        for z in (-.048, .048):
            frame_parts.append(kit.hexagon('Clamp flange bolt', (X_H + side * .302, y * .4, z_m + z), .016, .010, 'X', M['steel']))
    body, clamp_rods[side] = kit.hydraulic_cylinder('Clamp cylinder', (X_H + side * .43, 0, z_m), (X_H + side * .285, 0, z_m), .035, .016, M,
                                                    rod_length=.16, rod_inset=.02)
    frame_parts.append(body)
    for k, dx in enumerate((.2995, .4155)):         # both cylinder ports, down the back of the plate to the valve block
        port = Vector((X_H + side * dx, 0, z_m + .058))
        frame_parts += [kit.hexagon('Clamp hose fitting', port, .020, .014, 'Z', M['steel']),
                        kit.tube_path('Clamp hose', [port, port + Vector((0, .035, .022)), (port.x, .14 + .02 * k, z_m + .02), (X_H + side * (.33 - .02 * k), .175, 1.02),
                                                 (X_H + side * (.17 + .02 * k), .180, .85), (X_H + side * .085, .15, .795 + .018 * k)], .0085, M['rubber'], bevel_resolution=2)]
for dy in (-.12, .12):
    for dz in (-.07, .07):
        frame_parts.append(kit.cylinder('Clamp guide rod', (X_H, dy, z_m + dz), .010, .60, 'X', M['chrome'], segments=16))
        frame_parts += [kit.hexagon('Clamp guide rod nut', (X_H + side * .293, dy, z_m + dz), .032, .016, 'X', M['steel']) for side in (-1, 1)]
frame_parts += [kit.decal('crush', (X_H - .26, -.1505, .90), .045), kit.decal('crush', (X_H + .26, -.1505, .90), .045)]
carriage_body = kit.join(frame_parts, 'ShuttleCarriage_body')
kit.reparent(carriage_body, carriage)


def lathe(name, radius_of, heights, z0, center, mat, inner=None):
    """Closed lathe mesh around a vertical axis through ``center`` (x, y)."""
    bm = bmesh.new()
    rings = [[bm.verts.new((center[0] + radius_of(h) * math.cos(TAU * i / 40), center[1] + radius_of(h) * math.sin(TAU * i / 40), z0 + h))
              for i in range(40)] for h in heights]
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(40):
            j = (i + 1) % 40
            bm.faces.new((r0[i], r0[j], r1[j], r1[i])).smooth = True
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return kit._finish(name, bm, mat)


heights = [BOTTLE_H * i / 36 for i in range(37)]
for side, name in ((-1, 'MoldLeft'), (1, 'MoldRight')):
    owner = kit.empty(name, (0, 0, 0), carriage, group='mold')
    kit.reparent(clamp_rods[side], owner)
    x0, x1 = (X_H - MOULD_HALF, X_H) if side < 0 else (X_H, X_H + MOULD_HALF)
    half = kit.box(name + '_block', ((x0 + x1) / 2, 0, z_m), (MOULD_HALF - .001, MOULD_W, MOULD_H), M['cast'], bevel=.003)
    cavity = lathe(name + ' cavity', lambda h: bottle_radius(h) + .0008, heights, BOTTLE_TOP - BOTTLE_H, (X_H, 0), M['section'])
    front = kit.box('front cut', ((x0 + x1) / 2, -MOULD_W / 4 - .005, z_m), (MOULD_HALF + .01, MOULD_W / 2 + .01, MOULD_H + .02), M['section'], bevel=0)
    kit.subtract(half, [cavity, front])
    platen_x, back_x = X_H + side * (MOULD_HALF + .02), X_H + side * (MOULD_HALF + .035)
    parts = [half, kit.box(name + ' platen', (platen_x, 0, z_m - .015), (.03, .30, .23), M['steel_dark'], bevel=.004),
             kit.box(name + ' rod clevis', (X_H + side * (MOULD_HALF + .045), 0, z_m), (.02, .05, .05), M['steel_dark'], bevel=.003),
             kit.box(name + ' water manifold', (platen_x, .158, z_m - .02), (.028, .016, .17), M['brass'], bevel=.003)]
    for y in (-.12, .12):                           # guide bushings and mould clamps
        parts += [kit.ring(name + ' bushing', back_x - .002, back_x + .008, .0105, .018, (y, z_m + dz), M['brass'], segments=20) for dz in (-.07, .07)]
        parts += [kit.cap_screw(name + ' mould screw', (back_x + side * .004, y * .55, z_m + dz), 'X', .012, side, M['steel']) for dz in (-.08, .05)]
    for z, key in ((z_m - .055, 'hose_blue'), (z_m + .035, 'hose_red')):        # cooling water loops ride with the half
        fitting = Vector((X_H + side * (MOULD_HALF - .03), MOULD_W / 2 + .008, z))
        parts += [kit.cylinder(name + ' water fitting', fitting, .008, .018, 'Y', M['brass'], segments=14),
                  kit.cable(name + ' water hose', [fitting, fitting + Vector((0, .040, .004)), (platen_x - side * .010, .185, z + .02), (platen_x, .166, z + .012)], M[key], .007)]
    kit.reparent(kit.join(parts, name + '_body'), owner)
    for frame in range(FRAMES + 1):
        t = frame / FPS
        opening = smooth(t, *TIMELINE['pin_out_open']) - smooth(t, *TIMELINE['capture'])
        owner.location.x = side * OPEN * opening
        owner.keyframe_insert('location', index=0, frame=frame)
for frame in range(FRAMES + 1):
    t = frame / FPS
    away = smooth(t, *TIMELINE['cut_shuttle']) - smooth(t, *TIMELINE['return'])
    carriage.location.y = -SHUTTLE * away
    carriage.keyframe_insert('location', index=1, frame=frame)

# Knife at the head cuts the parison between the outlet and the mould top at t = 0
Z_KNIFE = (Z_OUT + MOULD_TOP) / 2
knife = kit.empty('ParisonKnife', (X_H - .10, 0, Z_KNIFE), group='shuttle')
kit.join([kit.box('Knife blade', (.0425, 0, 0), (.085, .03, .003), M['chrome'], bevel=0),
          kit.box('Knife arm', (-.03, 0, 0), (.08, .02, .015), M['steel_dark']),
          kit.cylinder('Knife rod', (-.12, 0, 0), .004, .12, 'X', M['chrome'], segments=12)], 'ParisonKnife_body').parent = knife
# The knife cylinder hangs under the feed pipe on an arm from the head support beam; its rod keeps 30 mm in the body.
kit.join([*fluid_cylinder('Knife cylinder', (X_H - .33, 0, Z_KNIFE), (X_H - .17, 0, Z_KNIFE), .0085),
          kit.box('Knife cylinder arm', (X_H - .26, .105, Z_KNIFE + .018), (.05, .25, .012), M['paint_dark'], bevel=.002),
          kit.box('Knife cylinder hanger', (X_H - .26, BEAM_Y, (Z_KNIFE + .012 + BEAM_Z - .06) / 2), (.05, .012, BEAM_Z - .06 - Z_KNIFE - .012), M['paint_dark'], bevel=.002),
          kit.cable('Knife air tube', [(X_H - .315, 0, Z_KNIFE + .012), (X_H - .33, .03, Z_KNIFE + .06), (X_H - .32, .16, BEAM_Z - .02), (X_H - .31, .178, BEAM_Z + .02)], M['hose_blue'], .004)],
         'KnifeCylinder')
for frame in range(FRAMES + 1):
    t = frame / FPS
    sweep = smooth(t, 0.0, .15) - smooth(t, .15, .40)
    knife.location.x = X_H - .10 + .08 * sweep
    knife.keyframe_insert('location', index=0, frame=frame)

# Blow station: pin unit above the station, 50 mm stroke into the neck
pin = kit.empty('BlowPin', (0, 0, 0), group='pin')
# The piston rod continues the stem through the bridge into the pin cylinder (PIN_UP + .24 to + .42) at both ends
# of the stroke.
pin_parts = [kit.cylinder('BlowPinStem', (X_H, -SHUTTLE, PIN_UP + .06), .009, .12, 'Z', M['chrome'], segments=16),
             kit.cylinder('Blow pin piston rod', (X_H, -SHUTTLE, PIN_UP + .22), .007, .20, 'Z', M['chrome'], segments=16),
             kit.cylinder('Blow pin calibrating sleeve', (X_H, -SHUTTLE, PIN_UP + .005), NECK_R - .001, .01, 'Z', M['steel'], segments=24)]
kit.reparent(kit.join(pin_parts, 'BlowPin_body'), pin)
for frame in range(FRAMES + 1):
    t = frame / FPS
    pin.location.z = -PIN_STROKE * (smooth(t, *TIMELINE['pin_in']) - smooth(t, 7.0, 7.25))
    pin.keyframe_insert('location', index=2, frame=frame)
# The station hangs from a cross beam of the machine frame, clear of the shuttling clamp.
BRIDGE_Z = PIN_UP + .22
station = [kit.box('Blow station bridge', (X_H, -SHUTTLE, BRIDGE_Z), (.40, .11, .035), M['steel_dark'], bevel=.005),
           *fluid_cylinder('Pin cylinder', (X_H, -SHUTTLE, PIN_UP + .42), (X_H, -SHUTTLE, PIN_UP + .24), .025),
           kit.cylinder('Pin rod gland', (X_H, -SHUTTLE, BRIDGE_Z - .024), .018, .016, 'Z', M['brass'], segments=20),
           kit.hexagon('Blow air fitting', (X_H, -SHUTTLE, PIN_UP + .43), .026, .022, 'Z', M['brass']),
           kit.decal('crush', (X_H + .11, -SHUTTLE - .0555, BRIDGE_Z), .06)]
for dx in (-.17, .17):
    station += [kit.box('Blow station hanger', (X_H + dx, -SHUTTLE, (BRIDGE_Z + .017 + FRAME_TOP - .08) / 2), (.05, .06, FRAME_TOP - .08 - BRIDGE_Z - .017), M['paint_mid'], bevel=.004),
                kit.box('Blow station hanger flange', (X_H + dx, -SHUTTLE, FRAME_TOP - .087), (.10, .10, .012), M['paint_mid'], bevel=.002)]
    station += [kit.hexagon('Blow station bolt', (X_H + dx * f, -SHUTTLE + y, BRIDGE_Z - .021), .015, .009, 'Z', M['steel']) for f in (.93, 1.07) for y in (-.035, .035)]
for z in (PIN_UP + .27, PIN_UP + .39):              # end-position switches
    station += [kit.box('Pin position switch', (X_H + .034, -SHUTTLE - .010, z), (.012, .014, .026), M['black'], bevel=.002),
                kit.cable('Pin switch lead', [(X_H + .040, -SHUTTLE - .010, z), (X_H + .075, -SHUTTLE, z + .03), (X_H + .11, -SHUTTLE + .02, PIN_UP + .46), (X_H + .143, -SHUTTLE + .02, PIN_UP + .50)], M['cable'], .003)]
kit.join(station, 'BlowStation')

# Formed bottle: rides in the mould; its shape key morphs the captured parison into the container
inflated = kit.empty('InflatedBody', (X_H, 0, BOTTLE_TOP - BOTTLE_H), carriage, group='inflate')
# Basis: the captured 25 mm parison over the bottle height; shape key "Inflated": the container profile.
bottle = lathe('FormedBottle', lambda h: PARISON_R, heights, 0, (0, 0), M['bottle'])
bottle.shape_key_add(name='Basis')
key = bottle.shape_key_add(name='Inflated')
for point in key.data:
    r = math.hypot(point.co.x, point.co.y)
    if r > 1e-6:
        scale = bottle_radius(point.co.z) / r
        point.co.x, point.co.y = point.co.x * scale, point.co.y * scale
bottle.parent = inflated
for name, z0, z1 in (('FlashTop', BOTTLE_H, BOTTLE_H + .02), ('FlashBottom', -.018, 0)):
    flash = kit.box(name, (0, 0, (z0 + z1) / 2), (.012, .03 if name == 'FlashBottom' else .02, z1 - z0), M['flash'], bevel=0)
    flash.parent = inflated
key = bottle.data.shape_keys.key_blocks['Inflated']
for frame in range(FRAMES + 1):
    t = frame / FPS
    key.value = smooth(t, *TIMELINE['inflate']) if t < TIMELINE['take_out'][0] else 1.0
    key.keyframe_insert('value', frame=frame)
    inflated.scale = (1, 1, 1) if t < TIMELINE['take_out'][0] else (.001, .001, .001)
    inflated.keyframe_insert('scale', frame=frame)
inflated['motion_group'] = 'inflate'
bottle['motion_group'] = 'inflate'

# Take-out: the bottle drops onto the conveyor and runs to the deflashing station
release_from = STATION + Vector((0, 0, BOTTLE_TOP - BOTTLE_H))
release_to = Vector((X_H, -SHUTTLE - .26, CONVEYOR_Z + .018))
release_end = Vector((X_H + .85, -SHUTTLE - .26, CONVEYOR_Z + .018))
released = kit.empty('ReleasedBottle', release_from, group='release')
copy = lathe('ReleasedBottleMesh', bottle_radius, heights, 0, (0, 0), M['bottle'])
copy.parent = released
for name, z0, z1 in (('ReleasedFlashTop', BOTTLE_H, BOTTLE_H + .02), ('ReleasedFlashBottom', -.018, 0)):
    kit.box(name, (0, 0, (z0 + z1) / 2), (.012, .02, z1 - z0), M['flash'], bevel=0).parent = released
for frame in range(FRAMES + 1):
    t = frame / FPS
    a, b = TIMELINE['take_out']
    if t < a:
        released.location, released.scale = release_from, (.001, .001, .001)
    elif t <= b:
        released.location, released.scale = release_from.lerp(release_to, smooth(t, a, b)), (1, 1, 1)
    else:
        f = min(1.0, (t - b) / (LOOP - .1 - b))
        released.location, released.scale = release_to.lerp(release_end, f), ((1, 1, 1) if t < LOOP - .1 else (.001, .001, .001))
    released.keyframe_insert('location', frame=frame)
    released.keyframe_insert('scale', frame=frame)
Y_BELT, X_TRIM = -SHUTTLE - .26, X_H + .91
chute = [kit.box('Take-out chute', (0, 0, 0), (.13, .13, .003), M['steel_dark'], bevel=0)]
chute += [kit.box('Take-out chute lip', (d, 0, .012), (.003, .13, .024), M['steel_dark'], bevel=0) for d in (-.065, .065)]
chute = kit.join(chute, 'Take-out chute')           # parallel to the bottle's path, just under its base
drop = math.atan2(release_from.z - release_to.z, release_from.y - release_to.y)
chute.location, chute.rotation_euler.x = (X_H, Y_BELT + .095, CONVEYOR_Z + .018 + .095 * math.tan(drop) - .046), drop
x0, x1 = X_H - .10, X_H + 1.06
conveyor = [chute, kit.box('Conveyor belt', ((x0 + x1) / 2, Y_BELT, CONVEYOR_Z - .003), (x1 - x0, .136, .006), M['black'], bevel=0),
            kit.box('Conveyor belt return', ((x0 + x1) / 2, Y_BELT, CONVEYOR_Z - .051), (x1 - x0, .136, .004), M['black'], bevel=0),
            kit.box('Conveyor slide bed', ((x0 + x1) / 2, Y_BELT, CONVEYOR_Z - .012), (x1 - x0 - .05, .15, .008), M['stainless'], bevel=0)]
for x in (x0, x1):
    conveyor.append(kit.cylinder('Conveyor drum', (x, Y_BELT, CONVEYOR_Z - .027), .026, .14, 'Y', M['black'], segments=24))
for side in (-1, 1):                                # aluminium side rails, bearings and bottle guides
    rail_y = Y_BELT + side * .080
    conveyor += [kit.box('Conveyor side rail', ((x0 + x1) / 2, rail_y, CONVEYOR_Z - .030), (x1 - x0 + .06, .012, .056), M['stainless'], bevel=.002),
                 kit.box('Conveyor rail slot', ((x0 + x1) / 2, rail_y + side * .0062, CONVEYOR_Z - .030), (x1 - x0 + .05, .001, .008), M['black'], bevel=0),
                 kit.cylinder('Conveyor guide rail', ((x0 + .30 + X_TRIM - .12) / 2, Y_BELT + side * .050, CONVEYOR_Z + .055), .005, X_TRIM - .42 - x0, 'X', M['steel'], segments=12)]
    conveyor += [kit.box('Conveyor drum bearing', (x, rail_y + side * .010, CONVEYOR_Z - .027), (.05, .014, .044), M['cast'], bevel=.004) for x in (x0, x1)]
    for x in (x0 + .32, (x0 + X_TRIM + .18) / 2, X_TRIM - .14):
        conveyor += [kit.between('Guide rail post', (x, rail_y, CONVEYOR_Z - .01), (x, rail_y, CONVEYOR_Z + .055), .005, M['steel'], segments=10),
                     kit.between('Guide rail clamp', (x, rail_y, CONVEYOR_Z + .055), (x, Y_BELT + side * .050, CONVEYOR_Z + .055), .004, M['steel'], segments=10)]
conveyor += kit.stand('Conveyor stand', x0 + .08, X_TRIM - .24, Y_BELT - .06, Y_BELT + .06, CONVEYOR_Z - .059, M, front_tie=True)
geared = kit.motor('Conveyor gearmotor', (0, 0, 0), .042, .13, 1, M)
geared.rotation_euler.z, geared.location = -math.pi / 2, (x1, Y_BELT + .225, CONVEYOR_Z - .027)
conveyor += [geared, kit.box('Conveyor gear head', (x1, Y_BELT + .118, CONVEYOR_Z - .027), (.08, .06, .08), M['cast'], bevel=.008, segments=2)]
# Deflashing and leak-test station over the belt: hood with an entry tunnel, trim cylinder and test head, on a closed base;
# the trimmed flash slides down a chute at the back into a bin.
hood = (Y_BELT - .13, Y_BELT + .13)
conveyor += kit.machine_base('Deflashing base', X_TRIM - .16, X_TRIM + .17, hood[0] - .01, hood[1] - .035, CONVEYOR_Z - .060, M)
conveyor += [kit.span_box('Deflashing station', (X_TRIM - .12, hood[0], CONVEYOR_Z), (X_TRIM + .13, hood[1], CONVEYOR_Z + .32), M['paint'], bevel=.010),
             kit.box('Deflashing tunnel', (X_TRIM - .121, Y_BELT, CONVEYOR_Z + .125), (.004, .12, .25), M['black'], bevel=0),
             kit.box('Deflashing tunnel lip', (X_TRIM - .128, Y_BELT, CONVEYOR_Z + .257), (.020, .15, .014), M['steel'], bevel=.002),
             kit.box('Deflashing window frame', (X_TRIM - .01, hood[0] - .003, CONVEYOR_Z + .165), (.17, .010, .20), M['black'], bevel=.003),
             kit.box('Deflashing window', (X_TRIM - .01, hood[0] - .009, CONVEYOR_Z + .165), (.145, .004, .175), M['smoked'], bevel=0),
             kit.box('Deflashing window back', (X_TRIM - .01, hood[0] - .0085, CONVEYOR_Z + .165), (.143, .001, .173), M['paint_dark'], bevel=0),
             kit.box('Station controller', (X_TRIM + .095, hood[0] - .006, CONVEYOR_Z + .21), (.045, .014, .09), M['black'], bevel=.003),
             kit.decal('crush', (X_TRIM - .01, hood[0] - .0005, CONVEYOR_Z + .035), .10),
             *fluid_cylinder('Trim cylinder', (X_TRIM - .05, Y_BELT, CONVEYOR_Z + .47), (X_TRIM - .05, Y_BELT, CONVEYOR_Z + .32), .024),
             *fluid_cylinder('Leak test cylinder', (X_TRIM + .06, Y_BELT, CONVEYOR_Z + .43), (X_TRIM + .06, Y_BELT, CONVEYOR_Z + .32), .017),
             kit.plate('Flash chute', [(X_TRIM - .07, hood[1], CONVEYOR_Z - .02), (X_TRIM + .07, hood[1], CONVEYOR_Z - .02), (X_TRIM + .07, hood[1] + .20, .58), (X_TRIM - .07, hood[1] + .20, .58)], .004, M['stainless'])]
for k, key in enumerate(('lamp_green', 'estop')):
    conveyor.append(kit.cylinder('Station button', (X_TRIM + .095, hood[0] - .016, CONVEYOR_Z + .225 - .035 * k), .010, .008, 'Y', M[key], segments=16))
for dx, top in ((-.05, .47), (.06, .43)):           # air tubes of the two cylinders
    conveyor.append(kit.cable('Station air tube', [(X_TRIM + dx + .03, Y_BELT, CONVEYOR_Z + top - .006), (X_TRIM + dx + .07, Y_BELT + .02, CONVEYOR_Z + top + .02),
                                                   (X_TRIM + .10, Y_BELT + .11, CONVEYOR_Z + .40), (X_TRIM + .09, hood[1] - .01, CONVEYOR_Z + .318)], M['hose_blue'], .004))
bin_y = hood[1] + .30
conveyor += [kit.box('Flash bin', (X_TRIM + dx, bin_y + dy, z), size, M['paint_mid'], bevel=.003)
             for dx, dy, z, size in ((-.17, 0, .33, (.012, .34, .46)), (.17, 0, .33, (.012, .34, .46)), (0, -.17, .33, (.34, .012, .46)),
                                     (0, .17, .33, (.34, .012, .46)), (0, 0, .11, (.34, .34, .02)))]
for dx in (-.13, .13):
    conveyor += [kit.cylinder('Flash bin castor', (X_TRIM + dx, bin_y + dy, .045), .045, .028, 'Y', M['rubber'], segments=18) for dy in (-.13, .13)]
    conveyor += [kit.box('Flash bin castor fork', (X_TRIM + dx, bin_y + dy, .085), (.04, .04, .03), M['steel'], bevel=.003) for dy in (-.13, .13)]
kit.join(conveyor, 'ConveyorAndDeflash')

# Machine frame: four welded posts round the clamp cell, the beam that carries the head and the cross beam of the blow
# station, sheet covers below, and polycarbonate guards with an interlocked door toward the operator.
(fx0, fx1), (fy0, fy1), post = FRAME_X, FRAME_Y, .08
cell = []
for x in FRAME_X:
    for y in FRAME_Y:
        cell += [kit.box('Frame post', (x, y, (.016 + FRAME_TOP) / 2), (post, post, FRAME_TOP - .016), M['paint_mid'], bevel=.006, segments=2),
                 kit.box('Frame foot plate', (x, y, .010), (.16, .16, .020), M['paint_mid'], bevel=.003)]
        cell += [kit.hexagon('Frame anchor', (x + dx, y + dy, .027), .022, .014, 'Z', M['steel']) for dx in (-.058, .058) for dy in (-.058, .058)]
    cell.append(kit.box('Frame side beam', (x, (fy0 + fy1) / 2, FRAME_TOP - .04), (post, fy1 - fy0 - post, post), M['paint_mid'], bevel=.005))
for y in (*FRAME_Y, -SHUTTLE):
    cell.append(kit.box('Frame cross beam', ((fx0 + fx1) / 2, y, FRAME_TOP - .04), (fx1 - fx0 - post, post, post), M['paint_mid'], bevel=.005))
cell += [kit.box('Head support beam', ((fx0 + fx1) / 2, BEAM_Y, BEAM_Z), (fx1 - fx0 - post, .09, .12), M['paint_mid'], bevel=.006),
         kit.box('Head heater raceway', (X_H - .16, BEAM_Y - .02, BEAM_Z + .075), (.42, .045, .030), M['stainless'], bevel=.002)]
for x, d in ((fx0 + post / 2, 1), (fx1 - post / 2, -1)):
    cell.append(kit.plate('Head beam gusset', [(x, BEAM_Y, BEAM_Z - .06), (x + d * .10, BEAM_Y, BEAM_Z - .06), (x, BEAM_Y, BEAM_Z - .18)], .012, M['paint_mid']))
    for y in FRAME_Y:
        cell.append(kit.plate('Frame gusset', [(x, y, FRAME_TOP - .08), (x + d * .12, y, FRAME_TOP - .08), (x, y, FRAME_TOP - .20)], .010, M['paint_mid']))
door = kit.guard_panel('Clamp door', fx0 + post / 2 + .008, fx1 - post / 2 - .008, .87, FRAME_TOP - .09, fy0, M, handle=True, label='crush')
door_window = split_window(door, 'Clamp door window')
cell += [door, kit.louvre_panel('Frame cover', fx0 + post / 2 + .01, fx1 - post / 2 - .01, .12, .70, fy0 + .01, M, slots=10, side=-1),
         kit.box('Frame lower rail', ((fx0 + fx1) / 2, fy0, .10), (fx1 - fx0 - post, .05, .04), M['paint_mid'], bevel=.003),
         kit.box('Frame sill', ((fx0 + fx1) / 2, fy0, .715), (fx1 - fx0 - post, .05, .03), M['paint_mid'], bevel=.003),
         kit.decal('plate_press', (fx0, fy0 - post / 2 - .0005, 1.42), .066), kit.decal('general', (fx1, fy0 - post / 2 - .0005, 1.86), .070),
         *kit.button_box('Clamp push buttons', fx1, fy0 - post / 2 - .058, 1.42, M)]
right = kit.guard_panel('Clamp side guard', -(fy1 - fy0 - post) / 2 + .005, (fy1 - fy0 - post) / 2 - .005, 1.17, FRAME_TOP - .09, 0, M)
right.rotation_euler.z, right.location = -math.pi / 2, (fx1, (fy0 + fy1) / 2, 0)
cell.append(right)                                  # the conveyor leaves through the gap below it
kit.join(cell, 'MachineFrame')

# Pneumatic panel on the right-hand post: service unit, blow pressure regulator, valve island and tubes to the station
px, py, pz = fx1 + .21, fy0 - .03, 1.56
air = [kit.box('Valve panel', (px, py + .012, pz), (.30, .008, .46), M['paint'], bevel=.002),
       *[kit.box('Valve panel bracket', (fx1 + .055, py + .020, pz + dz), (.05, .010, .04), M['steel_dark'], bevel=.002) for dz in (-.17, .17)],
       kit.box('Valve island', (px + .015, py - .012, pz - .13), (.19, .042, .035), M['steel_dark'], bevel=.003),
       kit.box('Valve island terminal', (px - .105, py - .017, pz - .115), (.045, .052, .075), M['black'], bevel=.003),
       *[kit.box('Valve island valve', (px - .058 + .029 * k, py - .020, pz - .092), (.024, .050, .055), M['paint_mid' if k % 2 else 'black'], bevel=.003) for k in range(6)],
       *[kit.cylinder('Valve lamp', (px - .058 + .029 * k, py - .046, pz - .080), .004, .004, 'Y', M['lamp_green' if k < 4 else 'lamp_amber'], segments=10) for k in range(6)],
       kit.box('Service unit head', (px, py - .018, pz + .115), (.20, .050, .030), M['paint_dark'], bevel=.004)]
for dx, key in ((-.065, 'smoked'), (0, 'smoked'), (.065, 'paint_dark')):
    air.append(kit.cylinder('Service unit bowl', (px + dx, py - .018, pz + .065), .022, .070, 'Z', M[key], segments=20, radius2=.024))
    air.append(kit.cylinder('Service unit knob', (px + dx, py - .018, pz + .145), .015, .030, 'Z', M['black'], segments=16))
for dx, dz in ((-.09, .19), (.03, .19)):
    air += [kit.cylinder('Air gauge', (px + dx, py - .004, pz + dz), .026, .024, 'Y', M['black'], segments=24), kit.decal('gauge_bar', (px + dx, py - .0165, pz + dz), .046)]
# supply from the compressed-air main of the pipe rack (y 1.80), over the water mains
air += kit.pipe_run('Air supply pipe', [(px + .13, py - .018, pz + .115), (px + .13, py + .20, pz + .115), (px + .13, py + .20, 2.10), (px + .13, 1.80, 2.10), (px + .13, 1.80, 2.0)],
                    .010, M['stainless'], M)
air += kit.ball_valve('Air supply valve', (px + .13, py + .20, pz + .36), .010, 'Z', M, 'estop_base')
air.append(kit.cable('Blow air hose', [(X_H, -SHUTTLE, PIN_UP + .44), (X_H + .02, -SHUTTLE - .02, PIN_UP + .52), (X_H + .20, -SHUTTLE - .10, PIN_UP + .53), (fx1 - .06, fy0 + .14, PIN_UP + .50),
                                       (fx1 + .10, fy0 + .05, pz + .30), (px - .09, py + .035, pz + .22), (px - .09, py + .012, pz + .14)], M['hose_blue'], .009))
for k in range(4):                                  # bundled tubes from the valve island into the frame
    air.append(kit.cable('Valve tube', [(px - .058 + .029 * k, py - .012, pz - .148), (px - .060 + .026 * k, py - .016, pz - .21 - .008 * k), (fx1 + .075, py + .03, pz - .25 - .010 * k), (fx1 + .042, py + .05, pz - .22 - .010 * k)],
                         M['hose_blue' if k % 2 else 'black'], .003))
kit.join(air, 'PneumaticPanel')

# Hydraulic power unit behind the clamp: tank, motor and pump, valve stack, accumulator and the pressure and return hoses
hx, hy = X_H + .05, 1.10
tank = [kit.span_box('Oil tank', (hx - .38, hy - .24, .10), (hx + .38, hy + .24, .50), M['paint_accent'], bevel=.010),
        kit.box('Oil tank lid', (hx, hy, .508), (.80, .52, .016), M['paint_dark'], bevel=.003),
        kit.motor('Pump motor', (hx - .14, hy + .04, .652), .095, .24, 1, M, feet=True),
        kit.cylinder('Pump bell housing', (hx + .035, hy + .04, .652), .080, .07, 'X', M['cast'], segments=32),
        kit.cylinder('Pump', (hx + .115, hy + .04, .652), .055, .09, 'X', M['cast'], segments=28),
        kit.box('Pump foot', (hx + .035, hy + .04, .545), (.06, .16, .058), M['cast'], bevel=.004),
        kit.box('Valve stack', (hx + .27, hy - .10, .57), (.16, .12, .11), M['steel'], bevel=.004),
        kit.cylinder('Accumulator', (hx + .31, hy + .14, .72), .055, .34, 'Z', M['paint_accent'], segments=28),
        kit.cylinder('Accumulator head', (hx + .31, hy + .14, .905), .055, .04, 'Z', M['paint_accent'], segments=28, radius2=.022),
        kit.box('Accumulator clamp', (hx + .31, hy + .19, .74), (.13, .02, .04), M['steel'], bevel=.002),
        kit.box('Oil level gauge', (hx + .31, hy - .243, .32), (.026, .010, .14), M['smoked'], bevel=.002),
        kit.cylinder('Oil filler cap', (hx - .30, hy - .16, .535), .032, .040, 'Z', M['black'], segments=20),
        kit.cylinder('Return filter', (hx + .10, hy - .15, .565), .042, .10, 'Z', M['black'], segments=24),
        kit.cylinder('System pressure gauge', (hx + .27, hy - .168, .66), .030, .018, 'Y', M['black'], segments=24),
        kit.cylinder('Gauge stem', (hx + .27, hy - .15, .635), .006, .03, 'Z', M['brass'], segments=10),
        kit.decal('gauge_bar', (hx + .27, hy - .1775, .66), .054), kit.decal('general', (hx - .20, hy - .2405, .40), .12)]
for k in range(3):
    tank += [kit.box('Directional valve', (hx + .22 + .05 * k, hy - .10, .650), (.038, .10, .050), M['black'], bevel=.004),
             kit.box('Valve solenoid', (hx + .22 + .05 * k, hy - .035, .650), (.032, .040, .036), M['paint_mid'], bevel=.003)]
for dx in (-.32, .32):
    tank += [kit.box('Tank foot', (hx + dx, hy, .05), (.06, .46, .10), M['paint_dark'], bevel=.004)]
tank += kit.pipe_run('Pressure pipe', [(hx + .115, hy + .04, .70), (hx + .115, hy + .04, .78), (hx + .20, hy + .04, .78), (hx + .20, hy - .08, .78), (hx + .20, hy - .08, .68)], .010, M['steel'], M)
for k, (dx, target) in enumerate(((.21, (X_H + .13, .62, BASE_TOP + .03)), (.25, (X_H + .20, .625, .55)), (.31, (X_H + .26, .625, .50)))):   # to the clamp base
    tank.append(kit.cable('Hydraulic hose', [(hx + dx, hy - .16, .56), (hx + dx, hy - .24, .58 + .03 * k), ((hx + dx + target[0]) / 2, (hy + .62) / 2 - .14, .60 + .05 * k), Vector(target) + Vector((0, .06, 0)), target], M['rubber'], .011))
tank.append(kit.cable('Head actuator hose', [(hx + .20, hy - .08, .70), (hx + .16, hy - .22, .95), (X_H - .02, BEAM_Y + .16, 1.40), (X_H - .06, BEAM_Y + .04, Z_HEAD_TOP + .14), (X_H - .075, .06, Z_HEAD_TOP + .21), (X_H - .064, .02, Z_HEAD_TOP + .185)], M['rubber'], .009))
kit.join(tank, 'HydraulicUnit')

# Blow air markers run down the pin into the bottle while inflating and holding
air_path = [Vector((X_H, -SHUTTLE, PIN_UP + .10)), Vector((X_H, -SHUTTLE, BOTTLE_TOP - .02)), Vector((X_H, -SHUTTLE, BOTTLE_TOP - .12))]
kit.ride('AirMarker', air_path, 5, kit.path_length(air_path) / 5, 6 * kit.path_length(air_path), M['air'], .006, FRAMES, group='air')
pellets = kit.catmull([(ext['throat_x'], 0, AX + .75), (ext['throat_x'], 0, AX + .35), (ext['throat_x'], 0, AX + .06)], 6)
kit.ride('FeedPellet', pellets, 8, kit.path_length(pellets) / 8, 2 * kit.path_length(pellets), M['pellet'], .005, FRAMES, 'pellet', group='flow')

kit.cabinet('Control cabinet', (ext['x_rear'] - .2, .95, 0), (ext['x_rear'] + .7, 1.35, 1.95), M)
kit.stack_light('Stack light', (ext['x_rear'] + .1, 1.15, 1.95), M)
kit.dryer('Resin dryer', ext['throat_x'] + .15, .98, M, ext['hopper_ports'])
kit.plant_services('Plant services', ext['x_rear'] - .3, X_H + 1.3, 1.78, M, drops=(X_E - .35, X_H + .80))
kit.hmi_pedestal('Operator panel', (ext['x_rear'] + .3, -.70, 0), (ext['x_rear'] + .3, -.70, 1.42), M)
kit.bake_linear()


def three(v):
    """Blender Z-up -> glTF/three.js Y-up."""
    return [round(v[0], 6), round(v[2], 6), round(-v[1], 6)]


control = lines.control
centre = [(ext['x_rear'] + X_H + 1.1) / 2, 1.27, 0]
T = TIMELINE
META = {
    'id': 'blowmolding', 'duration': LOOP, 'frames': [0, FRAMES],
    'poster': 'assets/equipment/blowmolding-motion-poster.png', 'model': 'assets/equipment/blowmolding-motion.glb',
    'center': centre, 'span': [X_H + 1.3 - ext['x_rear'] + .3, 2.95], 'zoom': [.7, 14],
    'controls': [control('parison', '패리슨 토출 진행', 'Parison extrusion progress', 100, '%', [0, LOOP]),
                 control('mold', '금형 개방량', 'Mold opening', 100, '%', [LOOP, T['capture'][0]]),
                 control('pin', '블로우 핀 삽입량', 'Blow pin insertion', 100, '%', T['pin_in']),
                 control('inflate', '팽창 진행', 'Inflation progress', 100, '%', T['inflate'])],
    'initial': {'parison': 0, 'mold': 100, 'pin': 0, 'inflate': 0},
    'turns': {'screw': 12},
    'views': [{'key': 'all', 'label': ['전체 설비', 'Whole machine'], 'center': centre, 'zoom': 1},
              kit.camera_view('screw', ['스크류·배럴 단면', 'Screw & barrel cutaway'], (X_E - .6, 0, AX), (1.2, -6.0, 5.2), 3.4),
              kit.camera_view('finish', ['금형·블로우 핀', 'Mold & blow pin'], (X_H, -SHUTTLE / 2, z_m), (1.2, -6.0, 2.5), 4.5),
              kit.camera_view('head', ['패리슨 헤드', 'Parison head'], (X_H, 0, Z_OUT), (1.2, -6.0, 2.0), 6)],
    'heat': {'input': 'process', 'reference': 'process',
             'title': ['배럴·다이 존 온도 (입력한 설정값)', 'Barrel and die zone temperatures (entered set points)'],
             'note': kit.PROCESS_HEAT_NOTE, 'scale_labels': {'melt': ['배럴·다이', 'Barrel & die'], 'tool': ['금형', 'Mould']},
             'zones': kit.extruder_heat(ext, ['zone1', 'zone2', 'zone3'])
             + [kit.heat_vband('head', 'head', ['패리슨 헤드', 'Parison head'], X_H, 0, Z_HEAD_TOP - .22, Z_HEAD_TOP, .104, full=True),
                kit.heat_vband('die', 'die', ['다이 부싱', 'Die bushing'], X_H, 0, Z_OUT, Z_OUT + .02, .036, full=True)]
             # Mould halves: the block behind the cavity (beyond the body radius) so the cut section stays readable.
             + [kit.heat_box('mold_' + side, 'mold', ['금형', 'Mould'], (x0, BODY_R + .008, z_m - MOULD_H / 2 - .002), (x1, MOULD_W / 2 + .003, z_m + MOULD_H / 2 + .002),
                             group='tool', parent=name)
                for side, name, x0, x1 in (('a', 'MoldLeft', X_H - MOULD_HALF - .002, X_H - .001), ('b', 'MoldRight', X_H + .001, X_H + MOULD_HALF + .002))]},
    # Cycle chart: one lane per actuator on the re-based 12 s timeline; the parison grows through the whole cycle.
    'lanes': [{'key': key, 'ko': ko, 'en': en} for key, ko, en in (('head', '헤드·패리슨', 'Head & parison'), ('clamp', '형체부', 'Clamp'),
              ('shuttle', '셔틀', 'Shuttle'), ('pin', '블로우 핀', 'Blow pin'), ('takeout', '취출', 'Take-out'))],
    'steps': [[0.0, .4, '패리슨 절단', 'Parison cut', 'head'], [.4, LOOP, '패리슨 연속 성장', 'Parison grows continuously', 'head'],
              [0.0, T['pin_out_open'][0], '금형 닫힘 유지', 'Mould closed', 'clamp'],
              [T['pin_out_open'][0], T['pin_out_open'][1], '형개', 'Mould opening', 'clamp'],
              [T['pin_out_open'][1], T['capture'][0], '열림 대기', 'Open, waiting', 'clamp'],
              [T['capture'][0], T['capture'][1], '금형 닫힘·포획', 'Close & capture', 'clamp'],
              [T['cut_shuttle'][0], T['cut_shuttle'][1], '블로우 위치로 이동', 'Shuttle to blow station', 'shuttle'],
              [T['return'][0], T['return'][1], '헤드 아래로 복귀', 'Return under the head', 'shuttle'],
              [T['pin_in'][0], T['pin_in'][1], '핀 삽입', 'Pin in', 'pin'], [T['inflate'][0], T['inflate'][1], '팽창', 'Inflate', 'pin'],
              [T['hold_cool'][0], T['hold_cool'][1], '보압·냉각', 'Hold & cool', 'pin'], [T['exhaust'][0], T['exhaust'][1], '배기', 'Exhaust', 'pin'],
              [T['pin_out_open'][0], 7.25, '핀 복귀', 'Pin out', 'pin'], [T['take_out'][0], T['take_out'][1], '취출·컨베이어', 'Take-out to conveyor', 'takeout']],
    # Stage names match the process atlas (melt & head, parison, mould & inflate, cool & trim); the segments
    # map them onto the re-based cycle and the starts are where an atlas step seeks.
    'stages': [['용융·헤드', 'Melt & head'], ['패리슨·금형 닫힘', 'Parison & capture'], ['금형·공기 팽창', 'Mould & inflate'],
               ['냉각·트리밍', 'Cool & trim']],
    'stage_segments': [[0.0, T['inflate'][1], 2], [T['inflate'][1], T['parison'][0], 3], [T['parison'][0], 10.25, 0], [10.25, LOOP, 1]],
    'stage_starts': [T['parison'][0] + .3, 11.0, T['inflate'][0] + .25, T['take_out'][0] + .3],
    # Player contract for the manual sequence: shuttle clip times at the head and at the blow station, the take-out
    # drop and the blow-air window (three.js coordinates).
    'blow': {'shuttle': {'head': round(T['parison'][0] + .5, 3), 'station': round(T['hold_cool'][0] + 1, 3)},
             'release': {'from': three(release_from), 'to': three(release_to)}, 'air': [T['inflate'][0], T['exhaust'][1]],
             'bottle': three(release_from)},
    'timeline': {key: value for key, value in T.items()}, 'timeline_offset_s': ORIGINAL_OFFSET,
    'teaching': {'time_scale': 1, 'cycle_s': LOOP, 'parison_mm': {'od': PARISON_R * 2000, 'length': PARISON_L * 1000},
                 'mould_mm': '180 x 220 x 200', 'opening_mm': OPEN * 2000, 'shuttle_mm': SHUTTLE * 1000, 'pin_stroke_mm': PIN_STROKE * 1000,
                 'knife_travel_mm': 80, 'bottle_mm': {'height': BOTTLE_H * 1000, 'body_d': BODY_R * 2000, 'neck_d': NECK_R * 2000},
                 'loop_note': 'Pack B 12 s teaching timeline re-based at the parison cut (Pack B time = model time + 3 s).'},
    'spec': {'basis': 'Pack B grade C teaching values; brand-neutral; not an OEM drawing or PHA blow-moulding setting',
             'screw_d_mm': 40, 'l_d': 30, 'extruder_axis_mm': 1500, 'head_mm': '180 x 220', 'outlet_mm': 25,
             'container': '180 mm tall, 65 mm body', 'mould_mm': '180 x 220 x 200', 'opening_mm': 160, 'shuttle_mm': 300,
             'blow_pin_stroke_mm': 50, 'knife_travel_mm': 80, 'flash': 'separate top and bottom flash on the bottle',
             'variants_not_shown': 'dual shuttle (mirrored second clamp), accumulator head, rotary wheel',
             'sources': 'output/research/pha-equipment-realism-20261017/pack-b-answer-notes.md'},
}

kit.floor('Floor', ext['x_rear'] - .3, X_H + 1.3, -.9, 1.45, M)
kit.publish(OUT, META, round(3.0 * FPS), 'finish', 'Teaching rig; Pack B teaching dimensions and 12 s timeline, no OEM drawing or PHA blow-moulding setting.',
            hide=[door_window])                     # the close-up looks through the door: no pane between lens and mould
lines.write_manifest()
print('BLOWMOLDING_EXPORT_OK', flush=True)
