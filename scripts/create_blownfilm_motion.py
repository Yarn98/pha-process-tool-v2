"""Real-scale blown-film line (brand-neutral teaching model).

blender -b --factory-startup --python scripts/create_blownfilm_motion.py

Pack B blown-film base (grade C teaching values; output/research/pha-equipment-realism-20261017/pack-b-answer-notes.md):
- D40 30D extruder feeding an 80 mm annular die through the side of its body, with a 240 mm OD air ring;
- BUR 2 gives a 160 mm bubble and a 251.3 mm lay-flat width (pi D / 2); the frost line sits 320 mm above the
  die (4 x die diameter);
- a stabilising cage (200 mm inside), 2.5 m from die to nip, a 700 mm collapsing frame and 100 mm nip rolls
  with a 350 mm face;
- the two-ply lay-flat film runs down the tower over guide rolls to a winder on a 76 mm core (shown at
  150 mm; up to 450 mm).
A steady bubble does not breathe, so the running bubble keeps its BUR 2 shape at all times. For the start-up sequence the
right nip roll rides a carriage that two pneumatic cylinders close onto the film (40 mm open for threading), the bubble
segments carry a shape key from the BUR 1 start-up tube to BUR 2, and the wound roll grows from its core. The air ring is a
hot air ring: blower, airflow switch, inline heater, insulated hoses, plenum sensor, PID controller and high-limit, set to
the in-house 60 C standard for semi-crystalline PHA: it holds the film near 60 C, where the resin crystallizes fast, so the
film sets before the nip and does not block (in-house trials, line experience and DSC data; public evidence in
docs/research/pha-blown-film-hot-air-ring-20261017.md). IBC supplies air
through a stack on the die mandrel and draws it back into the stack top, balanced on three ultrasonic bubble sensors (no IBC
air temperature is set). The oscillating haul-off reverses the nip and collapsing frame +-90 deg on a slewing ring (Pack B:
180 deg total, 120 s period); in place of turning bars the lay-flat twists back over a 1.14 m free span to the fixed guide
roll on a take-off frame above the tower roof (about 1.5 % edge strain at 90 deg). No PHA
BUR or frost-line range is implied. The model runs in real time at 5 m/min: the nip rolls turn three times per loop and the
winder twice.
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
LINE_SPEED = 5.0                                    # haul-off speed, m/min
V = LINE_SPEED / 60
NIP_D, GUIDE_D, WOUND_D, CORE_D = 100.0, 100.0, 150.0, 76.0
FRAMES = round(3 * math.pi * NIP_D / 1000 / V * FPS)
LOOP = FRAMES / FPS
TRAVEL = V * LOOP
turns_of = lambda d_mm: TRAVEL / (math.pi * d_mm / 1000)
TURNS = {'haul': 3, 'winder': 2, 'screw': 11, 'hotair': 1, 'ibc': 1}   # hotair, ibc: air markers, one sweep per loop
for _d, _t in ((NIP_D, 3), (WOUND_D, 2)):
    assert abs(turns_of(_d) - _t) / _t < .006, (_d, turns_of(_d))
RPM = {'nip': 1000 * LINE_SPEED / (math.pi * NIP_D), 'winder_at_150': 1000 * LINE_SPEED / (math.pi * WOUND_D),
       'winder_at_450': 1000 * LINE_SPEED / (math.pi * 450), 'screw': TURNS['screw'] / LOOP * 60}

D, AX = .040, 1.00
DIE_R = .040                                        # 80 mm annular die
BUR = 2.0
BUBBLE_R = BUR * DIE_R                              # 160 mm bubble
LAYFLAT = math.pi * 2 * BUBBLE_R / 2                # 251.3 mm
FLH = .32                                           # frost line above the die
X_D = .55                                           # die axis
Z_DIE = 1.05                                        # die lip level
Z_NIP = Z_DIE + 2.5
Z_COLLAPSE = Z_NIP - .70
RISE = 1.25                                         # nip to the first fixed guide roll: the free span the lay-flat twists in
CAGE_R = .10
T = .0006                                           # drawn film thickness (exaggerated)
X_W = X_D + 1.30                                    # winder

kit.reset_scene('PHA blown film line')
sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 0, FRAMES
M = kit.palette()
M['film'] = kit.material('Polymer / film (translucent)', '#3E8C5A', 0, .15, alpha=.42)
M['core'] = kit.material('Paper / winder core', '#B89A6A', 0, .85)



def upright(name, z0, z1, r_in, r_out, mat, segments=48, x=X_D, y=0.0):
    """Ring about a vertical axis (the bubble axis unless stated) between heights z0 and z1."""
    ring = kit.ring(name, 0, z1 - z0, r_in, r_out, (0, 0), mat, segments=segments)
    ring.rotation_euler.y = -math.pi / 2
    ring.location = (x, y, z0)
    return ring


def i_beam(name, a, b, depth, width, strong, mat):
    """Rolled steel section between two points on a principal axis; ``strong`` is the axis index of its depth."""
    a, b = Vector(a), Vector(b)
    along = max(range(3), key=lambda i: abs(b[i] - a[i]))
    weak, middle, parts = 3 - along - strong, (a + b) / 2, []
    for offset, d, w in ((depth / 2 - .004, .008, width), (.004 - depth / 2, .008, width), (0, depth - .016, .006)):
        size, center = [0, 0, 0], middle.copy()
        size[along], size[strong], size[weak] = abs(b[along] - a[along]), d, w
        center[strong] += offset
        parts.append(kit.box(name, center, size, mat, bevel=0))
    return parts


def bolt(name, center, across_flats, length, axis, mat):
    """Plain hexagon head for the many repeated bolts (a third of the triangles of ``kit.hexagon``)."""
    return kit.cylinder(name, center, across_flats / math.sqrt(3), length, axis, mat, segments=6)


def small_motor(name, center, radius, length, down=False):
    """Auxiliary motor in few polygons: finned frame, end shield, fan cover and terminal box. The output flange (at
    ``length`` / 2 from the centre) faces -Y, or the floor with ``down``."""
    paint, dark, body = M['paint_accent'], M['steel_dark'], length * .8
    parts = [kit.cylinder(name + ' frame', (0, 0, 0), radius, body, 'X', paint, segments=24),
             kit.cylinder(name + ' end shield', (length / 2 - length * .05, 0, 0), radius * 1.06, length * .10, 'X', paint, segments=24),
             kit.cylinder(name + ' flange', (length / 2 + .006, 0, 0), radius * 1.05, .012, 'X', dark, segments=24),
             kit.cylinder(name + ' fan cover', (-body / 2 - .025, 0, 0), radius * 1.08, .07, 'X', dark, segments=24, radius2=radius * 1.02),
             kit.cylinder(name + ' grille', (-body / 2 - .061, 0, 0), radius * .84, .003, 'X', M['black'], segments=24),
             kit.box(name + ' terminal box', (0, 0, radius * 1.24), (length * .42, radius * .8, radius * .52), paint, bevel=.004),
             kit.cylinder(name + ' cable gland', (0, radius * .47, radius * 1.24), radius * .11, radius * .2, 'Y', M['brass'], segments=8)]
    for k in range(14):
        a = TAU * (k + .5) / 14
        if math.sin(a) < .9:
            fin = kit.box(name + ' fin', (0, radius * 1.05, 0), (body * .94, radius * .12, radius * .05), paint, bevel=0)
            fin.rotation_euler.x = a
            parts.append(fin)
    motor = kit.join(parts, name)
    if down:
        motor.rotation_euler.y = math.pi / 2
    else:
        motor.rotation_euler.z = -math.pi / 2
    motor.location = center
    return motor


def flex_duct(name, points, radius, mat, pitch=.032, sides=10):
    """Corrugated spiral hose along a smooth path through ``points``."""
    path = kit.catmull([Vector(p) for p in points], 12)
    length = kit.path_length(path)
    count = 2 * round(length / pitch)
    at = [kit.point_at(path, length * i / count) for i in range(count + 1)]
    bm, rows, side = bmesh.new(), [], None
    for i, p in enumerate(at):
        along = (at[min(i + 1, count)] - at[max(i - 1, 0)]).normalized()
        side = along.orthogonal().normalized() if side is None else (side - along * side.dot(along)).normalized()
        other, r = along.cross(side), radius * (1.0 if i % 2 else .90)
        rows.append([bm.verts.new(p + (side * math.cos(TAU * k / sides) + other * math.sin(TAU * k / sides)) * r) for k in range(sides)])
    for a, b in zip(rows, rows[1:]):
        for k in range(sides):
            bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k])).smooth = True
    bm.faces.new(list(reversed(rows[0])))
    bm.faces.new(rows[-1])
    return kit._finish(name, bm, mat)


def blower(name, x, y, z, r, width, motor_r, motor_l):
    """Centrifugal fan with its shaft along Y: spiral casing with rolled rims, inlet at the front, flanged outlet upwards on
    the left, foot-mounted motor behind. Returns (parts, centre of the outlet flange)."""
    spiral = [(-r * (1 + .38 * (a - 50) / 310) * math.cos(math.radians(a)), r * (1 + .38 * (a - 50) / 310) * math.sin(math.radians(a)))
              for a in range(50, 361, 10)] + [(-1.38 * r, 1.45 * r), (-.55 * r, 1.45 * r)]
    parts = [kit.plate(name + ' casing', [(x + a, y, z + b) for a, b in spiral], width, M['paint_accent'])]
    for side in (-1, 1):
        parts.append(kit.plate(name + ' casing rim', [(x + a * 1.05, y + side * width / 2, z + b * (1.05 if b < r else 1)) for a, b in spiral], .006, M['paint_accent']))
    outlet = Vector((x - .965 * r, y, z + 1.45 * r))
    drive = small_motor(name + ' motor', (x, y + width / 2 + .015 + motor_l / 2, z), motor_r, motor_l)
    low = z - 1.24 * r
    parts += [drive, kit.box(name + ' outlet flange', outlet, (.98 * r, width + .03, .012), M['steel'], bevel=.002),
              kit.cylinder(name + ' inlet', (x, y - width / 2 - .012, z), r * .62, .024, 'Y', M['steel'], segments=32, radius2=r * .54),
              kit.box(name + ' foot', (x, y + width / 2 + .023 + motor_l / 2, (low + z - motor_r) / 2), (motor_r * 1.6, motor_l * .6, z - motor_r - low + .01), M['paint_dark'], bevel=.004),
              kit.box(name + ' casing foot', (x, y, low + .014), (r * 1.5, width + .05, .028), M['paint_dark'], bevel=.003)]
    return parts, outlet


ext = kit.single_screw_extruder('Extruder', D, 30, 0.0, AX, M, FRAMES, TURNS['screw'], zones=4)   # schema zone1-zone4

# Annular die: side-fed spiral-mandrel body on a welded stand, lip ring, and the dual-lip air ring on top (its upper face,
# 52 mm above the lip, is the highest part of the die). The melt pipe is flanged to the extruder and heated.
STAND_TOP, DIE_BOX = Z_DIE - .305, Vector((X_D + .215, -.05, .60))  # top of the die stand; heater terminal box on its right side
die = [kit.cylinder('Annular die body', (X_D, 0, Z_DIE - .14), .11, .26, 'Z', M['steel'], segments=48),
       upright('Die lip', Z_DIE - .015, Z_DIE, DIE_R - .001, DIE_R + .012, M['chrome']),
       kit.cylinder('Die mandrel', (X_D, 0, Z_DIE - .006), DIE_R - .002, .012, 'Z', M['steel_dark'], segments=48),
       kit.cylinder('Die clamp flange', (X_D, 0, Z_DIE - .170), .121, .024, 'Z', M['steel_dark'], segments=48),
       kit.cylinder('Die foot flange', (X_D, 0, Z_DIE - .280), .135, .022, 'Z', M['steel_dark'], segments=48),
       kit.box('Die stand plate', (X_D, 0, STAND_TOP + .007), (.40, .40, .014), M['steel'], bevel=.003),
       *kit.stand('Die stand frame', X_D - .16, X_D + .16, -.16, .16, STAND_TOP, M, post=.05, tie=.14, front_tie=True),
       kit.tube_path('Melt pipe', [(.02, 0, AX), (X_D - .25, 0, AX), (X_D - .14, 0, Z_DIE - .18), (X_D - .095, 0, Z_DIE - .215)], .03, M['steel']),
       kit.between('Melt pipe die flange', (X_D - .150, 0, Z_DIE - .170), (X_D - .132, 0, Z_DIE - .187), .050, M['steel_dark'], segments=28),
       kit.cylinder('Melt pipe flange', (.012, 0, AX), .062, .020, 'X', M['steel_dark'], segments=36),
       kit.cylinder('Melt pipe flange', (.034, 0, AX), .062, .020, 'X', M['steel_dark'], segments=36),
       kit.cylinder('Melt pressure probe', (.225, 0, AX - .055), .006, .08, 'Z', M['copper'], segments=12),
       kit.cable('Melt pressure lead', [(.225, 0, AX - .095), (.23, .02, AX - .15), (.24, .16, AX - .20), (.15, .27, .80)], M['cable'], .004),
       kit.box('Die terminal box', DIE_BOX, (.06, .15, .20), M['paint_mid'], bevel=.005),
       kit.decal('hot', DIE_BOX + Vector((.030, 0, .045)), .11, '+X'), kit.decal('electric', DIE_BOX + Vector((.030, 0, -.045)), .11, '+X')]
for k in range(6):
    a = TAU * k / 6
    die.append(bolt('Melt pipe flange bolt', (.023, .049 * math.cos(a), AX + .049 * math.sin(a)), .014, .058, 'X', M['steel']))
for x in (.085, .150):
    die.append(kit.heater_band('Melt pipe heater', x, .031, .05, M['heater'], M['ceramic'], (0, AX), angle=.5, lead=(x - .02, .27, .80)))
for k in range(12):                                 # clamp flange and foot flange screws
    a = TAU * (k + .5) / 12
    die.append(bolt('Die clamp screw', (X_D + .114 * math.cos(a), .114 * math.sin(a), Z_DIE - .155), .011, .008, 'Z', M['steel']))
    if k % 2:
        die.append(bolt('Die foot screw', (X_D + .127 * math.cos(a), .127 * math.sin(a), Z_DIE - .265), .012, .009, 'Z', M['steel']))
for k, z in enumerate((Z_DIE - .22, Z_DIE - .12, Z_DIE - .05)):      # band heaters with ceramic terminals and leads
    die.append(upright('Die heater band', z - .02, z + .02, .111, .118, M['heater']))
    a = math.radians(-14 - 12 * k)
    out = Vector((math.cos(a), math.sin(a), 0))
    terminal = kit.box('Die heater terminal', (0, 0, 0), (.030, .034, .030), M['ceramic'], bevel=.004)
    terminal.rotation_euler.z, terminal.location = a, Vector((X_D, 0, z)) + out * .131
    start = Vector((X_D, 0, z)) + out * .150
    die += [terminal, kit.between('Die heater gland', start - out * .006, start + out * .008, .008, M['brass'], segments=10),
            kit.cable('Die heater lead', [start, start + out * .035, DIE_BOX + Vector((.010 + .010 * k, -.045 + .045 * k, .20)), DIE_BOX + Vector((0, -.045 + .045 * k, .10))], M['cable'], .0045)]
RING_INLETS = [math.radians(a) for a in (200, 140, 60, -20)]
die += [upright('Air ring', Z_DIE + .004, Z_DIE + .040, .076, .120, M['paint_accent']),
        upright('Air ring lid', Z_DIE + .040, Z_DIE + .045, .070, .117, M['stainless']),
        upright('Air ring lip', Z_DIE + .012, Z_DIE + .052, DIE_R + .02, .070, M['steel'])]
for k in range(12):
    a = TAU * (k + .5) / 12
    die.append(bolt('Air ring screw', (X_D + .106 * math.cos(a), .106 * math.sin(a), Z_DIE + .0475), .010, .005, 'Z', M['steel']))
for a in RING_INLETS:                               # tangential inlet spigots with hose clamps
    out = Vector((math.cos(a), math.sin(a), 0))
    die.append(kit.between('Air ring inlet', Vector((X_D, 0, Z_DIE + .022)) + out * .112, Vector((X_D, 0, Z_DIE + .022)) + out * .150, .0175, M['steel'], segments=20))
kit.join(die, 'AnnularDie')

# Hot air ring train (heated dual-lip ring, behind the die): inlet filter -> centrifugal blower -> airflow (differential
# pressure) switch -> inline electric heater -> insulated manifold -> four insulated hoses -> air ring. A plenum sensor
# feeds the PID controller; an independent manual-reset high-limit cuts the heater. The heater may only run while the
# blower runs and the airflow switch is made (heater interlock); the blower runs on after the heater stops.
# Sizes are teaching values (grade C): 150-300 m3/h, about 6 kW at 400 V for 20 -> 60 C air.
M['insulation'] = kit.material('Insulation / aluminium jacket', '#C8CBCD', .6, .45)
M['hot_air'] = kit.material('Air / warm (marker)', '#E07A2E', 0, .4, alpha=.7)
Y_AIR, Z_HEATER, SKID = .62, .62, .11
fan, outlet = blower('Hot air blower', -.29, Y_AIR, SKID + .176, .118, .11, .070, .16)
hot = [*fan,
       kit.cylinder('Hot air blower inlet filter', (-.29, Y_AIR - .115, SKID + .176), .092, .09, 'Y', M['steel_dark'], segments=32),
       kit.cylinder('Hot air blower inlet filter grille', (-.29, Y_AIR - .161, SKID + .176), .080, .004, 'Y', M['black'], segments=32),
       kit.torus('Hot air blower inlet filter rim', (-.29, Y_AIR - .160, SKID + .176), .086, .006, 'Y', M['steel'], segments=28, sides=6),
       *kit.pipe_run('Hot air blower outlet duct', [outlet, (outlet.x, Y_AIR, Z_HEATER), (-.19, Y_AIR, Z_HEATER)], .045, M['steel'], M),
       kit.box('Airflow switch', (-.235, Y_AIR - .085, Z_HEATER + .02), (.06, .04, .07), M['paint'], bevel=.004),
       kit.cylinder('Airflow switch sensing tube', (-.235, Y_AIR - .055, Z_HEATER + .02), .004, .03, 'Y', M['brass'], segments=8),
       kit.cylinder('Inline air heater', (0, Y_AIR, Z_HEATER), .072, .36, 'X', M['stainless'], segments=40),
       kit.box('Inline air heater terminal box', (0, Y_AIR, Z_HEATER + .105), (.16, .11, .07), M['paint'], bevel=.006),
       kit.decal('hot', (.115, Y_AIR - .0735, Z_HEATER), .075), kit.decal('electric', (0, Y_AIR - .0555, Z_HEATER + .105), .075),
       kit.cylinder('Heater outlet duct', (.225, Y_AIR, Z_HEATER), .055, .07, 'X', M['insulation'], segments=32),
       kit.box('Hot air manifold', (X_D - .22, Y_AIR - .02, Z_HEATER), (.17, .24, .16), M['insulation'], bevel=.012, segments=2),
       kit.cylinder('Air ring plenum sensor', (X_D, .095, Z_DIE + .065), .005, .03, 'Z', M['copper'], segments=12),
       kit.box('Hot air controller', (.25, .93, 1.12), (.26, .12, .30), M['paint'], bevel=.008),
       kit.box('Hot air controller display', (.25, .868, 1.18), (.13, .004, .06), M['screen'], bevel=0),
       kit.box('Heater high-limit cut-out', (.25, .868, 1.06), (.09, .006, .05), M['paint_dark'], bevel=.002),
       kit.cylinder('Heater on lamp', (.17, .867, 1.06), .012, .006, 'Y', M['lamp_amber'], segments=16),
       kit.cylinder('Blower on lamp', (.33, .867, 1.06), .012, .006, 'Y', M['lamp_green'], segments=16),
       kit.box('Hot air controller stand', (.25, .93, (SKID + .97) / 2), (.06, .06, .97 - SKID), M['paint_dark'])]
for x in (-.18, .18):                               # bolted heater flanges
    hot.append(kit.cylinder('Inline air heater flange', (x, Y_AIR, Z_HEATER), .092, .014, 'X', M['steel'], segments=36))
    hot += [bolt('Inline air heater bolt', (x, Y_AIR + .082 * math.cos(TAU * k / 8), Z_HEATER + .082 * math.sin(TAU * k / 8)), .012, .030, 'X', M['steel_dark']) for k in range(8)]
for x, w in ((-.11, .10), (.11, .10), (X_D - .22, .10)):            # posts and saddles from the skid
    top = Z_HEATER - (.070 if x < .2 else .080)
    hot += [kit.box('Hot air post', (x, Y_AIR, (SKID + top) / 2), (.04, .04, top - SKID), M['paint_dark'], bevel=.003),
            kit.box('Hot air saddle', (x, Y_AIR, top - .006), (.06, w, .012), M['paint_dark'], bevel=.002),
            kit.box('Hot air post foot', (x, Y_AIR, SKID + .005), (.09, .09, .010), M['paint_dark'], bevel=.002)]
for y in (.565, .76, .96):                          # skid of box sections on pads, clear of the tower column
    hot.append(kit.box('Hot air skid beam', (-.03, y, SKID - .03), (.94, .05, .06), M['paint_dark'], bevel=.004))
hot += [kit.box('Hot air skid tie', (x, .7625, SKID - .03), (.05, .42, .056), M['paint_dark'], bevel=.004) for x in (-.475, -.29, 0, .415)]
hot += [kit.cylinder('Hot air skid pad', (x, y, SKID - .085), .035, .05, 'Z', M['rubber'], segments=16) for x in (-.44, .38) for y in (.565, .96)]
SPIGOTS = [(-.045, .07), (-.045, -.07), (.045, -.07), (.045, .07)]
ROUTES = [[(.24, -.02, 1.090), (.205, .24, 1.05), (.225, .50, .93)], [(.33, .24, 1.05), (.275, .42, .93)], [(.66, .27, 1.06), (.53, .43, .99)],
          [(.84, .06, 1.070), (.79, .33, 1.06), (.58, .57, 1.00)]]
for a, (dx, dy), route in zip(RING_INLETS, SPIGOTS, ROUTES):         # insulated hoses from the manifold to the four ring inlets
    out = Vector((math.cos(a), math.sin(a), 0))
    lip_at, base_at = Vector((X_D, 0, Z_DIE + .022)), Vector((X_D - .22 + dx, Y_AIR - .02 + dy, Z_HEATER + .08))
    hot += [flex_duct('Insulated air ring hose', [lip_at + out * .124, lip_at + out * .185, *route, base_at + Vector((0, 0, .10)), base_at + Vector((0, 0, .01))], .024, M['insulation']),
            kit.cylinder('Hot air manifold spigot', base_at + Vector((0, 0, .015)), .0275, .030, 'Z', M['steel'], segments=20),
            kit.between('Air ring hose clamp', lip_at + out * .128, lip_at + out * .142, .0255, M['steel'], segments=20)]
hot += [kit.cable('Heater power cable', [(0, Y_AIR + .05, Z_HEATER + .13), (.02, Y_AIR + .09, Z_HEATER + .20), (.13, .85, .82), (.20, .925, .975)], M['cable'], .008),
        kit.cable('Plenum sensor cable', [(X_D, .095, Z_DIE + .08), (X_D - .01, .13, Z_DIE + .10), (.47, .40, Z_DIE + .02), (.38, .80, .98), (.31, .92, .97)], M['cable'], .004)]
kit.join(hot, 'HotAirRing')

# IBC, internal bubble cooling (optional in Pack B with separate supply and exhaust; grade C teaching values): a supply
# blower sends air up through the die into a stack on the mandrel, out of a nozzle ring low in the bubble and up along
# the inside of the film; an exhaust blower draws the warmed air back into the stack top and out through the die. Three
# ultrasonic sensors on the cage measure the bubble, and the IBC controller trims the exhaust to hold the diameter (BUR 2).
# The model sets no IBC air temperature: there is no PHA source for one.
IBC_R, IBC_TOP, IBC_NOZZLE = .016, .25, .05
ibc = [kit.cylinder('IBC stack', (X_D, 0, Z_DIE + IBC_TOP / 2), IBC_R, IBC_TOP, 'Z', M['stainless'], segments=32),
       kit.cylinder('IBC supply nozzle ring', (X_D, 0, Z_DIE + IBC_NOZZLE), .022, .02, 'Z', M['steel_dark'], segments=32),
       kit.cylinder('IBC exhaust intake', (X_D, 0, Z_DIE + IBC_TOP + .008), .021, .016, 'Z', M['steel_dark'], segments=32)]
for k in range(8):
    a = TAU * k / 8
    ibc.append(kit.between('IBC supply nozzle', (X_D + .02 * math.cos(a), .02 * math.sin(a), Z_DIE + IBC_NOZZLE),
                           (X_D + .029 * math.cos(a), .029 * math.sin(a), Z_DIE + IBC_NOZZLE), .004, M['steel_dark'], segments=10))
kit.join(ibc, 'IBCStack')
X_IBC, Y_IBC, Z_IBC = X_D + .20, .80, .205
supply, outlet = blower('IBC supply blower', X_IBC, Y_IBC, Z_IBC, .092, .085, .058, .12)
exhaust, vent = blower('IBC exhaust blower', X_IBC + .30, Y_IBC, Z_IBC, .092, .085, .058, .12)
intake = Vector((X_IBC + .30, Y_IBC - .085 / 2 - .02, Z_IBC))
unit = [*supply, *exhaust,
        kit.box('IBC blower base', (X_IBC + .13, Y_IBC + .06, .060), (.66, .38, .062), M['paint_dark'], bevel=.006),
        kit.cylinder('IBC supply filter', (X_IBC, Y_IBC - .10, Z_IBC), .070, .07, 'Y', M['steel_dark'], segments=28),
        kit.cylinder('IBC supply filter grille', (X_IBC, Y_IBC - .137, Z_IBC), .060, .004, 'Y', M['black'], segments=28),
        kit.cylinder('IBC exhaust silencer', vent + Vector((0, 0, .11)), .036, .20, 'Z', M['stainless'], segments=24),
        kit.cylinder('IBC exhaust silencer cap', vent + Vector((0, 0, .215)), .044, .014, 'Z', M['steel_dark'], segments=24, radius2=.03),
        # Air distributor under the die stand plate: the separate supply and exhaust channels of the die centre start here.
        kit.cylinder('IBC air distributor', (X_D, 0, .39), .085, .28, 'Z', M['stainless'], segments=40),
        kit.cylinder('IBC distributor neck', (X_D, 0, (.53 + STAND_TOP - .003) / 2), .050, STAND_TOP - .003 - .53, 'Z', M['stainless'], segments=32),
        *[kit.cylinder('IBC distributor flange', (X_D, 0, z), .100, .014, 'Z', M['steel'], segments=40) for z in (.257, .375, .523)],
        flex_duct('IBC supply duct', [outlet + Vector((0, 0, .02)), outlet + Vector((-.01, -.03, .12)), (X_D + .02, .56, .50), (X_D - .06, .34, .455), (X_D - .06, .13, .45), (X_D - .06, .055, .45)],
                  .032, M['hose_blue']),
        flex_duct('IBC exhaust duct', [intake, intake + Vector((0, -.09, .01)), (X_D + .41, .58, .235), (X_D + .26, .47, .27), (X_D + .10, .33, .31), (X_D + .06, .16, .31), (X_D + .06, .055, .31)],
                  .032, M['hose_red']),
        kit.box('IBC controller', (X_IBC + .15, Y_IBC + .25, 1.0), (.24, .10, .28), M['paint'], bevel=.008),
        kit.box('IBC controller display', (X_IBC + .15, Y_IBC + .199, 1.04), (.13, .004, .07), M['screen'], bevel=0),
        *[kit.cylinder('IBC controller button', (X_IBC + .10 + .05 * k, Y_IBC + .197, .925), .010, .010, 'Y', M[key], segments=16) for k, key in enumerate(('lamp_green', 'black', 'estop'))],
        kit.box('IBC controller stand', (X_IBC + .15, Y_IBC + .25, .435), (.05, .05, .85), M['paint_dark']),
        kit.box('IBC controller stand foot', (X_IBC + .15, Y_IBC + .29, .006), (.20, .20, .012), M['paint_dark'], bevel=.002)]
unit += [kit.cylinder('IBC base pad', (X_IBC + .13 + dx, Y_IBC + .06 + dy, .015), .030, .03, 'Z', M['rubber'], segments=16) for dx in (-.29, .29) for dy in (-.15, .15)]
unit += [kit.cable('IBC motor cable', [(x, Y_IBC + .10, Z_IBC + .08), (x + .03, Y_IBC + .17, Z_IBC + .16), (X_IBC + .15, Y_IBC + .24, .40 + .2 * (x > X_IBC)), (X_IBC + .15, Y_IBC + .24, .86)], M['cable'], .005)
         for x in (X_IBC, X_IBC + .30)]
kit.join(unit, 'IBCUnit')
Z_SENSOR = Z_DIE + FLH + .25                         # lowest cage ring
sensors = []
for a in (math.radians(90), math.radians(210), math.radians(330)):
    radial = Vector((math.cos(a), math.sin(a), 0))
    sensors += [kit.between('Bubble diameter sensor', Vector((X_D, 0, Z_SENSOR)) + radial * .118, Vector((X_D, 0, Z_SENSOR)) + radial * .148, .012,
                            M['black'], segments=16),
                kit.between('Bubble diameter sensor bracket', Vector((X_D, 0, Z_SENSOR)) + radial * .106, Vector((X_D, 0, Z_SENSOR)) + radial * .12, .004,
                            M['stainless'], segments=8)]
kit.join(sensors, 'BubbleSensors')


# Bubble: neck and draw-down to the frost line, steady diameter in the cage, then an elliptical collapse to the
# lay-flat at the nip (the circumference is held constant through the collapsing frame).
def bubble_section(h, bur=BUR):
    """(a, b): semi-axes of the bubble section along Y (lay-flat direction) and X at height h above the die, for a
    blow-up ratio ``bur`` (1: the uninflated start-up tube)."""
    radius, flat = DIE_R * bur, math.pi * DIE_R * bur / 2
    if h <= FLH:
        f = h / FLH
        r = DIE_R + (radius - DIE_R) * (f * f * (3 - 2 * f))
        return r, r
    if h <= Z_COLLAPSE - Z_DIE:
        return radius, radius
    f = (h - (Z_COLLAPSE - Z_DIE)) / (Z_NIP - Z_COLLAPSE)
    a = radius + (flat - radius) * f
    perimeter = TAU * radius
    # Ellipse perimeter (Ramanujan's second approximation, < 0.05 % off even when flat) held at the bubble circumference.
    lo, hi = 0.0, a
    for _ in range(40):
        b = (lo + hi) / 2
        h = ((a - b) / (a + b)) ** 2
        p = math.pi * (a + b) * (1 + 3 * h / (10 + math.sqrt(4 - 3 * h)))
        lo, hi = (b, hi) if p < perimeter else (lo, b)
    return a, max(b, T)


heights = [i / 40 * FLH for i in range(41)] + [FLH + (Z_NIP - Z_DIE - FLH) * i / 60 for i in range(1, 61)]


def section_ring(h, bur):
    a, b = bubble_section(h, bur)
    return [(X_D + b * math.sin(TAU * i / 64), a * math.cos(TAU * i / 64), Z_DIE + h) for i in range(64)]


# The bubble is built in about 100 mm height segments tagged with their distance from the die (the start-up grows the
# tube up to the nip). Each segment's mesh is the BUR 1 start-up tube with a shape key 'Inflated' to the steady BUR 2
# bubble, set to 1: the running line shows BUR 2 and the start-up inflates it after the nip closes.
S_NIP = Z_NIP - Z_DIE
cuts = sorted({0, len(heights) - 1} | {min(range(len(heights)), key=lambda i: abs(heights[i] - k * .1)) for k in range(1, 25)})
collapsing = []                                     # segments reaching above the collapsing frame's lower end
for k, (i0, i1) in enumerate(zip(cuts, cuts[1:])):
    bm = bmesh.new()
    rings = [[bm.verts.new(p) for p in section_ring(h, 1.0)] for h in heights[i0:i1 + 1]]
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(64):
            j = (i + 1) % 64
            bm.faces.new((r0[i], r0[j], r1[j], r1[i])).smooth = True
    segment = kit._finish('FilmBubble%03d' % k, bm, M['film'])
    segment.shape_key_add(name='Basis')
    inflated = segment.shape_key_add(name='Inflated', from_mix=False)
    for n, p in enumerate(p for h in heights[i0:i1 + 1] for p in section_ring(h, BUR)):
        inflated.data[n].co = p
    inflated.value = 1.0
    segment['morph'] = 'inflate'
    kit.thread_mark(segment, heights[i0], heights[i1])
    if heights[i1] > Z_COLLAPSE - Z_DIE + 1e-9:
        collapsing.append(segment)

# Tower and cage. The tower deck has a square opening for the bubble and the turning collapsing frame, the roof one for the
# lay-flat rising to the take-off frame.
DECK_TOP = Z_NIP - .23
OPENING = .25                                        # half-size of the deck opening
ROOF_Z, ROOF_OPEN = Z_NIP + .35, .18                 # roof centre height and half-size of its opening
# The haul-off tower is a bolted frame of rolled sections: four columns on anchored base plates, deck and roof ring beams,
# struts and tension-rod bracing on both sides. The front stays open to the bubble; the two bearers under the take-off
# frame run through to the film's down run.
STEEL, HALF, STRUT_Z = M['paint_mid'], .45, 2.08
COLUMN_TOP = ROOF_Z + .03
tower = []
for dx in (-HALF, HALF):
    for y in (-HALF, HALF):
        x, d = X_D + dx, math.copysign(1, dx)
        tower += i_beam('Tower column', (x, y, .02), (x, y, COLUMN_TOP), .09, .09, 0, STEEL)
        tower += [kit.box('Tower base plate', (x, y, .010), (.20, .20, .020), STEEL, bevel=.003), kit.box('Tower column cap', (x, y, COLUMN_TOP + .004), (.12, .12, .008), STEEL, bevel=0)]
        for a, b in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            tower += [bolt('Tower anchor nut', (x + a * .075, y + b * .075, .029), .026, .018, 'Z', M['steel']),
                      kit.cylinder('Tower anchor bolt', (x + a * .075, y + b * .075, .042), .007, .03, 'Z', M['steel'], segments=6)]
        for a in (-1, 1):
            tower.append(kit.plate('Tower base gusset', [(x + a * .045, y, .02), (x + a * .092, y, .02), (x + a * .045, y, .12)], .008, STEEL))
            tower.append(kit.box('Tower splice plate', (x + a * .049, y, 1.70), (.008, .076, .26), STEEL, bevel=.001))
            tower += [bolt('Tower splice bolt', (x + a * .056, y + b, 1.70 + c), .016, .010, 'X', M['steel']) for b in (-.024, .024) for c in (-.08, .08)]
        # knee brackets carry the deck beams at each corner
        tower += [kit.plate('Tower knee', [(x - d * .045, y, 3.18), (x - d * .20, y, 3.18), (x - d * .045, y, 3.02)], .010, STEEL),
                  kit.plate('Tower knee', [(x, y - math.copysign(.045, y), 3.18), (x, y - math.copysign(.20, y), 3.18), (x, y - math.copysign(.045, y), 3.02)], .010, STEEL)]
inner = HALF - .045
for y in (-HALF, HALF):
    tower += i_beam('Deck beam', (X_D - inner, y, 3.23), (X_D + inner, y, 3.23), .10, .07, 2, STEEL)
    tower += i_beam('Roof beam', (X_D - inner, y, ROOF_Z - .01), (X_D + inner, y, ROOF_Z - .01), .08, .06, 2, STEEL)
for x, d in ((X_D - HALF, 1), (X_D + HALF, -1)):
    for z, depth in ((3.23, .10), (ROOF_Z - .01, .08), (STRUT_Z, .07)):
        tower += i_beam('Tower side beam', (x, -HALF + .003, z), (x, HALF - .003, z), depth, .06, 2, STEEL)
    corners = [(x, y, z) for y, z in ((-.41, 2.15), (.41, 3.14), (.41, 2.15), (-.41, 3.14))]
    for a, b in (corners[:2], corners[2:]):         # tension rods with turnbuckles on corner gussets
        tower.append(kit.between('Tower brace rod', a, b, .007, M['steel'], segments=8))
        middle, along = (Vector(a) + Vector(b)) / 2, (Vector(b) - Vector(a)).normalized()
        tower.append(kit.between('Tower turnbuckle', middle + along * .12, middle + along * .24, .013, M['steel_dark'], segments=6))
        tower += [kit.plate('Tower brace gusset', [(p[0], p[1] - math.copysign(.055, -p[1]), p[2]), (p[0], p[1], p[2]), (p[0], p[1], p[2] + (.09 if p[2] < 2.5 else -.09))], .008, STEEL) for p in (a, b)]
tower += i_beam('Tower rear strut', (X_D - inner, HALF, STRUT_Z), (X_D + inner, HALF, STRUT_Z), .07, .06, 2, STEEL)
for y in (-.245, .245):                             # bearers of the take-off frame
    tower += i_beam('Take-off bearer', (X_D - inner, y, ROOF_Z - .01), (X_D + .605, y, ROOF_Z - .01), .08, .05, 2, STEEL)
for side in (-1, 1):                                # deck plate with trimmers round the opening
    tower += [kit.box('Tower deck', (X_D, side * (OPENING + .5) / 2, DECK_TOP - .02), (1.0, .5 - OPENING, .04), M['paint_dark']),
              kit.box('Tower deck', (X_D + side * (OPENING + .5) / 2, 0, DECK_TOP - .02), (.5 - OPENING, 2 * OPENING, .04), M['paint_dark']),
              *i_beam('Deck trimmer', (X_D + side * .285, -HALF + .04, 3.245), (X_D + side * .285, HALF - .04, 3.245), .07, .05, 2, STEEL)]
RAIL = M['warning']
for z in (DECK_TOP + .18, DECK_TOP + .48):          # guard rails round the turning haul-off, open to the gallery behind
    tower.append(kit.between('Deck rail', (X_D - .45, -.507, z), (X_D + .45, -.507, z), .012, RAIL, segments=10))
    tower += [kit.between('Deck rail', (X_D + d * .507, -.45, z), (X_D + d * .507, .45, z), .012, RAIL, segments=10) for d in (-1, 1)]

# Service gallery behind the deck: grating on edge beams, carried by struts from the rear columns and two posts at the
# ladder end; hand rails with toe boards, and a fixed ladder with a safety cage.
GX0, GX1, GY0, GY1, X_LADDER = X_D - .50, X_D + 1.16, .525, 1.04, X_D + 1.25
gallery = []
for y in (GY0, GY1):
    gallery += i_beam('Gallery edge beam', (GX0, y, 3.245), (GX1, y, 3.245), .10, .05, 2, STEEL)
    gallery += i_beam('Gallery post', (GX1 - .05, y, .02), (GX1 - .05, y, 3.195), .07, .07, 0, STEEL)
    gallery.append(kit.box('Gallery post plate', (GX1 - .05, y, .010), (.16, .16, .020), STEEL, bevel=.002))
    gallery += [bolt('Gallery post anchor', (GX1 - .05 + a, y + b, .027), .020, .014, 'Z', M['steel']) for a in (-.058, .058) for b in (-.058, .058)]
for x in (X_D - HALF, X_D + HALF):
    gallery += i_beam('Gallery bracket', (x, HALF + .045, 3.245), (x, GY1, 3.245), .10, .05, 2, STEEL)
    gallery += [kit.between('Gallery strut', (x, HALF + .040, 2.72), (x, GY1 - .06, 3.20), .020, STEEL, segments=12),
                kit.box('Gallery strut shoe', (x, HALF + .050, 2.71), (.08, .012, .14), STEEL, bevel=.002)]
bars = round((GX1 - GX0) / .042)
gallery += [kit.box('Gallery grating bar', (GX0 + (GX1 - GX0) * (k + .5) / bars, (GY0 + GY1) / 2, DECK_TOP - .013), (.005, GY1 - GY0, .026), M['steel'], bevel=0) for k in range(bars)]
gallery += [kit.box('Gallery grating rod', ((GX0 + GX1) / 2, GY0 + .04 + .087 * k, DECK_TOP - .004), (GX1 - GX0, .006, .007), M['steel'], bevel=0) for k in range(6)]
runs = [((GX0 + .02, GY0), (GX0 + .02, GY1)), ((GX0 + .02, GY1), (GX1 - .02, GY1)), ((X_D + .56, GY0), (GX1 - .02, GY0))]
for (xa, ya), (xb, yb) in runs:
    for z in (DECK_TOP + .55, DECK_TOP + 1.10):
        gallery.append(kit.between('Gallery hand rail', (xa, ya, z), (xb, yb, z), .015, RAIL, segments=10))
    gallery.append(kit.box('Gallery toe board', ((xa + xb) / 2, (ya + yb) / 2, DECK_TOP + .055), (abs(xb - xa) + .008, abs(yb - ya) + .008, .11), RAIL, bevel=0))
    count = max(1, round(math.hypot(xb - xa, yb - ya) / .60))
    gallery += [kit.cylinder('Gallery rail post', (xa + (xb - xa) * k / count, ya + (yb - ya) * k / count, DECK_TOP + .55), .015, 1.10, 'Z', RAIL, segments=10) for k in range(count + 1)]
gallery.append(kit.tube_path('Gallery chain', [(GX1 - .02, GY0, DECK_TOP + 1.05), (GX1, (GY0 + GY1) / 2, DECK_TOP + .92), (GX1 - .02, GY1, DECK_TOP + 1.05)], .005, M['steel'], bevel_resolution=1))
y_mid, rung = (GY0 + GY1) / 2, .20
for side in (-1, 1):
    gallery.append(kit.box('Ladder stringer', (X_LADDER, y_mid + side * rung, (DECK_TOP + 1.10) / 2), (.055, .012, DECK_TOP + 1.10), RAIL, bevel=0))
    gallery += [kit.box('Ladder tie', ((X_LADDER + GX1) / 2 - .02, y_mid + side * rung, z), (X_LADDER - GX1 + .04, .010, .05), RAIL, bevel=0) for z in (3.245, DECK_TOP + .55)]
gallery += [kit.cylinder('Ladder rung', (X_LADDER, y_mid, .277 * k), .011, 2 * rung, 'Y', M['steel'], segments=10) for k in range(1, 13)]
hoop_r = .36
hoop_x = X_LADDER + math.sqrt(hoop_r ** 2 - rung ** 2)
hoop = [(hoop_x + hoop_r * math.cos(math.radians(a)), y_mid + hoop_r * math.sin(math.radians(a))) for a in range(146, -147, -20)] + [(X_LADDER, y_mid - rung)]
for k in range(5):
    gallery.append(kit.tube_path('Ladder cage hoop', [(x, y, 2.30 + .53 * k) for x, y in hoop], .010, RAIL, resolution=1, bevel_resolution=1))
gallery += [kit.box('Ladder cage strap', (hoop_x + hoop_r * math.cos(math.radians(a)), y_mid + hoop_r * math.sin(math.radians(a)), 3.36), (.012, .012, 2.12), RAIL, bevel=0) for a in (106, 56, 0, -56, -106)]
kit.join(gallery, 'TowerGallery')

# Sizing cage: rings with PTFE rollers on six rods, carried by an arm frame that a spindle moves on two guide columns.
RINGS = [Z_DIE + FLH + .25 + .3 * k for k in range(4)]
for z in RINGS:
    tower.append(kit.torus('Cage ring', (X_D, 0, z), CAGE_R + .012, .0045, 'Z', M['stainless'], segments=30, sides=5))
    for k in range(12):
        a = TAU * (k + .5) / 12
        middle, along = Vector((X_D + (CAGE_R + .007) * math.cos(a), (CAGE_R + .007) * math.sin(a), z)), Vector((-math.sin(a), math.cos(a), 0)) * .013
        tower.append(kit.between('Cage roller', middle - along, middle + along, .0068, M['ceramic'], segments=6))
for k in range(6):
    a = TAU * k / 6
    tower.append(kit.cylinder('Cage rod', (X_D + (CAGE_R + .021) * math.cos(a), (CAGE_R + .021) * math.sin(a), Z_DIE + FLH + .70), .006, 1.0, 'Z', M['stainless'], segments=8))
Y_GUIDE = .36
tower += [kit.cylinder('Cage guide column', (X_D + dx, Y_GUIDE, 2.29), .013, 1.80, 'Z', M['chrome'], segments=16) for dx in (-.10, .10)]
tower += [kit.cylinder('Cage spindle', (X_D, Y_GUIDE, 2.29), .010, 1.80, 'Z', M['steel'], segments=12)]
tower += i_beam('Cage guide beam', (X_D - inner, HALF, 1.40), (X_D + inner, HALF, 1.40), .07, .06, 2, STEEL)
for z in (1.41, 3.17):
    tower.append(kit.box('Cage guide bracket', (X_D, (Y_GUIDE - .03 + HALF) / 2, z), (.28, HALF - Y_GUIDE + .03, .022), STEEL, bevel=.002))
tower += [kit.box('Cage spindle gearbox', (X_D, Y_GUIDE - .01, 1.355), (.08, .08, .08), M['cast'], bevel=.006),
          kit.cylinder('Cage spindle motor', (X_D + .10, Y_GUIDE - .01, 1.355), .034, .12, 'X', M['paint_accent'], segments=24)]
for z in (RINGS[1] + .06, RINGS[2] + .06):
    tower += [kit.box('Cage slide', (X_D, Y_GUIDE - .025, z), (.28, .020, .07), M['paint_dark'], bevel=.003), kit.box('Cage arm', (X_D, .240, z), (.035, .20, .035), M['paint_dark'], bevel=.003),
              kit.box('Cage arm shoe', (X_D, .136, z), (.12, .010, .05), M['paint_dark'], bevel=.002)]
    tower += [kit.cylinder('Cage slide bushing', (X_D + dx, Y_GUIDE, z), .022, .07, 'Z', M['steel'], segments=16) for dx in (-.10, .10)]
    tower += [kit.box('Cage shoe clamp', (X_D + dx, .117, z), (.018, .038, .03), M['steel'], bevel=.002) for dx in (-.055, .055)]
tower += [kit.box('Cage slide tie', (X_D + dx, Y_GUIDE - .040, (RINGS[1] + RINGS[2]) / 2 + .06), (.025, .010, RINGS[2] - RINGS[1]), M['paint_dark'], bevel=.002) for dx in (-.10, .10)]
for a in (90, 210, 330):                            # leads of the three bubble sensors, round the cage to its arm
    turn = [a + (90 - a if a < 270 else 450 - a) * k / 4 for k in range(5)]
    tower.append(kit.cable('Bubble sensor lead', [(X_D + .152 * math.cos(math.radians(b)), .152 * math.sin(math.radians(b)), Z_DIE + FLH + .25 + .10 * k / 4) for k, b in enumerate(turn if a != 90 else turn[:1])]
                           + [(X_D + .01, .17, RINGS[1] - .05), (X_D + .02, .30, RINGS[1] + .02)], M['cable'], .003))

# Column services: cable ladder up the left rear column, push buttons and signs at the operator's side
xc = X_D - HALF - .062
tower += [kit.box('Cable ladder rail', (xc, HALF + dy, 1.70), (.030, .004, 3.00), M['stainless'], bevel=0) for dy in (-.045, .045)]
tower += [kit.box('Cable ladder rung', (xc + .008, HALF, .30 + .28 * k), (.008, .09, .014), M['stainless'], bevel=0) for k in range(11)]
tower += [kit.box('Tower cable', (xc - .004, HALF - .030 + .017 * k, 1.70), (.011, .011, 2.96), M['cable' if k % 2 else 'rubber'], bevel=0) for k in range(4)]
tower += [*kit.button_box('Tower push buttons', X_D + HALF, -HALF - .108, 1.36, M, ('lamp_green', 'black', 'black', 'estop')),
          kit.box('Tower sign plate', (X_D + HALF, -HALF - .049, 1.12), (.12, .006, .16), M['steel'], bevel=.001),
          kit.decal('plate_line', (X_D + HALF, -HALF - .0525, 1.155), .10), kit.decal('general', (X_D + HALF, -HALF - .0525, 1.085), .10)]
kit.join(tower, 'Tower')


RN = NIP_D / 2000
# Nip roll bearing blocks, 90 mm across: narrower than the 100 mm rolls, so the closed nip (axes 101.2 mm apart, the
# two-ply film between the rolls) leaves 11.2 mm between the facing blocks. The kit's default block for a 50 mm radius is
# 105 mm, which made the closed blocks run 3.8 mm into each other.
NIP_BLOCK = .09
HALF_BLOCK = NIP_BLOCK / 2
assert 2 * (RN + T) - NIP_BLOCK > .01
# The film rises between the rolls: the left roll's +X side and the right roll's -X side both move up.
nip_left = kit.roll('NipLeft', X_D - RN - T, Z_NIP, RN, .35, M, 'haul', 3, FRAMES, -1, mat=M['rubber'], joint=False, block=NIP_BLOCK)
nip_right = kit.roll('NipRight', X_D + RN + T, Z_NIP, RN, .35, M, 'haul', 3, FRAMES, 1, mat=M['chrome'], joint=False, block=NIP_BLOCK)
# Nip actuator: the right (chrome) roll and its bearing blocks ride a carriage on two rails, pushed onto the film by two
# pneumatic cylinders on brackets; for threading the nip stands 40 mm open.
bpy.context.view_layer.update()
nip = kit.carrier('NipRollCarriage')
kit.mount([nip_right, bpy.data.objects['NipRight stand']], nip)
X_R = X_D + RN + T
Y_FRAME = .35 / 2 + .07                              # bearing-block line of the nip rolls
nip_cylinders = []
for y in (-Y_FRAME, Y_FRAME):
    nip_cylinders.append(kit.linked_cylinder('Nip cylinder', (X_R + .26, y, Z_NIP), (X_R + .14, y, Z_NIP), (X_R + HALF_BLOCK, y, Z_NIP), .025, .01, M,
                                             nip, inset=.03)[0])
OPEN = .04
kit.actuate(nip, FRAMES, (OPEN, 0, 0))

# Oscillating haul-off (Pack B: 180 deg total, 120 s period; grade C teaching values): the nip rolls, their carriage and
# cylinders and the collapsing frame stand on a frame that turns on a slewing ring on the tower deck, driven by a gear
# motor through a pinion on the ring's gear rim. Reversing +-90 deg about the bubble axis spreads the bubble's
# circumferential gauge bands across the width of the wound roll. The bubble between the frost line and the collapsing
# frame twists with it (it is round there, so the model turns only the collapsing part). A real haul-off turns the film
# back to its fixed path with turning bars; here the lay-flat twists back over a long free span to the fixed guide roll
# (see the take-off frame below).
OSC = math.radians(90)
frame_parts = [upright('Oscillation slewing ring outer race', DECK_TOP + .0005, DECK_TOP + .04, .3005, .36, M['steel'], 64),
               upright('Oscillation gear rim', DECK_TOP + .005, DECK_TOP + .035, .36, .375, M['steel_dark'], 64),
               upright('Oscillating frame base', DECK_TOP + .0405, DECK_TOP + .06, .3005, .45, M['paint_accent'], 64)]
BEAM_Z = DECK_TOP + .07                              # frame beams on the base, one under each bearing-block line
for y in (-Y_FRAME, Y_FRAME):
    frame_parts += [kit.box('Oscillating frame beam', (X_D, y, BEAM_Z), (.64, .04, .02), M['paint_accent'], bevel=.003),
                    kit.box('Nip roll post', (X_D - RN - T, y, (BEAM_Z + .01 + Z_NIP - HALF_BLOCK) / 2), (.04, .04, Z_NIP - HALF_BLOCK - BEAM_Z - .01),
                            M['paint_accent'], bevel=.003),
                    # The carriage rail runs 1 mm under the right roll's blocks (top at Z_NIP - HALF_BLOCK - 1 mm).
                    kit.box('Nip carriage rail', (X_D + .115, y, Z_NIP - HALF_BLOCK - .011), (.21, .03, .02), M['steel'], bevel=.002),
                    kit.box('Nip carriage rail post', (X_D + .21, y, (BEAM_Z + .01 + Z_NIP - HALF_BLOCK - .021) / 2),
                            (.03, .03, Z_NIP - HALF_BLOCK - .021 - BEAM_Z - .01), M['paint_accent'], bevel=.002),
                    kit.box('Nip cylinder bracket', (X_R + .27, y, Z_NIP), (.02, .07, .07), M['steel_dark'], bevel=.003),
                    kit.box('Nip cylinder bracket post', (X_R + .27, y, (BEAM_Z + .01 + Z_NIP - .035) / 2), (.03, .03, Z_NIP - .035 - BEAM_Z - .01),
                            M['steel_dark'], bevel=.002)]
    for d, x in ((-1, X_D - RN - T), (1, X_D + .21)):   # bolted feet and stiffeners of the posts
        frame_parts.append(kit.plate('Nip roll post stiffener', [(x + d * .018, y, BEAM_Z + .01), (x + d * .075, y, BEAM_Z + .01), (x + d * .018, y, BEAM_Z + .075)], .010, M['paint_accent']))
    frame_parts += [bolt('Oscillating frame beam bolt', (X_D + dx, y, BEAM_Z + .014), .016, .010, 'Z', M['steel']) for dx in (-.28, -.18, .05, .28)]
    # air hose from each nip cylinder port to the valve block on the front beam's right end
    port = Vector((X_R + .164, y, Z_NIP)) + Vector((-1, 0, 0)).orthogonal().normalized() * .031
    frame_parts.append(kit.cable('Nip cylinder air tube', [port, port + (port - Vector((port.x, y, Z_NIP))) * 1.2, (X_D + .27, y * .75, Z_NIP - .02), (X_D + .27, y * .3, BEAM_Z + .06)], M['hose_blue'], .004))
frame_parts += [bolt('Oscillating frame base bolt', (X_D + .42 * math.cos(TAU * (k + .5) / 16), .42 * math.sin(TAU * (k + .5) / 16), DECK_TOP + .064), .018, .010, 'Z', M['steel']) for k in range(16)]
frame_parts += [kit.box('Nip valve beam', (X_D + .27, 0, BEAM_Z), (.05, 2 * Y_FRAME - .04, .02), M['paint_accent'], bevel=.003),
                kit.box('Nip valve block', (X_D + .27, 0, BEAM_Z + .035), (.045, .17, .05), M['black'], bevel=.004),
                # drive of the rubber nip roll: gear head on its rear bearing block and a servo motor
                kit.box('Nip drive gear head', (X_D - RN - T, Y_FRAME + .086, Z_NIP), (.074, .056, .074), M['cast'], bevel=.008, segments=2),
                kit.cylinder('Nip drive motor', (X_D - RN - T, Y_FRAME + .150, Z_NIP), .031, .074, 'Y', M['black'], segments=28),
                kit.box('Nip drive connector', (X_D - RN - T, Y_FRAME + .160, Z_NIP + .038), (.026, .034, .024), M['black'], bevel=.003),
                kit.box('Nip sign plate', (X_D - .16, -Y_FRAME - .022, BEAM_Z + .045), (.12, .004, .060), M['steel'], bevel=.001),
                kit.decal('rollers', (X_D - .16, -Y_FRAME - .0245, BEAM_Z + .045), .115)]
kit.join(frame_parts, 'OscillatingFrame')
collapse = []                                        # collapsing frame slats converge on the nip; rails hang from the base
for side in (-1, 1):
    x0, x1 = X_D + side * (BUBBLE_R + .01), X_D + side * (RN + .004)
    for k in range(6):
        y = -LAYFLAT / 2 + LAYFLAT * k / 5
        collapse.append(kit.between('Collapsing slat', (x0, y, Z_COLLAPSE), (x1, y, Z_NIP - .06), .006, M['brass']))
    for y in (-.20, .20):
        collapse.append(kit.between('Collapsing frame rail', (x0, y, Z_COLLAPSE), (x1, y, Z_NIP - .06), .01, M['paint_dark']))
        f = (DECK_TOP + .05 - Z_COLLAPSE) / (Z_NIP - .06 - Z_COLLAPSE)
        hang = Vector((x0 + (x1 - x0) * f, y, DECK_TOP + .05))
        out = Vector((hang.x - X_D, hang.y, 0)).normalized() * .33
        collapse.append(kit.between('Collapsing frame hanger', hang, (X_D + out.x, out.y, DECK_TOP + .05), .008, M['paint_dark']))
kit.join(collapse, 'CollapsingFrame')
drive_at = Vector((math.cos(math.radians(45)), math.sin(math.radians(45)), 0))      # in front of the rear right column
gear = Vector((X_D, 0, DECK_TOP + .015)) + drive_at * .3905
motor_at = Vector((X_D, 0, DECK_TOP + .015)) + drive_at * .50
geared = small_motor('Oscillation drive motor', motor_at + Vector((0, 0, .083)), .035, .10, down=True)
kit.join([upright('Oscillation slewing ring inner race', DECK_TOP, DECK_TOP + .04, .26, .2995, M['steel_dark'], 64), geared,
          kit.cylinder('Oscillation drive pinion', gear + Vector((0, 0, .005)), .015, .03, 'Z', M['steel_dark']),
          kit.between('Oscillation drive gearbox', gear, motor_at, .016, M['cast'], segments=16),
          kit.cylinder('Oscillation drive gear case', motor_at + Vector((0, 0, .004)), .042, .034, 'Z', M['cast'], segments=28)], 'OscillationDrive')
RG = GUIDE_D / 2000
# The lay-flat rises RISE from the nip, through the roof opening, tangent to the first top guide on the take-off frame,
# runs across to the second guide, drops outside the tower columns, wraps under the lower guide and runs to the winder.
top_guide = (X_D + RG + T / 2, Z_NIP + RISE)
top_guide2 = (X_D + .55, Z_NIP + RISE)
low_guide = (top_guide2[0] + 2 * RG + T, .45)
FILM_Z = low_guide[1] - RG - T / 2
kit.roll('TowerGuideRoll', top_guide[0], top_guide[1], RG, .35, M, 'haul', turns_of(GUIDE_D), FRAMES, 1, mat=M['steel'], joint=False)
kit.roll('TowerGuideRoll2', top_guide2[0], top_guide2[1], RG, .35, M, 'haul', turns_of(GUIDE_D), FRAMES, 1, mat=M['steel'], joint=False)
kit.roll('LowerGuideRoll', low_guide[0], low_guide[1], RG, .35, M, 'haul', turns_of(GUIDE_D), FRAMES, -1, mat=M['steel'], joint=False)
# Take-off frame on the roof: a beam under each bearing-block line of the two top guide rolls, on four posts that stand
# clear of the rising, twisting lay-flat (teaching values, grade C).
GUIDE_BLOCK = kit.bearing_block(RG)
TAKEOFF_BEAM = top_guide[1] - GUIDE_BLOCK / 2 - .021  # beam centre: its top 1 mm under the blocks
takeoff = []
for y in (-Y_FRAME, Y_FRAME):
    takeoff.append(kit.box('Take-off frame beam', ((top_guide[0] + top_guide2[0]) / 2, y, TAKEOFF_BEAM),
                           (top_guide2[0] - top_guide[0] + GUIDE_BLOCK, .04, .04), M['paint_mid'], bevel=.004))
    takeoff += [kit.box('Take-off frame post', (x, y, (ROOF_Z + .03 + TAKEOFF_BEAM - .02) / 2), (.04, .04, TAKEOFF_BEAM - .02 - ROOF_Z - .03),
                        M['paint_mid'], bevel=.004) for x in (top_guide[0], top_guide2[0])]
    for x, d in ((top_guide[0], 1), (top_guide2[0], -1)):
        takeoff += [kit.box('Take-off frame foot', (x, y, ROOF_Z + .035), (.09, .05, .010), M['paint_mid'], bevel=.002),
                    kit.between('Take-off frame knee', (x + d * .012, y, TAKEOFF_BEAM - .19), (x + d * .17, y, TAKEOFF_BEAM - .012), .010, M['paint_mid'], segments=10)]
        takeoff += [bolt('Take-off frame bolt', (x + a, y, ROOF_Z + .045), .014, .010, 'Z', M['steel']) for a in (-.034, .034)]
    takeoff.append(kit.between('Take-off frame brace', (top_guide[0] + .02, y, ROOF_Z + .07), (top_guide2[0] - .02, y, TAKEOFF_BEAM - .24), .006, M['steel'], segments=8))
takeoff += [kit.box('Take-off frame tie', (top_guide[0] + dx, 0, TAKEOFF_BEAM), (.04, 2 * Y_FRAME - .04, .04), M['paint_mid'], bevel=.004) for dx in (.16, .36)]
kit.join(takeoff, 'TakeOffFrame')
RW = WOUND_D / 2000
winder = kit.roll('Winder', X_W, FILM_Z - T / 2 - RW, RW, LAYFLAT + .02, M, 'winder', 2, FRAMES, 1, mat=M['film'], marks=3,
                  joint=False)
kit.join([kit.cylinder('Winder core', (0, 0, 0), CORE_D / 2000, LAYFLAT + .12, 'X', M['core'], segments=32)], 'Winder_core').parent = winder
# Floor frame of the down-run guide roll and the winder: two box beams on feet, a post under each guide-roll bearing,
# plate side frames under the winder bearings, the winding drive behind and a chuck, trip bar and controls in front.
AXIS_W, PEDESTAL_TOP = winder.location.z, winder.location.z - kit.bearing_block(RW) / 2 - .001
BEAM_X, Y_WIND = (low_guide[0] - .10, X_W + .24), LAYFLAT / 2 + .01 + .07
stand = []
for side in (-1, 1):
    y, y_side = side * Y_FRAME, side * Y_WIND
    guide_top = low_guide[1] - GUIDE_BLOCK / 2 - .001
    stand += [kit.box('Winder floor beam', (sum(BEAM_X) / 2, side * .225, .085), (BEAM_X[1] - BEAM_X[0], .06, .07), M['paint_dark'], bevel=.004),
              kit.box('Guide roll post', (low_guide[0], y, (.12 + guide_top) / 2), (.05, .05, guide_top - .12), M['paint_mid'], bevel=.004),
              kit.box('Guide roll post cap', (low_guide[0], y, guide_top - .006), (.10, .078, .012), M['paint_mid'], bevel=.002),
              kit.plate('Guide roll gusset', [(low_guide[0] + .025, y, .12), (low_guide[0] + .11, y, .12), (low_guide[0] + .025, y, .24)], .010, M['paint_mid']),
              kit.plate('Winder side frame', [(X_W - .20, y_side, .12), (X_W + .20, y_side, .12), (X_W + .20, y_side, .15), (X_W + .075, y_side, PEDESTAL_TOP), (X_W - .075, y_side, PEDESTAL_TOP), (X_W - .20, y_side, .15)],
                        .045, M['paint_accent'])]
    stand += [kit.leveling_mount('Winder mount', (x, side * .225, 0), M, r=.036) for x in (BEAM_X[0] + .06, BEAM_X[1] - .06)]
stand += [kit.box('Winder cross tie', (x, 0, .085), (.06, .39, .06), M['paint_dark'], bevel=.004) for x in (BEAM_X[0] + .03, X_W - .22, BEAM_X[1] - .03)]
stand += [small_motor('Winder motor', (X_W, .445, AXIS_W), .058, .15), kit.box('Winder gear head', (X_W, .315, AXIS_W), (.14, .09, .14), M['cast'], bevel=.012, segments=2),
          kit.box('Winder drive foot', (X_W, .34, (AXIS_W - .06) / 2), (.12, .12, AXIS_W - .06), M['paint_dark'], bevel=.004),
          kit.cylinder('Winder shaft chuck', (X_W, -Y_WIND - .068, AXIS_W), .040, .030, 'Y', M['steel_dark'], segments=28),
          kit.box('Winder chuck lever', (X_W + .035, -Y_WIND - .088, AXIS_W + .020), (.09, .010, .020), M['estop'], bevel=.003)]
trip = [(X_W - .22, -.36, .02), (X_W - .22, -.36, .19), (X_W + .22, -.36, .19), (X_W + .22, -.36, .02)]
stand += kit.pipe_run('Winder trip bar', trip, .012, M['warning'], M)
stand += [kit.box('Winder trip bar foot', (x, -.36, .006), (.08, .08, .012), M['warning'], bevel=.002) for x in (X_W - .22, X_W + .22)]
stand += [kit.box('Winder control post', (X_W + .36, -.28, .50), (.05, .05, .98), M['paint_mid'], bevel=.004), kit.box('Winder control post foot', (X_W + .36, -.28, .006), (.18, .18, .012), M['paint_mid'], bevel=.002),
          kit.box('Winder controls', (X_W + .36, -.29, 1.07), (.22, .09, .26), M['paint'], bevel=.008, segments=2),
          kit.box('Winder display', (X_W + .36, -.336, 1.125), (.15, .004, .085), M['screen'], bevel=0),
          kit.box('Winder sign plate', (X_W + .36, -.307, .82), (.11, .004, .055), M['steel'], bevel=0), kit.decal('rollers', (X_W + .36, -.3095, .82), .105)]
for k, key in enumerate(('lamp_green', 'black', 'lamp_amber', 'estop')):
    stand += [kit.cylinder('Winder button ring', (X_W + .295 + .043 * k, -.337, 1.02), .014, .008, 'Y', M['steel'], segments=18),
              kit.cylinder('Winder button', (X_W + .295 + .043 * k, -.343, 1.02), .015 if key == 'estop' else .010, .010, 'Y', M[key], segments=18)]
kit.join(stand, 'WinderStand')

# Lay-flat film: up out of the nip, over the top guide, down the tower, round the lower guide, to the winder. The rise from
# the nip to the first guide is built in 12.5 mm pieces so that it can twist smoothly with the oscillating haul-off.
top = Vector((X_D, 0, Z_NIP))
path = [top, Vector((X_D, 0, top_guide[1]))]
path += kit.arc_xz(top_guide[0], top_guide[1], RG + T / 2, 180, 90, 8)[1:]
path += kit.arc_xz(top_guide2[0], top_guide2[1], RG + T / 2, 90, 0, 8)
path += kit.arc_xz(low_guide[0], low_guide[1], RG + T / 2, 180, 270, 8)
path += [Vector((X_W, 0, FILM_Z))]
rise_pieces = kit.thread_web('FlattenedFilmWebRise', path[:2], LAYFLAT, T * 2, M['film'], step=.0125, s_from=S_NIP)
kit.thread_web('FlattenedFilmWeb', path[1:], LAYFLAT, T * 2, M['film'], s_from=S_NIP + RISE)
S_END = S_NIP + kit.path_length(path)

# The oscillating frame carries the nip, its carriage and cylinders, the collapsing frame, the collapsing part of the
# bubble and the lay-flat just above the nip rolls. Higher up, the rise twists back: each piece between 62.5 mm (clear
# of the nip rolls) and 1.2 m (below the first guide roll) turns with its own share of the frame angle, falling to 0.
# Over this 1.14 m free span (4.5 lay-flat widths) a 90 deg twist stretches the film edges by about
# (theta W/2)^2 / (2 L^2) = 1.5 % more than the centre line; the former 137.5 mm span needed about 100 %, which no film
# takes. A real haul-off avoids the twist with turning bars, which the model does not build.
TWIST = (.0625, RISE - .05)
EDGE_STRAIN = (OSC * LAYFLAT / 2) ** 2 / (2 * (TWIST[1] - TWIST[0]) ** 2)
assert TWIST[1] - TWIST[0] > 4 * LAYFLAT and EDGE_STRAIN < .02, EDGE_STRAIN
bpy.context.view_layer.update()
haul_off = kit.carrier('HaulOffCarrier', group='oscillate')
kit.mount([nip_left, bpy.data.objects['NipLeft stand'], nip, *nip_cylinders, bpy.data.objects['OscillatingFrame'],
           bpy.data.objects['CollapsingFrame'], *collapsing], haul_off)


def oscillation(f):
    """Haul-off angle over the step: from the centre to +90 deg, then reversing through the centre to -90 deg, starting,
    reversing and stopping gently (one sweep of the 120 s, 180 deg total reversing cycle)."""
    if f <= 1 / 3:
        return OSC * kit.smoothstep(3 * f)
    return OSC * (1 - 2 * kit.smoothstep((f - 1 / 3) * 1.5))


twist_carriers = []
for k, piece in enumerate(rise_pieces):
    z = (piece['thread_s'][0] + piece['thread_s'][1]) / 2 - S_NIP
    share = min(1.0, max(0.0, (TWIST[1] - z) / (TWIST[1] - TWIST[0])))
    if share == 1.0:
        kit.mount([piece], haul_off)
    elif share > 0:
        twist = kit.carrier('HaulOffTwist%03d' % k, group='oscillate')
        kit.mount([piece], twist)
        kit.turn_about(twist, FRAMES, (X_D, 0, 0), 'Z', lambda f, share=share: share * oscillation(f))
        twist['share'] = round(share, 5)
        twist_carriers.append(twist)
kit.turn_about(haul_off, FRAMES, (X_D, 0, 0), 'Z', oscillation)

# Flow markers: pellets, melt in the screw, film meridian lines up the bubble, then along the lay-flat film
pellets = kit.catmull([(ext['throat_x'], 0, AX + .75), (ext['throat_x'], 0, AX + .35), (ext['throat_x'], 0, AX + .06)], 6)
kit.ride('FeedPellet', pellets, 8, kit.path_length(pellets) / 8, 2 * kit.path_length(pellets), M['pellet'], .005, FRAMES, 'pellet',
         group='resin')
melt = [Vector((ext['throat_x'], 0, AX + D * .42)), Vector((-.01, 0, AX + D * .42))]
kit.ride('MeltMarker', melt, 12, kit.path_length(melt) / 12, 2 * kit.path_length(melt) / 12, M['polymer_marker'], .006, FRAMES,
         group='resin')
for k, theta in enumerate((math.pi, math.pi / 2)):          # meridians facing the viewer: lay-flat edge (-Y) and +X
    meridian = []
    for h in heights:
        a, b = bubble_section(h)
        meridian.append(Vector((X_D + (b + .003) * math.sin(theta), (a + .003) * math.cos(theta), Z_DIE + h)))
    kit.ride('BubbleMarker%s' % 'AB'[k], meridian, math.ceil(kit.path_length(meridian) / (TRAVEL / 3)), TRAVEL / 3, TRAVEL,
             M['polymer_marker'], .008, FRAMES)
lay = [Vector((p.x, -LAYFLAT / 2 + .02, p.z)) for p in path]
kit.ride('FilmMarker', lay, math.ceil(kit.path_length(lay) / (TRAVEL / 3)), TRAVEL / 3, TRAVEL, M['polymer_marker'], .006, FRAMES)
# Warm air from the ring lip rising along the bubble (group "hotair"): it leaves the lip at about 75 mm radius and hugs the
# BUR 2 bubble above the draw-down, up to about 250 mm past the frost line. Three sweeps per loop (illustrative speed).
for k, theta in enumerate((math.pi, math.pi / 2)):
    rise = []
    for h in [.055 + (FLH + .25 - .055) * i / 30 for i in range(31)]:
        a, b = bubble_section(h)
        r_y, r_x = max(.075, a + .012), max(.075, b + .012)
        rise.append(Vector((X_D + r_x * math.sin(theta), r_y * math.cos(theta), Z_DIE + h)))
    length = kit.path_length(rise)
    kit.ride('HotAirMarker%s' % 'AB'[k], rise, 10, length / 10, 3 * length, M['hot_air'], .007, FRAMES, group='hotair')
# IBC air inside the BUR 2 bubble (group "ibc"): supply air (blue) leaves the nozzle ring, spreads to 12 mm inside the film
# and sweeps up it to 300 mm past the frost line; exhaust air (violet) turns in from the upper bubble and is drawn down
# into the stack top. Three sweeps per loop (illustrative speed), on meridians between the warm-air markers outside.
M['ibc_supply'] = kit.material('Air / IBC supply (marker)', '#3E8EDE', 0, .4, alpha=.75)
M['ibc_exhaust'] = kit.material('Air / IBC exhaust (marker)', '#9B6FD0', 0, .4, alpha=.75)
inside = lambda h: min(bubble_section(h)) - .012
for k, theta in enumerate((math.pi * .75, math.pi * 1.25)):
    up = []
    for h in [IBC_NOZZLE + (FLH + .30 - IBC_NOZZLE) * i / 40 for i in range(41)]:
        s = kit.smoothstep((h - IBC_NOZZLE) / .07)
        r = .03 * (1 - s) + inside(h) * s
        up.append(Vector((X_D + r * math.sin(theta), r * math.cos(theta), Z_DIE + h)))
    length = kit.path_length(up)
    kit.ride('IBCSupplyMarker%s' % 'AB'[k], up, 10, length / 10, 3 * length, M['ibc_supply'], .006, FRAMES, group='ibc')
for k, theta in enumerate((math.pi, math.pi / 2)):
    down = [Vector((X_D + r * math.sin(theta), r * math.cos(theta), Z_DIE + h))
            for r, h in [(inside(.66), .66), (.05, .54), (.035, .42), (.02, .32), (0, IBC_TOP + .024)]]
    down = kit.catmull(down, 8)
    length = kit.path_length(down)
    kit.ride('IBCExhaustMarker%s' % 'AB'[k], down, 8, length / 8, 3 * length, M['ibc_exhaust'], .006, FRAMES, group='ibc')

kit.cabinet('Control cabinet', (ext['x_rear'] - .2, .95, 0), (ext['x_rear'] + .7, 1.35, 1.95), M)
kit.stack_light('Stack light', (ext['x_rear'] + .1, 1.15, 1.95), M)
kit.dryer('Resin dryer', ext['throat_x'] + .15, .98, M, ext['hopper_ports'])
kit.plant_services('Plant services', ext['x_rear'] - .3, X_W + .4, 1.78, M, drops=(-.55, 1.20))
kit.hmi_pedestal('Operator panel', (ext['x_rear'] + .3, -.70, 0), (ext['x_rear'] + .3, -.70, 1.42), M)
kit.bake_linear()

# Start-up: screw and roll turns follow the steady line ratios (11 screw turns per 0.94 m of film). The hot air ring step
# heats the ring air from 25 C to the in-house 60 C set point before the bubble is inflated.
AIR_SETPOINT = 60
SCREW_PER_M, NIP_PER_M = TURNS['screw'] / TRAVEL, 1000 / (math.pi * NIP_D)
WIND = 2.0                                           # metres of lay-flat wound during the winding step (compressed growth)
STARTUP, CONTROLS = kit.startup(
    ['예열과 온도 안정화가 끝난 모형입니다. 열풍 에어링 60 °C와 BUR 2는 이 예제의 값입니다. 닙을 닫고 버블을 만든 뒤 내부 공기 순환과 권취를 살펴보세요.',
     'The model starts after warm-up and soaking. Ring air at 60 °C and BUR 2 are example values. Follow nip closure, bubble inflation, internal air circulation and winding.'],
    [kit.step('screw', ['압출 시작 · 스크류 회전', 'Start extruding · screw'],
              ['스크류 슬라이더를 움직여 튜브가 환형 다이에서 케이지와 접힘 프레임을 지나 열린 닙롤까지 올라가는지 확인하세요.',
               'Move the screw slider and trace the tube from the annular die through the cage and collapsing frame to the open nip rolls.'],
              once=True, spin={'screw': [round(S_NIP * SCREW_PER_M, 4), 0]}, thread=[0, S_NIP]),
     kit.step('nip', ['닙롤 닫힘 · 공압 실린더', 'Close the nip · pneumatic cylinders'],
              ['튜브가 닙롤 사이에 들어왔습니다. 공압 실린더로 오른쪽 닙롤을 밀어 닫으세요. 닫힌 닙이 튜브 위쪽을 막아야 버블에 공기를 넣을 수 '
               '있습니다.',
               'The tube is between the nip rolls. Close the right roll with the pneumatic cylinders; the closed nip seals the '
               'top of the tube so the bubble can hold air.'],
              needs=['screw'], move='nip'),
     kit.step('air', ['열풍 에어링 기동 · 60 °C', 'Start the hot air ring · 60 °C'],
              ['블로어를 켜고 인라인 히터로 에어링 공기를 60 °C까지 올리세요. 히터는 블로어가 돌고 풍량 스위치가 풍량을 확인해야 켜지며, '
               '과열 차단기가 따로 지킵니다. 목표는 프로스트 라인 위에서 수지(필름) 온도를 60 °C로 맞추는 것입니다. 반결정성 PHA(S1000P)는 '
               '60 °C에서 결정화가 빨라져 빨리 굳고, 굳은 필름은 닙과 권취 롤에서 서로 붙지(블로킹) 않습니다. 60 °C는 사내 실험·운전 경험·DSC '
               '데이터에 근거한 사내 운전 기준입니다(사내 DSC: S1000P 4HB 3.3–5.3 mol%의 60 °C 반결정화 시간 7–28초). 공개 문헌도 '
               'P(3HB-co-4HB)가 약 60 °C에서 빠르게 결정화한다고 보고하며(CJ제일제당 공동 연구 등), P(3HB-co-4HB) 배합 필름에 에어링 공기 '
               '60 °C를 쓴 특허 실시예(CN118222074A)도 있습니다. 공기가 너무 차가우면 필름이 60 °C 아래로 빨리 식어 결정화가 느려질 수 '
               '있습니다. 비결정성 A1000P에는 해당하지 않습니다.',
               'Start the blower and let the inline heater bring the ring air to 60 °C. The heater can only switch on while the '
               'blower runs and the airflow switch confirms flow, and an independent high-limit guards it. The aim is a resin (film) '
               'temperature of 60 °C above the frost line. Semi-crystalline PHA (S1000P) crystallizes fast at 60 °C, so the film '
               'sets quickly and does not stick to itself (block) in the nip or on the winder. 60 °C is the in-house operating '
               'standard, based on in-house trials, line experience and DSC data (in-house DSC: 60 °C crystallization half-time of '
               '7–28 s for S1000P with 3.3–5.3 mol% 4HB). Published work also finds that P(3HB-co-4HB) crystallizes fast at about '
               '60 °C (including a study co-authored by CJ CheilJedang), and a patent example blew a P(3HB-co-4HB) compound film '
               'with 60 °C ring air (CN118222074A). Air that is too cold can cool the film below 60 °C quickly and slow its '
               'crystallization. It does not apply to amorphous A1000P.'],
              needs=['screw'], spin={'hotair': [3.4, 0]}, reveal=['hotair'],
              readout={'from': 25, 'to': AIR_SETPOINT, 'unit': '°C', 'digits': 1}),
     kit.step('inflate', ['버블 팽창 · BUR 1→2', 'Inflate the bubble · BUR 1 to 2'],
              ['닙이 튜브를 막았습니다. 다이 중앙으로 공기를 넣어 버블을 BUR 2(지름 160 mm, 레이플랫 251 mm)까지 부풀리세요. PHA의 BUR과 '
               '동결선 권장 범위는 정해져 있지 않습니다.',
               'The nip seals the tube. Blow air through the die centre to inflate the bubble to BUR 2 (160 mm bubble, 251 mm '
               'lay-flat); no PHA BUR or frost-line range is established.'],
              needs=['nip', 'air'], morph='inflate'),
     kit.step('ibc', ['IBC 기동 · 공급/배기', 'Start the IBC · supply and exhaust'],
              ['버블이 BUR 2로 섰습니다. IBC 공급·배기 블로어를 켜세요. 공급 공기는 다이 중앙의 스택 노즐에서 나와 필름 안쪽을 따라 올라가며 '
               '열을 빼앗고, 데워진 공기는 스택 위 흡입구로 빠집니다. 케이지의 초음파 센서 3개가 버블 지름을 재고, 제어기가 배기량을 맞춰 '
               'BUR 2를 유지합니다. IBC 공기 온도는 PHA 근거가 없어 정하지 않았습니다(비결정성 CA1240PF TDS는 냉각 공기를 권장).',
               'The bubble stands at BUR 2. Start the IBC supply and exhaust blowers: supply air leaves the nozzles of the stack '
               'in the die centre and sweeps up the inside of the film, taking heat away, and the warmed air is drawn into the '
               'stack top. Three ultrasonic sensors on the cage measure the bubble and the controller trims the exhaust to hold '
               'BUR 2. No IBC air temperature is set, for lack of a PHA source (the amorphous CA1240PF TDS recommends cooling air).'],
              needs=['inflate'], spin={'ibc': [3.4, 0]}, reveal=['ibc']),
     kit.step('haul', ['닙롤 이송', 'Draw with the nip rolls'],
              ['IBC가 버블을 잡고 있습니다. 닙롤을 돌려 접힌 필름을 타워 위 가이드 롤을 지나 권취기까지 보내세요. 이송이 시작되면 모형은 닙, '
               '에어링 온도, 버블 크기와 IBC를 고정합니다.',
               'The IBC holds the bubble. Run the nip rolls to draw the lay-flat film over the tower guide rolls to the winder; '
               'the model holds the nip, the air-ring temperature, the bubble size and the IBC once drawing starts.'],
              needs=['ibc'], locks=['nip', 'air', 'inflate', 'ibc'], once=True, thread=[S_NIP, S_END],
              spin={'haul': [round((S_END - S_NIP) * NIP_PER_M, 4), 0], 'screw': [round((S_END - S_NIP) * SCREW_PER_M, 4), 0]}),
     kit.step('winder', ['권취 시작', 'Start winding'],
              ['필름이 권취 코어에 닿았습니다. 권취기를 돌려 두 겹 레이플랫을 감으세요. 모형은 76 mm 코어에서 150 mm 권취 롤까지를 압축해 '
               '보여줍니다.',
               'The film has reached the winder core. Turn the winder to wind the two-ply lay-flat; the model compresses the '
               'growth from the 76 mm core to a 150 mm roll.'],
              needs=['haul'], once=True,
              spin={'winder': [round(WIND * 1000 / (math.pi * (CORE_D + WOUND_D) / 2), 4), 0], 'haul': [round(WIND * NIP_PER_M, 4), 0],
                    'screw': [round(WIND * SCREW_PER_M, 4), 0]},
              wind={'node': 'Winder_body', 'core': round(CORE_D / WOUND_D, 4)}),
     kit.step('oscillate', ['오실레이팅 인취 · ±90° 반전', 'Oscillating haul-off · ±90° reversing'],
              ['권취가 시작되었습니다. 오실레이팅 인취를 돌리세요. 닙롤, 실린더, 접힘 프레임을 실은 프레임이 데크의 선회 베어링 위에서 버블 축을 '
               '중심으로 좌우 90°씩(총 180°, 한 주기 120 s) 천천히 반전 회전하며, 버블 둘레의 두께 편차가 권취 롤 폭 전체로 퍼집니다. 슬라이더는 '
               '가운데 → +90° → −90°의 한 번 반전입니다. 실제 장치는 터닝 바로 필름 방향을 바로잡지만, 모형은 닙 위 약 1.1 m 자유 구간에서 '
               '필름이 완만하게 비틀리는 것으로 나타냅니다.',
               'Winding has started. Start the oscillating haul-off: the frame that carries the nip rolls, their cylinders and the '
               'collapsing frame turns on a slewing ring on the deck, reversing 90° each way about the bubble axis (180° total, '
               '120 s per cycle), so the bubble’s circumferential gauge bands spread across the width of the wound roll. The '
               'slider runs one reversal: centre, +90°, then -90°. A real haul-off straightens the film with turning bars; the '
               'model shows it as a gentle twist of the film over a free span of about 1.1 m above the nip.'],
              needs=['winder'], move='oscillate')],
    ['기동 완료 · "자동 공정으로 돌아가기"를 누른 뒤 "재생"을 누르면 정상 운전(5 m/min)을 재생합니다.',
     'Start-up complete. Choose "Return to cycle" then "Play" to see steady running at 5 m/min.'],
    LOOP, pinned={'nip': 1, 'oscillate': 0})
MODEL_TOP = top_guide[1] + RG + .01                 # the lay-flat over the top guide rolls
centre = [(ext['x_rear'] + X_W + .3) / 2, round(MODEL_TOP / 2, 3), 0]
META = {
    'id': 'blownfilm', 'duration': LOOP, 'frames': [0, FRAMES],
    'poster': 'assets/equipment/blownfilm-motion-poster.png', 'model': 'assets/equipment/blownfilm-motion.glb',
    'center': centre, 'span': [X_W + .3 - ext['x_rear'] + .4, round(MODEL_TOP + .2, 3)], 'heightRatio': .62, 'zoom': [.7, 12],
    'controls': CONTROLS, 'startup': STARTUP,
    'views': [{'key': 'all', 'label': ['전체 라인', 'Whole line'], 'center': centre, 'zoom': 1},
              kit.camera_view('screw', ['스크류·배럴 단면', 'Screw & barrel cutaway'], (-.6, 0, AX), (1.2, -6.0, 5.2), 3.4),
              kit.camera_view('die', ['환형 다이·에어링·동결선', 'Annular die, air ring & frost line'], (X_D, 0, Z_DIE + .15), (1.5, -6.0, 3.0), 5),
              kit.camera_view('finish', ['접힘·닙롤', 'Collapse & nip'], (X_D, 0, Z_NIP - .3), (1.5, -6.0, 2.0), 3.5)],
    'heat': {'input': 'process', 'reference': 'process',
             'title': ['배럴·다이 존 온도 (입력한 설정값)', 'Barrel and die zone temperatures (entered set points)'],
             'note': kit.PROCESS_HEAT_NOTE, 'scale_labels': {'melt': ['배럴·다이', 'Barrel & die'], 'tool': ['에어링 공기', 'Air-ring air']},
             'zones': kit.extruder_heat(ext, ['zone1', 'zone2', 'zone3', 'zone4'])
             + [kit.heat_vband('die', 'die', ['환형 다이', 'Annular die'], X_D, 0, Z_DIE - .27, Z_DIE - .01, .125, full=True),
                kit.heat_vband('air', 'airTemp', ['에어링 공기', 'Air-ring air'], X_D, 0, Z_DIE + .002, Z_DIE + .052, .128, group='tool', full=True)]},
    'stages': [['용융 공급', 'Melt feed'], ['버블 성형·동결선', 'Bubble & frost line'], ['냉각·인취', 'Cool & haul off'],
               ['접힘·권취', 'Collapse & wind']],
    'turns': TURNS,
    'study': {'rpm': round(RPM['screw'], 1), 'speed': LINE_SPEED, 'diameter': NIP_D},
    'teaching': {'time_scale': 1, 'line_speed_m_min': LINE_SPEED, 'bur': BUR, 'die_mm': DIE_R * 2000, 'bubble_mm': BUBBLE_R * 2000,
                 'layflat_mm': round(LAYFLAT * 1000, 1), 'frost_line_mm': FLH * 1000, 'die_to_nip_mm': 2500, 'collapsing_mm': 700,
                 'cage_inside_mm': CAGE_R * 2000, 'rpm': {key: round(value, 3) for key, value in RPM.items()},
                 'roll_mm': {'nip': NIP_D, 'guide': GUIDE_D, 'winder_now': WOUND_D, 'core': CORE_D},
                 'air_ring_air_c': AIR_SETPOINT,
                 'oscillation': {'total_deg': round(math.degrees(2 * OSC)), 'period_s': 120,
                                 'twist_mm': [round(TWIST[0] * 1000, 1), round(TWIST[1] * 1000, 1)],
                                 'twist_edge_strain_pct': round(EDGE_STRAIN * 100, 2)},
                 'loop_note': 'Real time: steady bubble (no breathing); the nip rolls turn three times per loop and the winder twice.'},
    'spec': {'basis': 'Pack B grade C teaching values; brand-neutral; not an OEM drawing or a PHA BUR or frost-line setting',
             'screw_d_mm': 40, 'l_d': 30, 'die_mm': 80, 'air_ring_od_mm': 240, 'bur': BUR, 'layflat_mm': round(LAYFLAT * 1000, 1),
             'frost_line_mm': 320, 'cage_inside_mm': 200, 'die_to_nip_mm': 2500, 'collapsing_mm': 700, 'nip_mm': '100, face 350', 'nip_threading_open_mm': OPEN * 1000, 'nip_cylinders': 2,
             'hot_air_ring': {
                 'train': ['inlet filter', 'centrifugal blower (VFD)', 'airflow (differential pressure) switch', 'inline electric heater',
                           'insulated manifold and four insulated hoses', 'dual-lip air ring with plenum sensor', 'PID controller (SCR)',
                           'independent manual-reset high-limit'],
                 'air_setpoint_c': AIR_SETPOINT,
                 'setpoint_basis': 'In-house practice for semi-crystalline P(3HB-co-4HB) (S1000P), given by the user on 2026-10-17. '
                                   'Literature context: PHB overall crystallization half-time minimum about 30 s at 60-70 C '
                                   '(Macromolecules 59:379, 2026); PHBH crystallizes fastest when cooled to 50-70 C (US 10030117); '
                                   'spherulite growth peaks at 75-90 C for PHB/PHBV; no published value for 2-5 mol% 4HB.',
                 'air_flow_m3_h': [150, 300], 'heater_kw': 6, 'heater_sizing': 'P = Q rho cp dT (20 -> 60 C) plus 25-50 % losses',
                 'high_limit_c': [80, 90],
                 'interlocks': ['heater only with blower running and airflow switch made', 'independent manual-reset high-limit',
                                'blower run-on after the heater stops', 'E-stop'],
                 'not_for': 'amorphous A1000P (no crystallization; CJ film TDS CA1240PF uses chilled air and IBC)',
                 'grade': 'C teaching values; not an OEM drawing',
                 'sources': 'docs/research/pha-blown-film-hot-air-ring-20261017.md'},
             'oscillating_haul_off': {
                 'type': 'nip, carriage, cylinders and collapsing frame on a frame turning on a slewing ring (gear motor and pinion)',
                 'total_deg': round(math.degrees(2 * OSC)), 'period_s': 120,
                 'film_above_nip': 'twists back to the fixed guide roll on the take-off frame over a free span 62.5-1200 mm above the '
                                   'nip, about 1.5 % edge strain at 90 deg, (theta W/2)^2 / (2 L^2); turning bars are not modelled',
                 'grade': 'C teaching values (Pack B); not an OEM drawing'},
             'ibc': {
                 'train': ['supply blower', 'die-centre supply channel', 'stack with nozzle ring', 'stack-top exhaust intake',
                           'exhaust blower', 'three ultrasonic bubble-diameter sensors on the cage', 'IBC controller (trims the exhaust)'],
                 'stack_mm': {'od': IBC_R * 2000, 'height': IBC_TOP * 1000, 'nozzle_height': IBC_NOZZLE * 1000},
                 'air_temperature': 'not set (no PHA source); the amorphous CA1240PF TDS recommends cooling air for ring and IBC',
                 'grade': 'C teaching values (Pack B: optional, separate supply and exhaust); not an OEM drawing'},
             'winder': '76 mm core to 450 mm, two-ply lay-flat',
             'sources': 'output/research/pha-equipment-realism-20261017/pack-b-answer-notes.md'},
}

kit.floor('Floor', ext['x_rear'] - .3, X_W + .5, -.9, 1.45, M)
kit.publish(OUT, META, round(FRAMES * .4), 'die', 'Teaching rig; Pack B teaching dimensions, steady BUR 2 bubble, no PHA BUR, frost-line or cooling setting.',
            [nip, haul_off] + twist_carriers)
lines.write_manifest()
print('BLOWNFILM_EXPORT_OK', flush=True)
