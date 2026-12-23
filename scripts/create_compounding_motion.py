"""Real-scale co-rotating twin-screw compounding line (brand-neutral teaching model).

blender -b --factory-startup --python scripts/create_compounding_motion.py

Dimensions follow output/research/pha-equipment-realism-20261017/pack-b-answer-notes.md. They are grade C
teaching values unless noted, not an OEM drawing:
- D32 screws over 40D in ten 4D barrel blocks, with self-wiping bilobal elements;
- torque-splitting gearbox and a loss-in-weight main feeder;
- side feeder at B5, atmospheric vent at B4, and a vacuum vent at B9 with its condensate trap and pump skid;
- a strand die with six 3 mm holes, a 2 m water bath and an air knife;
- an enclosed strand pelletiser (80 mm feed roll, 8-blade 100 mm rotor) and a classifier.
For the start-up sequence the upper feed roll rides a yoke that two pneumatic loading cylinders lower onto the strands
(25 mm lift for threading), and the strands are built in 100 mm segments tagged with their distance from the die.
Every speed uses one teaching time scale of 0.1x. The base values are a 120 rpm screw, a 60 rpm side feeder,
6 m/min strands and 3 mm pellets.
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
import create_line_models as lines  # noqa: E402  (control schema and equipment-models.js writer)

OUT = ROOT / 'assets/equipment'
TAU = math.tau
MM = .001

# ------------------------------------------------------------------ teaching kinematics
FPS = 24
FRAMES = 603                      # 25.125 s loop: the pelletiser feed roll turns once
LOOP = FRAMES / FPS
TIME_SCALE = .1                   # one scale for every speed (Pack B)
LINE_SPEED = 6.0                  # strand speed, m/min
PELLET = 3.0                      # cut length, mm
EDGES = 8                         # effective cuts per rotor revolution per strand
FEED_ROLL = 80.0                  # feed roll diameter, mm
RPM = {'screw': 120.0, 'side': 60.0,
       'haul': 1000 * LINE_SPEED / (math.pi * FEED_ROLL),       # n = 1000 v / (pi d)
       'cutter': 1000 * LINE_SPEED / (EDGES * PELLET)}           # n_r = 1000 v / (z L_p)
# Whole turns per loop keep playback seamless. Each is within 0.6 % of the scaled speed and a multiple of
# the part's symmetry (bilobal screws: half a turn, eight blades: an eighth).
TURNS = {'screw': 5, 'side': 2.5, 'haul': 1, 'cutter': 10.5}
for _key, _turns in TURNS.items():
    _exact = RPM[_key] * TIME_SCALE * LOOP / 60
    assert abs(_turns - _exact) / _exact < .006, (_key, _exact)
STRAND_TRAVEL = LINE_SPEED * TIME_SCALE * LOOP / 60     # metres a strand advances per loop

# --------------------------------------------------------------------------- geometry
D = 32 * MM
AX = 1.00                         # screw shaft height (Pack B: 900-1100 mm)
FRAME_TOP = .70
CENTRE = 26.32 * MM               # centre distance (Do + Di) / 2 with Do/Di = 1.55
RO, RI = D / 2, CENTRE - D / 2    # profile tip and root radii (self-wiping, before clearance)
CLEAR = .985                      # radial scale: visible screw-screw and screw-barrel clearance
BORE = 16.6 * MM                  # barrel bore radius
BLOCK = 4 * D                     # 128 mm barrel block; ten blocks = 40D
X_END = 10 * BLOCK                # 1.28 m: end of the processing section
BLOCK_W, BLOCK_H = .140, .120
Y_A, Y_B = -CENTRE / 2, CENTRE / 2   # screw A on the operator side (-Y)
# Functional layout (Pack B, C): feed 0-4D, melting 4-12D, atmospheric vent 12-16D, side feed 16-20D,
# mixing 20-28D, melt seal 28-32D, vacuum 32-36D, pressure build-up 36-40D.
# (kind, length mm, pitch mm | disc stagger deg). C = conveying, L = left-handed (reverse), KB = kneading.
ELEMENTS = [('C', 128, 48), ('C', 128, 32), ('C', 64, 32), ('KB', 32, 45), ('KB', 32, 45),
            ('C', 128, 48), ('C', 128, 48), ('C', 96, 32), ('KB', 32, 45), ('KB', 32, 45),
            ('KB', 32, 90), ('C', 64, 32), ('KB', 32, 90), ('L', 32, 16), ('C', 64, 32),
            ('C', 128, 48), ('C', 64, 32), ('C', 64, 16)]
assert sum(e[1] for e in ELEMENTS) == 1280
# Degree of fill shown in the cutaway: restrictive elements run full, conveying and vent zones starved.
FILL = [(.256, .320, .35), (.320, .384, 1), (.384, .736, .35), (.736, .832, 1), (.832, .896, .35),
        (.896, .960, 1), (.960, 1.152, .3), (1.152, X_END, 1)]
VENTS = {'feed': 0, 'atmospheric': 3, 'side': 4, 'vacuum': 8}    # barrel block index (B1 = 0)
CUT_BLOCKS = (1, 2, 4, 5, 6, 7, 9)                               # front-top quadrant removed
STRAND_Y = [(-2.5 + i) * 12 * MM for i in range(6)]              # six holes, 12 mm pitch
STRAND_R = 1.5 * MM
WATER = .86                       # bath water level
BATH = (1.62, 3.62)               # 2 m bath (inner)
FEED_X, NIP_Z = 4.36, 1.0         # feed roll centre and strand plane at the nip
ROLL_R = FEED_ROLL / 2 * MM
KNIFE_X = 4.43                    # bed-knife cutting edge; the 25 mm knife and its holder start 5 mm past the lower roll
KNIFE_TOP = NIP_Z - STRAND_R      # the strands rest on the bed knife
BLADE_TIP = math.hypot(.0425 + .008, .002)      # rotor blade corner radius (blade boxes below)
# Rotor axis (x, z): the blade corners pass the bed-knife edge (KNIFE_X, KNIFE_TOP) with a 0.2 mm cutting gap, the
# axis 20 deg above the knife plane, so the blades shear down through the strands clear of both feed rolls.
ROTOR = (KNIFE_X + (BLADE_TIP + .0002) * math.cos(math.radians(20)), KNIFE_TOP + (BLADE_TIP + .0002) * math.sin(math.radians(20)))
ROTOR_R = .05


# ------------------------------------------------------------------------ helpers
PSI = math.pi / 2 - 2 * math.acos(CENTRE / D)          # tip (= root) arc angle of the bilobal profile
GAMMA = PSI / 2 - (math.pi - 2 * math.acos(CENTRE / D))  # flank-arc centre angle (other rotor's tip)


def lobe_radius(theta):
    """Erdmenger self-wiping bilobal profile: a tip arc of radius Ro, a root arc of radius Ri, and flank arcs.

    Each flank arc has a radius equal to the centre distance and is centred on the mating rotor's tip
    corner (Booy 1978).
    """
    t = theta % math.pi
    t = min(t, math.pi - t)
    if t <= PSI / 2:
        return RO
    if t >= math.pi / 2 - PSI / 2:
        return RI
    delta = t - GAMMA
    return RO * math.cos(delta) + math.sqrt(CENTRE ** 2 - (RO * math.sin(delta)) ** 2)


POINTS = 32


def profile_ring(bm, x, angle, scale=1.0):
    """Profile vertices at axial position x (local frame, axis = X), turned by ``angle``."""
    ring = []
    for i in range(POINTS):
        theta = TAU * i / POINTS
        r = scale * CLEAR * lobe_radius(theta - angle)
        ring.append(bm.verts.new((x, r * math.cos(theta), r * math.sin(theta))))
    return ring


def bridge(bm, a, b):
    for i in range(POINTS):
        j = (i + 1) % POINTS
        bm.faces.new((a[i], a[j], b[j], b[i])).smooth = True


def cap(bm, ring, flip=False):
    bm.faces.new(list(reversed(ring)) if flip else ring)


def screw_mesh(name, elements, phase, rings_per_pitch=12, scale=1.0):
    """One screw (local frame, axis = X from 0): conveying twist k = +2 pi / pitch conveys +X for the
    negative rotation used by every rig; reverse elements twist the other way; kneading discs are
    staggered forward (+angle) or neutral (90 deg)."""
    bm = bmesh.new()
    x, angle = 0.0, phase
    for kind, length_mm, value in elements:
        length = length_mm * MM * scale
        if kind == 'KB':
            width = length / 5
            for disc in range(5):
                a = profile_ring(bm, x + disc * width, angle, scale)
                b = profile_ring(bm, x + (disc + 1) * width - .0002 * scale, angle, scale)
                bridge(bm, a, b)
                cap(bm, a, True)
                cap(bm, b)
                angle += math.radians(value)
            x += length
            continue
        pitch = value * MM * scale
        k = (1 if kind == 'C' else -1) * TAU / pitch
        rings = max(4, round(length / pitch * rings_per_pitch))
        previous = first = None
        for step in range(rings + 1):
            xi = x + length * step / rings
            ring = profile_ring(bm, xi, angle + k * (xi - x), scale)
            if previous:
                bridge(bm, previous, ring)
            else:
                first = ring
            previous = ring
        cap(bm, first, True)
        cap(bm, previous)
        angle += k * length
        x += length
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    try:
        mesh.set_sharp_from_angle(angle=math.radians(50))
    except AttributeError:
        pass
    return kit.link(obj)


def figure8(fill):
    """Outline (y, z) of the twin bore filled to ``fill`` of its height (1 = full)."""
    span = CENTRE / 2 + BORE
    top = AX - BORE + 2 * BORE * fill
    ys = [-span + 2 * span * i / 60 for i in range(61)]

    def lower(y):
        return AX - max(math.sqrt(max(0.0, BORE ** 2 - (y - c) ** 2)) for c in (Y_A, Y_B))

    def upper(y):
        return AX + max(math.sqrt(max(0.0, BORE ** 2 - (y - c) ** 2)) for c in (Y_A, Y_B))
    bottom = [(y, lower(y)) for y in ys if lower(y) < top]
    if fill >= 1:
        return bottom + [(y, upper(y)) for y in reversed(ys)][1:-1]
    return bottom + [(bottom[-1][0], top), (bottom[0][0], top)]
def pedestal(name, x, z0, top, across):
    """Support from the machine bed to a barrel or die: bolted foot, flanged web and sliding saddle (list of parts)."""
    mid, h = (z0 + top) / 2, top - z0
    parts = [kit.box(name + ' foot', (x, 0, z0 + .008), (.10, across + .05, .016), M['paint_dark'], bevel=.003),
             kit.box(name + ' web', (x, 0, mid), (.014, across * .7, h - .004), M['paint_dark'], bevel=.002),
             kit.box(name + ' saddle', (x, 0, top - .008), (.05, across * .95, .016), M['steel'], bevel=.002)]
    for side in (-1, 1):
        parts.append(kit.box(name + ' flange', (x, side * across * .35, mid), (.055, .012, h - .004), M['paint_dark'], bevel=.002))
        parts += [kit.hexagon(name + ' foot bolt', (x + dx, side * (across / 2 + .006), z0 + .021), .018, .010, 'Z', M['steel']) for dx in (-.032, .032)]
    return parts


def slope(name, a, b, width, mat, lip=0.0):
    """Sheet-metal chute from point ``a`` down to ``b`` (both on y = 0) with side lips of height ``lip``."""
    corner = lambda p, side, dz=0.0: (p[0], side * width / 2, p[2] + dz)
    parts = [kit.plate(name, [corner(a, -1), corner(b, -1), corner(b, 1), corner(a, 1)], .003, mat)]
    if lip:
        parts += [kit.plate(name + ' lip', [corner(a, s), corner(b, s), corner(b, s, lip), corner(a, s, lip)], .003, mat) for s in (-1, 1)]
    return parts


def octagon(name, x, y, r, wall, z0, z1, mat):
    """Upright eight-sided shell with flat faces: carton walls, bin liner and straps."""
    bm = bmesh.new()
    rows = [[bm.verts.new((x + q * math.cos(a), y + q * math.sin(a), z)) for a in [TAU * (k + .5) / 8 for k in range(8)]]
            for q, z in ((r, z0), (r, z1), (r - wall, z1), (r - wall, z0))]
    for a, b in zip(rows, rows[1:] + rows[:1]):
        for k in range(8):
            j = (k + 1) % 8
            bm.faces.new((a[k], a[j], b[j], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    return kit.link(bpy.data.objects.new(name, mesh))
# ---------------------------------------------------------------------------- build
kit.reset_scene('PHA compounding line')
sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 0, FRAMES
M = kit.palette()
M['melt'] = kit.material('Polymer / melt (translucent)', '#3E8C5A', 0, .22, alpha=.5)
M['water'] = kit.material('Water / strand bath', '#5E9EA6', 0, .05, alpha=.3)
M['carton'] = kit.material('Carton / octabin', '#B89A6A', 0, .85)
M['timber'] = kit.material('Timber / pallet', '#A58457', 0, .85)
M['liner'] = kit.material('Polymer / bin liner', '#DCE4E6', 0, .3, alpha=.6)
M['knurl'] = kit.material('Steel / knurled roll', '#9EA3A6', 1, .5)

# Closed machine base, motor, coupling, gearbox and lantern (x < 0)
EDGE = (-.412, FRAME_TOP - .0175)                       # operator-side edge of the bed plate (y, z): labels sit here
kit.join([*kit.machine_base('Base frame', -1.46, 1.50, -.40, .40, FRAME_TOP, M),
          kit.box('Floor cable duct', (-1.02, .68, .025), (.18, .56, .05), M['steel_dark'], bevel=.006),
          kit.decal('crush', (-.64, *EDGE), .07), kit.decal('hot', (.36, *EDGE), .07), kit.decal('hot', (1.12, *EDGE), .07)], 'BaseFrame')

drive = [kit.box('Motor base', (-1.03, 0, FRAME_TOP + .013), (.64, .48, .026), M['steel_dark']),
         kit.motor('Main motor', (-1.03, 0, .95), .20, .55, 1, M, feet=True),
         kit.cable('Main motor supply', [(-1.03, .11, 1.198), (-1.03, .24, 1.19), (-1.02, .345, .95), (-1.02, .345, FRAME_TOP)], M['rubber'], .013),
         kit.ring('Coupling guard', -.737, -.535, .088, .096, (0, .95), M['warning'], segments=32),
         kit.cylinder('Coupling', (-.64, 0, .95), .05, .20, 'X', M['steel_dark'], segments=24)]
for k in range(12):                                     # ventilation slots, built on the guard axis and turned about it
    slot = kit.box('Coupling guard slot', (0, 0, .096), (.13, .010, .003), M['black'], bevel=0)
    slot.location = (-.636, 0, .95)
    slot.rotation_euler.x = TAU * k / 12
    drive.append(slot)
drive += kit.gearbox('Gearbox', (-.55, -.19, FRAME_TOP), (-.10, .19, 1.16), AX - .02, M)
drive += [kit.decal('plate_twin', (-.325, -.175, 1.066), .15),
          kit.cylinder('Gearbox input bearing cap', (-.545, 0, .95), .105, .02, 'X', M['cast'], segments=36)]
# Lantern: open housing between gearbox and barrel; the splined shafts turn behind its window
drive += [kit.box('Lantern gearbox flange', (-.094, 0, AX), (.016, .22, .20), M['cast'], bevel=.004),
          kit.box('Lantern barrel flange', (-.008, 0, AX), (.014, .17, .15), M['cast'], bevel=.004),
          kit.box('Lantern bottom', (-.05, 0, AX - .07), (.08, .17, .014), M['cast'], bevel=.003),
          kit.box('Lantern top', (-.05, 0, AX + .07), (.08, .17, .014), M['cast'], bevel=.003),
          kit.box('Lantern rear wall', (-.05, .079, AX), (.08, .012, .13), M['cast'], bevel=.002),
          kit.box('Lantern window', (-.05, -.082, AX), (.072, .004, .126), M['smoked'], bevel=0)]
for y in (-.095, .095):
    for z in (AX - .07, AX, AX + .07):
        drive.append(kit.cap_screw('Lantern bolt', (-.081, y, z), 'X', .010, 1, M['steel']))
kit.join(drive, 'DriveTrain')
kit.join([kit.cylinder('Splined shaft', (-.06, y, AX), .0085, .12, 'X', M['steel']) for y in (Y_A, Y_B)], 'SplinedShafts')

# Twin screws (rotating) ------------------------------------------------------------------
screws = {}
for name, y, phase in (('ScrewA', Y_A, 0.0), ('ScrewB', Y_B, math.pi / 2)):
    owner = kit.empty(name, (0, y, AX), group='screw')
    body = screw_mesh(name + '_elements', ELEMENTS, phase)
    tip = kit.cylinder(name + '_tip', (X_END + .006, 0, 0), .0095, .012, 'X', M['steel'], radius2=.004)
    body.data.materials.append(M['steel'])
    body.parent = owner
    tip.parent = owner
    kit.spin(owner, 'screw', TURNS['screw'], FRAMES)
    screws[name] = owner

# Barrel blocks (one mesh: ten blocks share nine materials, so the viewer issues nine draw calls, not ninety)
DUCT = (.29, FRAME_TOP + .035)                          # wiring duct behind the barrel (y, z)
blocks, water_ports = [], []
for i in range(10):
    x0 = i * BLOCK
    xc = x0 + BLOCK / 2
    block = kit.box('Barrel B%d' % (i + 1), (xc, 0, AX), (BLOCK - .003, BLOCK_W, BLOCK_H), M['cast'], bevel=.003)
    cutters = [kit.cylinder('bore', (xc, y, AX), BORE, BLOCK + .02, 'X', M['steel_dark'], segments=48) for y in (Y_A, Y_B)]
    if i in CUT_BLOCKS:
        cutters.append(kit.box('quadrant', (xc, (-BLOCK_W / 2 - .01 + Y_B) / 2, AX + BLOCK_H / 4 + .005),
                               (BLOCK + .02, Y_B + BLOCK_W / 2 + .01, BLOCK_H / 2 + .01), M['section'], bevel=0))
    if i in (VENTS['feed'], VENTS['atmospheric'], VENTS['vacuum']):
        cutters.append(kit.box('port', (xc, 0, AX + BLOCK_H / 4), (.07 if i == 0 else .06, .05, BLOCK_H / 2 + .01),
                               M['section'], bevel=0))
    if i == VENTS['side']:
        cutters.append(kit.box('side port', (xc, BLOCK_W / 4, AX), (.06, BLOCK_W / 2 + .01, .05), M['section'], bevel=0))
    kit.subtract(block, cutters)
    details = [block]
    for x in (x0 + .002, x0 + BLOCK - .002):
        details.append(kit.box('Barrel joint', (x, 0, AX), (.004, BLOCK_W + .006, BLOCK_H + .006), M['steel_dark'], bevel=.001))
    for y in (-.058, .058):
        for z in (AX - .048, AX + .048):
            if i in CUT_BLOCKS and y < 0 and z > AX:
                continue
            details.append(kit.cap_screw('Barrel tie screw', (x0 + BLOCK - .012, y, z), 'X', .010, 1, M['steel']))
    if i > 0:   # B1 is water-cooled only; the others carry cartridge heaters underneath, wired to the duct behind the barrel
        for x in (xc - .03, xc + .03):
            details.append(kit.cylinder('Cartridge heater', (x, -.02, AX - BLOCK_H / 2 - .012), .0065, .026, 'Z', M['heater'], segments=14))
            details.append(kit.cable('Heater lead', [(x, -.02, AX - BLOCK_H / 2 - .024), (x, .01, AX - BLOCK_H / 2 - .075), (x, .17, DUCT[1] + .085),
                                                     (x, DUCT[0], DUCT[1] + .034)], M['cable'], .0035))
        head = Vector((xc, .045, AX + BLOCK_H / 2 + .032))
        aside = .076 if i == VENTS['side'] else .03     # past the side feeder trough at B5
        details += [kit.cylinder('Thermocouple', (xc, .045, AX + BLOCK_H / 2 + .014), .004, .03, 'Z', M['copper'], segments=12),
                    kit.box('Thermocouple head', head, (.018, .014, .012), M['black'], bevel=.002),
                    kit.cable('Thermocouple lead', [head + Vector((0, .007, 0)), head + Vector((aside * .6, .05, .012)), (xc + aside, .125, AX - .02),
                                                    (xc + aside, DUCT[0] - .01, DUCT[1] + .034)], M['copper'], .0025)]
    if i == VENTS['side']:                               # its rear face carries the side feeder: water connects from below
        ports = [(Vector((xc + dx, .045, AX - BLOCK_H / 2 - .008)), 'Z', key) for dx, key in ((-.02, 'hose_blue'), (.02, 'hose_red'))]
    else:
        ports = [(Vector((xc, BLOCK_W / 2 + .008, z)), 'Y', key) for z, key in ((AX - .035, 'hose_blue'), (AX - .010, 'hose_red'))]
    for point, axis, key in ports:
        details.append(kit.cylinder('Cooling fitting', point, .006, .016, axis, M['brass'], segments=14))
        water_ports.append((point, xc, key))
    blocks.append(kit.join(details, 'Barrel B%d' % (i + 1)))
kit.join(blocks, 'BarrelBlocks')

# Cooling water: supply and return headers behind the barrel, one solenoid valve per block, risers through the bed plate
manifold = []
HEADER_Z = {'hose_blue': .80, 'hose_red': .84}
for key, x_down in (('hose_blue', 1.40), ('hose_red', 1.34)):
    z = HEADER_Z[key]
    manifold += kit.pipe_run('Cooling manifold', [(-.02, .16, z), (x_down, .16, z), (x_down, .16, FRAME_TOP)], .012, M['stainless'], M, clamps=3)
for point, xc, key in water_ports:
    manifold.append(kit.hose('Cooling hose', point + Vector((0, .006, 0)), (xc, .16, HEADER_Z[key] + .008), .005, M[key], sag=.02))
    if key == 'hose_blue':
        manifold += [kit.box('Block cooling valve', (xc, .175, HEADER_Z[key]), (.026, .05, .024), M['brass'], bevel=.002),
                     kit.box('Block cooling valve coil', (xc, .212, HEADER_Z[key]), (.026, .034, .034), M['black'], bevel=.003)]
kit.join(manifold, 'CoolingManifold')
supports = [part for x in (.256, .768, 1.216) for part in pedestal('Barrel support', x, FRAME_TOP, AX - BLOCK_H / 2, .14)]
supports += [kit.box('Wiring duct', (.66, *DUCT), (1.26, .07, .07), M['paint_mid'], bevel=.004),
             kit.box('Wiring duct lid', (.66, DUCT[0], DUCT[1] + .034), (1.27, .076, .006), M['paint_mid'], bevel=.002)]
kit.join(supports, 'BarrelSupports')

# Melt in the cutaway: full behind restrictive elements, starved under vents and conveying sections.
for n, (x0, x1, fill) in enumerate(FILL):
    kit.prism('Melt %02d' % n, figure8(fill), x0 + .001, x1 - .001, M['melt'])

# Loss-in-weight main feeder on a floor stand behind the barrel: the scale carries everything above the load cells
liw = .55                                               # hopper axis (y)
feeder = [kit.box('Feed throat flange', (.064, 0, AX + .066), (.11, .12, .012), M['steel'], bevel=.003),
          kit.cylinder('Feed throat', (.064, 0, AX + .10), .05, .08, 'Z', M['stainless'], radius2=.035),
          kit.cylinder('Feed bellows', (.064, 0, AX + .17), .032, .06, 'Z', M['rubber'], segments=20)]
feeder += [kit.hexagon('Feed throat bolt', (.064 + dx, dy, AX + .076), .013, .008, 'Z', M['steel_dark']) for dx in (-.044, .044) for dy in (-.05, .05)]
feeder += [kit.torus('Bellows fold', (.064, 0, AX + dz), .033, .005, 'Z', M['rubber'], segments=20, sides=6) for dz in (.15, .165, .18, .195)]
feeder.append(kit.tube_path('Feeder drop pipe', [(.064, 0, AX + .20), (.064, .02, AX + .30), (.064, .10, AX + .36),
                                                 (.064, .18, AX + .37)], .03, M['stainless']))
feeder += [kit.cylinder('Feeder screw tube', (.064, .32, AX + .37), .035, .30, 'Y', M['stainless']),
           kit.cylinder('Feeder tube clamp', (.064, .185, AX + .37), .042, .022, 'Y', M['steel'], segments=28),
           kit.cylinder('Feeder tube flange', (.064, .438, AX + .37), .056, .012, 'Y', M['steel'], segments=28),
           kit.box('Feeder body', (.064, .555, AX + .37), (.13, .222, .13), M['stainless'], bevel=.012, segments=2),
           kit.box('Feeder gear head', (.064, .735, AX + .365), (.14, .13, .15), M['cast'], bevel=.012, segments=2)]
geared = kit.motor('Feeder motor', (0, 0, 0), .055, .16, 1, M)
geared.location, geared.rotation_euler.z = (.064, .90, AX + .37), -math.pi / 2     # flange toward the gear head
feeder.append(geared)
feeder += [kit.cylinder('LIW hopper flange', (.064, liw, AX + .441), .068, .012, 'Z', M['steel'], segments=32),
           kit.cylinder('LIW hopper cone', (.064, liw, AX + .52), .05, .16, 'Z', M['stainless'], radius2=.15, segments=40),
           kit.cylinder('LIW hopper body', (.064, liw, AX + .71), .15, .22, 'Z', M['stainless'], segments=40),
           kit.cylinder('LIW hopper lid', (.064, liw, AX + .83), .158, .02, 'Z', M['steel'], segments=40),
           kit.torus('LIW hopper seam', (.064, liw, AX + .602), .150, .005, 'Z', M['steel'], segments=36, sides=6),
           kit.box('LIW hopper sight glass', (.064, liw - .150, AX + .71), (.030, .008, .15), M['smoked'], bevel=.002),
           kit.cylinder('Refill bellows', (.064, liw, AX + .855), .050, .034, 'Z', M['rubber'], segments=24),
           kit.cylinder('Refill valve', (.064, liw, AX + .882), .076, .022, 'Z', M['steel_dark'], segments=28),
           kit.cylinder('Refill receiver glass', (.064, liw, AX + .933), .066, .08, 'Z', M['smoked'], segments=28),
           kit.cylinder('Refill receiver', (.064, liw, AX + 1.03), .072, .115, 'Z', M['stainless'], segments=28),
           kit.cylinder('Refill receiver head', (.064, liw, AX + 1.105), .078, .036, 'Z', M['steel_dark'], segments=28),
           kit.cylinder('Refill inlet', (-.025, liw + .02, AX + 1.03), .021, .06, 'X', M['steel'], segments=18)]
feeder += [kit.box('LIW lid clamp', (.064 + .158 * math.cos(a), liw + .158 * math.sin(a), AX + .826), (.024, .024, .042), M['steel_dark'], bevel=.003)
           for a in [TAU * (k + .5) / 4 for k in range(4)]]
feeder += [kit.box('Weighing platform', (.064, .70, AX + .21), (.56, .56, .03), M['paint_mid'], bevel=.004),
           kit.box('Feeder bridge', (.064, .68, AX + .272), (.40, .50, .022), M['paint'], bevel=.004),
           kit.box('Feeder body foot', (.064, .555, AX + .294), (.10, .12, .024), M['steel_dark'], bevel=.002),
           kit.box('Feeder gear head foot', (.064, .735, AX + .286), (.12, .10, .012), M['steel_dark'], bevel=0)]
for dx, dy in ((-.16, -.21), (.16, -.21), (0, .20)):    # three load cells between the platform and the feeder bridge
    cell = Vector((.064 + dx, .68 + dy, AX + .243))
    feeder += [kit.box('Load cell', cell, (.075, .026, .022), M['steel'], bevel=.003),
               kit.cylinder('Load cell stud', cell + Vector((.026, 0, .0)), .009, .040, 'Z', M['brass'], segments=12),
               kit.cable('Load cell lead', [cell + Vector((-.036, 0, 0)), cell + Vector((-.07, -.02, -.006)), (-.14, .47, AX + .235), (-.165, .47, AX + .27)], M['cable'], .003)]
feeder += [kit.box('Feeder controller post', (-.165, .47, AX + .28), (.03, .03, .12), M['paint_dark'], bevel=.002),
           kit.box('Feeder controller', (-.165, .455, AX + .42), (.17, .08, .19), M['paint'], bevel=.008, segments=2),
           kit.box('Feeder controller bezel', (-.165, .413, AX + .445), (.13, .008, .085), M['black'], bevel=.002),
           kit.box('Feeder controller display', (-.165, .408, AX + .445), (.112, .003, .067), M['screen'], bevel=0)]
feeder += [kit.cylinder('Feeder controller button', (-.21 + .045 * k, .411, AX + .365), .010, .010, 'Y', M[key], segments=16)
           for k, key in enumerate(('lamp_green', 'black', 'estop'))]
feeder += kit.stand('Feeder stand', -.176, .304, .465, .935, AX + .195, M, post=.05)
kit.join(feeder, 'LossInWeightFeeder')
kit.material_bin('Resin bin', -.16, 1.27, M, (-.05, liw + .02, AX + 1.03))

# Atmospheric vent (B4) and vacuum vent (B9) with condensate trap, pipework and pump set
xa = VENTS['atmospheric'] * BLOCK + BLOCK / 2
vent = [kit.box('Vent flange', (xa, y, AX + .065), (.10, .016, .010), M['steel'], bevel=.002) for y in (-.042, .042)]
vent += [kit.box('Vent flange', (xa + dx, 0, AX + .065), (.014, .07, .010), M['steel'], bevel=.002) for dx in (-.045, .045)]
vent += [kit.hexagon('Vent flange bolt', (xa + dx, y, AX + .073), .011, .007, 'Z', M['steel_dark']) for dx in (-.042, .042) for y in (-.042, .042)]
vent += [kit.box('Vent chimney wall', (xa, -.032, AX + .11), (.07, .004, .10), M['stainless'], bevel=0),
         kit.box('Vent chimney wall', (xa, .032, AX + .11), (.07, .004, .10), M['stainless'], bevel=0),
         kit.box('Vent chimney wall', (xa - .037, 0, AX + .11), (.004, .068, .10), M['stainless'], bevel=0),
         kit.box('Vent chimney wall', (xa + .037, 0, AX + .11), (.004, .068, .10), M['stainless'], bevel=0),
         kit.cylinder('Vent lid hinge', (xa, .040, AX + .158), .005, .06, 'X', M['steel'], segments=10),
         kit.plate('Vent lid', [(xa - .042, .042, AX + .162), (xa + .042, .042, AX + .162), (xa + .042, .072, AX + .232), (xa - .042, .072, AX + .232)], .004, M['stainless'])]
kit.join(vent, 'AtmosphericVent')
xv = VENTS['vacuum'] * BLOCK + BLOCK / 2
TRAP_Y, LINE_Z = .66, AX + .14                          # trap axis and height of the vapour line
PUMP = (xv + .42, .97)
vac = [kit.box('Vacuum vent insert', (xv, 0, AX + .072), (.09, .10, .024), M['steel'], bevel=.003),
       kit.cylinder('Vacuum dome', (xv, 0, AX + .125), .05, .085, 'Z', M['stainless'], segments=32),
       kit.cylinder('Vacuum dome flange', (xv, 0, AX + .168), .062, .012, 'Z', M['steel'], segments=32),
       kit.cylinder('Vacuum sight glass', (xv, 0, AX + .176), .035, .006, 'Z', M['smoked']),
       kit.cylinder('Vacuum gauge stem', (xv + .036, -.036, AX + .15), .005, .05, 'Y', M['brass'], segments=10),
       kit.cylinder('Vacuum gauge', (xv + .036, -.064, AX + .15), .024, .014, 'Y', M['black'], segments=26),
       kit.decal('gauge_bar', (xv + .036, -.0712, AX + .15), .043)]
vac += [kit.hexagon('Vacuum dome bolt', (xv + .053 * math.cos(a), .053 * math.sin(a), AX + .177), .010, .007, 'Z', M['steel_dark'])
        for a in [TAU * (k + .5) / 8 for k in range(8)]]
vac += [kit.hexagon('Vacuum insert bolt', (xv + dx, dy, AX + .087), .012, .008, 'Z', M['steel_dark']) for dx in (-.035, .035) for dy in (-.041, .041)]
# Vapour line: dome, sight tube, isolating valve, then down into the trap; the pump draws from the trap's side outlet
GLASS = (.20, .38)
vac += [*kit.pipe_run('Vacuum line', [(xv, .04, LINE_Z), (xv, GLASS[0], LINE_Z)], .022, M['stainless'], M),
        kit.cylinder('Vacuum line sight tube', (xv, sum(GLASS) / 2, LINE_Z), .022, GLASS[1] - GLASS[0], 'Y', M['smoked'], segments=20),
        *kit.pipe_run('Vacuum line', [(xv, GLASS[1], LINE_Z), (xv, TRAP_Y, LINE_Z), (xv, TRAP_Y, .77)], .022, M['stainless'], M),
        *kit.ball_valve('Vacuum isolating valve', (xv, .49, LINE_Z), .020, 'Y', M),
        *kit.pipe_run('Pump suction', [(xv + .06, TRAP_Y, .67), (PUMP[0] + .055, TRAP_Y, .67), (PUMP[0] + .055, PUMP[1], .67), (PUMP[0] + .055, PUMP[1], .305)],
                      .018, M['stainless'], M, clamps=1),
        *kit.ball_valve('Pump isolating valve', (PUMP[0] + .055, PUMP[1], .47), .017, 'Z', M)]
vac += [kit.cylinder('Vacuum line flange', (xv, y, LINE_Z), .036, .016, 'Y', M['steel'], segments=24) for y in (.075, *GLASS)]
vac += [kit.cylinder('Condensate trap', (xv, TRAP_Y, .56), .080, .38, 'Z', M['stainless'], segments=32),
        kit.cylinder('Trap cone', (xv, TRAP_Y, .335), .025, .07, 'Z', M['stainless'], radius2=.080, segments=32),
        kit.cylinder('Trap lid', (xv, TRAP_Y, .758), .092, .018, 'Z', M['steel'], segments=32),
        kit.box('Trap level glass', (xv + .02, TRAP_Y - .080, .55), (.020, .012, .20), M['smoked'], bevel=.002),
        kit.cylinder('Trap drain', (xv, TRAP_Y, .27), .012, .08, 'Z', M['stainless'], segments=14),
        *kit.ball_valve('Trap drain valve', (xv, TRAP_Y, .25), .012, 'Z', M)]
vac += [kit.box('Trap lid clamp', (xv + .090 * math.cos(a), TRAP_Y + .090 * math.sin(a), .752), (.022, .022, .044), M['steel_dark'], bevel=.003)
        for a in [TAU * k / 4 for k in range(4)]]
vac += [kit.box('Trap bracket', (xv, TRAP_Y + side * .092, .415), (.24, .024, .03), M['paint_dark'], bevel=.003) for side in (-1, 1)]
vac += kit.stand('Trap stand', xv - .12, xv + .12, TRAP_Y - .115, TRAP_Y + .115, .42, M, post=.03, tie=.12, front_tie=True)
vac.append(kit.vacuum_pump('Vacuum pump', *PUMP, M))
kit.join(vac, 'VacuumSystem')

# Side feeder at B5 (from the rear, +Y) on its own floor stand, cut open from above
xs = VENTS['side'] * BLOCK + BLOCK / 2
side = [kit.box('Side feeder trough', (xs, .38, AX - .04), (.11, .62, .02), M['cast']),
        kit.box('Side feeder wall', (xs - .052, .38, AX), (.012, .62, .09), M['cast']),
        kit.box('Side feeder wall', (xs + .052, .38, AX), (.012, .62, .09), M['cast']),
        kit.box('Side feeder cover', (xs, .55, AX + .05), (.11, .28, .008), M['smoked'], bevel=0),
        kit.box('Side feeder flange', (xs, .075, AX), (.13, .012, .11), M['steel_dark']),
        kit.box('Side feeder gearbox', (xs, .76, AX), (.17, .15, .16), M['cast'], bevel=.014, segments=2),
        kit.box('Side feeder gearbox split', (xs, .76, AX), (.186, .166, .018), M['cast'], bevel=.002),
        kit.box('Side feeder inlet flange', (xs, .58, AX + .058), (.12, .12, .010), M['steel'], bevel=.002),
        kit.cylinder('Side feeder inlet', (xs, .58, AX + .10), .045, .10, 'Z', M['stainless']),
        kit.cylinder('Side feeder hopper flange', (xs, .58, AX + .150), .062, .012, 'Z', M['steel'], segments=28),
        kit.cylinder('Side feeder hopper', (xs, .58, AX + .23), .045, .16, 'Z', M['stainless'], radius2=.12, segments=32),
        kit.cylinder('Side feeder hopper body', (xs, .58, AX + .38), .12, .14, 'Z', M['stainless'], segments=36),
        kit.torus('Side feeder hopper seam', (xs, .58, AX + .312), .120, .004, 'Z', M['steel'], segments=32, sides=6),
        kit.cylinder('Side feeder hopper lid', (xs, .58, AX + .458), .128, .016, 'Z', M['steel'], segments=36),
        kit.tube_path('Side feeder lid handle', [(xs - .04, .58, AX + .464), (xs - .03, .58, AX + .494), (xs + .03, .58, AX + .494), (xs + .04, .58, AX + .464)], .005, M['steel_dark'],
                      resolution=2, bevel_resolution=1),
        kit.box('Side feeder sight glass', (xs, .58 - .120, AX + .38), (.026, .008, .10), M['smoked'], bevel=.002),
        kit.box('Side feeder bed plate', (xs, .75, .893), (.28, .62, .014), M['paint_mid'], bevel=.003),
        kit.box('Side feeder gearbox foot', (xs, .76, .910), (.14, .13, .022), M['steel_dark'], bevel=.002),
        kit.box('Side feeder trough foot', (xs, .52, .925), (.10, .04, .050), M['steel_dark'], bevel=.002)]
side += [kit.cap_screw('Side feeder flange bolt', (xs + dx, .087, AX + dz), 'Y', .009, 1, M['steel']) for dx in (-.059, .059) for dz in (-.047, .047)]
drive_motor = kit.motor('Side feeder motor', (0, 0, 0), .07, .20, 1, M)
drive_motor.location, drive_motor.rotation_euler.z = (xs, .955, AX), -math.pi / 2
side.append(drive_motor)
side += kit.stand('Side feeder stand', xs - .11, xs + .11, .475, 1.02, .886, M, front_tie=True)
kit.join(side, 'SideFeeder')
SIDE_D, SIDE_A = .028 / D, .0116
for name, dx, phase in (('SideScrewA', -SIDE_A, 0.0), ('SideScrewB', SIDE_A, math.pi / 2)):
    owner = kit.empty(name, (xs + dx, .66, AX), group='side')
    owner.rotation_euler.z = -math.pi / 2          # local +X points to -Y: toward the main barrel
    body = screw_mesh(name + '_elements', [('C', round(.58 / SIDE_D / MM), 32)], phase, 6, SIDE_D)
    body.data.materials.append(M['steel'])
    body.parent = owner
    kit.spin(owner, 'side', TURNS['side'], FRAMES)

# Adapter, melt sensors and strand die
die = [kit.cylinder('Adapter', (X_END + .048, 0, AX), .06, .096, 'X', M['steel'], segments=40),
       kit.box('Adapter flange', (X_END + .006, 0, AX), (.012, BLOCK_W + .01, BLOCK_H + .01), M['steel_dark']),
       kit.heater_band('Adapter heater', X_END + .05, .061, .05, M['heater'], M['ceramic'], (0, AX), angle=math.pi * .62, lead=(X_END + .05, DUCT[0], DUCT[1] + .034))]
for x, label, head in ((X_END + .025, 'Melt pressure P', .014), (X_END + .07, 'Melt temperature T', .009)):
    die += [kit.cylinder(label + ' stem', (x, 0, AX + .08), .005, .05, 'Z', M['stainless'], segments=12),
            kit.cylinder(label + ' head', (x, 0, AX + .12), head, .035, 'Z', M['stainless'] if head > .01 else M['copper'], segments=20),
            kit.cylinder(label + ' connector', (x, 0, AX + .145), .007, .02, 'Z', M['black'], segments=12),
            kit.cable(label + ' lead', [(x, 0, AX + .155), (x - .01, .03, AX + .195), (x - .02, .15, AX + .10), (x - .03, DUCT[0], DUCT[1] + .034)], M['cable'], .004)]
x0 = X_END + .096
die += [kit.box('Strand die body', (x0 + .045, 0, AX), (.09, .16, .07), M['steel'], bevel=.004),
        kit.box('Strand die clamp frame', (x0 + .012, 0, AX), (.024, .19, .10), M['steel_dark'], bevel=.004)]
for z in (AX + .038, AX - .038):
    die.append(kit.box('Die plate heater', (x0 + .057, 0, z), (.056, .15, .008), M['heater'], bevel=.002))
die += [kit.box('Die heater terminal', (x0 + .057, .06, AX + .052), (.034, .034, .022), M['ceramic'], bevel=.003),
        kit.cable('Die heater lead', [(x0 + .057, .077, AX + .052), (x0 + .05, .12, AX + .07), (x0 + .01, .20, AX - .02), (x0 - .06, DUCT[0], DUCT[1] + .034)], M['cable'], .005)]
for y in STRAND_Y:
    die.append(kit.cylinder('Die hole', (x0 + .0905, y, AX), STRAND_R * 1.15, .002, 'X', M['black'], segments=12))
for z in (AX - .024, AX + .024):                        # face plate bolts above and below the row of holes
    die += [kit.cap_screw('Die face bolt', (x0 + .093, -.066 + .033 * k, z), 'X', .008, 1, M['steel_dark']) for k in range(5)]
die += pedestal('Die support', x0 + .045, FRAME_TOP, AX - .042, .13)
kit.join(die, 'AdapterAndDie')
DIE_FACE = x0 + .091

# Strand path: die -> under two submerged guide rolls -> over the exit roll -> air knife -> feed rolls
strand_controls = [(DIE_FACE, AX), (1.50, AX - .006), (1.57, .95), (1.64, .87), (1.75, WATER - .0665),
                   (2.62, WATER - .0665), (3.30, WATER - .045), (3.52, .895), (3.58, .9065), (3.70, .935),
                   (3.95, .975), (4.20, .996), (KNIFE_X, NIP_Z)]
# Strands in 100 mm segments (all six per segment) tagged with their distance from the die, so the start-up can grow
# them out of the die; S_NIP is where they reach the feed roll nip.
strand_paths = [kit.catmull([(x, y, z) for x, z in strand_controls]) for y in STRAND_Y]
S_END = kit.path_length(strand_paths[0])
S_NIP = 0.0
for _a, _b in zip(strand_paths[0], strand_paths[0][1:]):
    if _b.x >= FEED_X:
        S_NIP += (_b - _a).length * (FEED_X - _a.x) / (_b.x - _a.x)
        break
    S_NIP += (_b - _a).length
# The short run from the nip to the knife is its own segment, so the strands stop at the feed rolls until fed.
strands = (kit.thread_tubes('Strands', [kit.path_slice(path, 0, S_NIP) for path in strand_paths], STRAND_R, M['polymer'], curved=True)
           + kit.thread_tubes('StrandsFed', [kit.path_slice(path, S_NIP, S_END) for path in strand_paths], STRAND_R, M['polymer'],
                              step=1, s_from=S_NIP, curved=True))
xb = (BATH[0] + BATH[1]) / 2
bath = [kit.box('Bath floor', (xb, 0, WATER - .122), (2.006, .306, .003), M['stainless'], bevel=0)]
for y in (-.153, .153):
    bath.append(kit.box('Bath side', (xb, y, WATER - .05), (2.006, .003, .145), M['stainless'], bevel=0))
    bath.append(kit.box('Bath rim', (xb, y * 1.08, WATER + .022), (2.02, .025, .005), M['stainless'], bevel=.001))
for x in BATH:
    bath.append(kit.box('Bath end', (x, 0, WATER - .05), (.003, .306, .145), M['stainless'], bevel=0))
bath += [kit.box('Bath water', (xb, 0, WATER - .061), (1.994, .300, .118), M['water'], bevel=0),
         kit.box('Bath drip tray', (xb, 0, WATER - .130), (2.10, .40, .012), M['stainless'], bevel=.003),
         kit.decal('plate_line', (1.96, -.1545, WATER - .055), .10),
         kit.cylinder('Bath thermometer', (3.34, -.162, WATER - .05), .030, .016, 'Y', M['black'], segments=26),
         kit.decal('gauge_c', (3.34, -.1702, WATER - .05), .054)]
bath += kit.stand('Bath stand', BATH[0] + .09, BATH[1] - .09, -.16, .16, WATER - .136, M, bays=3)
bath += kit.pipe_run('Bath drain', [(3.50, .15, WATER - .10), (3.50, .27, WATER - .10), (3.50, .27, .06)], .014, M['stainless'], M, clamps=1)
bath += kit.ball_valve('Bath drain valve', (3.50, .27, .52), .013, 'Z', M)
chiller, cold, warm = kit.water_unit('Bath water unit', 2.46, .66, M)
bath += [chiller, kit.hose('Bath water supply', cold, (3.10, .155, WATER - .07), .014, M['hose_blue'], sag=-.05),
         kit.hose('Bath water return', warm, (3.28, .155, WATER - .09), .014, M['hose_red'], sag=-.05)]
bath += [kit.cylinder('Bath hose fitting', (x, .162, z), .017, .018, 'Y', M['brass'], segments=16) for x, z in ((3.10, WATER - .07), (3.28, WATER - .09))]
kit.join(bath, 'WaterBath')
rolls = []
for x, z in ((1.75, WATER - .0665 + STRAND_R + .025), (2.62, WATER - .0665 + STRAND_R + .025), (3.58, .9065 - STRAND_R - .025)):
    rolls.append(kit.cylinder('Bath guide roll', (x, 0, z), .025, .284, 'Y', M['stainless'], segments=24))
    rolls.append(kit.cylinder('Guide roll axle', (x, 0, z), .008, .304, 'Y', M['steel'], segments=14))
    low, high = min(z, WATER) - .02, max(z, WATER) + .055
    for y in (-.147, .147):                             # hangers hook over the rim and are locked with a star knob
        out = 1 if y > 0 else -1
        rolls += [kit.box('Guide roll hanger', (x, y, (low + high) / 2), (.030, .005, high - low), M['stainless'], bevel=.001),
                  kit.box('Guide roll hook', (x, y + out * .022, high - .003), (.030, .048, .005), M['stainless'], bevel=.001),
                  kit.cylinder('Guide roll knob', (x, y + out * .040, high + .010), .013, .020, 'Z', M['black'], segments=10)]
kit.join(rolls, 'BathGuideRolls')

# Air knife on its own table with a drain tray; the blower stands behind the line
KNIFE_AIR = 3.92
knife = kit.stand('Air knife stand', KNIFE_AIR - .10, KNIFE_AIR + .10, -.13, .13, .884, M, post=.04, front_tie=True)
knife += [kit.box('Air knife collector', (KNIFE_AIR, 0, .890), (.32, .34, .012), M['stainless'], bevel=.002),
          kit.box('Air knife collector lip', (KNIFE_AIR, -.168, .905), (.32, .004, .03), M['stainless'], bevel=0),
          kit.box('Air knife collector lip', (KNIFE_AIR, .168, .905), (.32, .004, .03), M['stainless'], bevel=0)]
for z in (.975 + .03, .975 - .03):
    knife.append(kit.box('Air knife manifold', (KNIFE_AIR, 0, z), (.05, .20, .025), M['stainless'], bevel=.004))
    knife.append(kit.box('Air knife slot', (KNIFE_AIR, 0, z - .0125 * (1 if z > .975 else -1)), (.004, .18, .002), M['black'], bevel=0))
    knife.append(kit.cylinder('Air knife spigot', (KNIFE_AIR, .125, z), .015, .05, 'Y', M['steel'], segments=18))
for y in (-.108, .108):
    knife.append(kit.cylinder('Air knife column', (KNIFE_AIR - .034, y, .97), .008, .16, 'Z', M['steel'], segments=14))
    knife += [kit.box('Air knife clamp', (KNIFE_AIR - .018, y, z), (.055, .018, .022), M['steel_dark'], bevel=.002) for z in (.945, 1.005)]
blower = Vector((KNIFE_AIR, .56, .235))
knife += kit.radial_blower('Air knife blower', *blower, M, r=.13)
outlet = blower + Vector((.065, 0, .16))
knife += [kit.box('Blower base plate', (blower.x, .49, .075), (.34, .40, .02), M['paint_dark'], bevel=.004),
          kit.box('Blower saddle', (blower.x, .56, .10), (.20, .10, .05), M['paint_dark'], bevel=.004),
          kit.box('Blower motor saddle', (blower.x, .425, .13), (.10, .08, .10), M['paint_dark'], bevel=.003),
          kit.cylinder('Blower outlet spigot', outlet + Vector((0, 0, .02)), .030, .06, 'Z', M['steel'], segments=22),
          kit.cable('Air knife hose', [outlet + Vector((0, 0, .04)), outlet + Vector((0, -.02, .28)), (KNIFE_AIR + .02, .28, .97), (KNIFE_AIR, .145, 1.005)], M['rubber'], .020),
          kit.cable('Air knife hose', [outlet + Vector((0, 0, .04)), outlet + Vector((0, -.08, .20)), (KNIFE_AIR + .03, .26, .86), (KNIFE_AIR, .145, .945)], M['rubber'], .020)]
knife += [kit.cylinder('Blower mount', (blower.x + dx, .49 + dy, .033), .026, .066, 'Z', M['rubber'], segments=14) for dx in (-.14, .14) for dy in (-.17, .17)]
kit.join(knife, 'AirKnife')

# Strand pelletiser: closed base with the drives behind, enclosed cutting chamber with feed rolls, bed knife and rotor
LOWER_Z = NIP_Z - STRAND_R - ROLL_R
housing = kit.machine_base('Pelletiser base', 4.22, 4.82, -.20, .60, .74, M)
housing += [kit.box('Pelletiser rear wall', (4.52, .21, 1.02), (.56, .02, .54), M['paint'], bevel=.006),
            kit.box('Pelletiser top', (4.52, .02, 1.30), (.58, .42, .022), M['paint'], bevel=.008, segments=2),
            kit.box('Pelletiser floor', (4.52, .02, .75), (.56, .40, .02), M['stainless'], bevel=.003),
            kit.box('Pelletiser inlet wall', (4.25, .02, 1.02), (.02, .40, .54), M['paint'], bevel=.004),
            kit.box('Pelletiser end wall', (4.79, .02, 1.02), (.02, .40, .54), M['paint'], bevel=.004),
            kit.box('Strand inlet frame', (4.237, 0, NIP_Z), (.010, .15, .05), M['steel'], bevel=.003),
            kit.box('Strand inlet slot', (4.2315, 0, NIP_Z), (.003, .10, .014), M['black'], bevel=0),
            kit.box('Strand guide comb', (4.28, 0, NIP_Z - .008), (.04, .10, .01), M['brass'], bevel=.002),
            kit.box('Bed knife', (KNIFE_X - .0125, 0, KNIFE_TOP - .01), (.025, .13, .02), M['chrome'], bevel=.0005),
            kit.box('Bed knife holder', (KNIFE_X - .0125, .065, KNIFE_TOP - .042), (.025, .27, .044), M['steel_dark'])]
housing.append(kit.guard_panel('Pelletiser window', 4.26, 4.78, .76, 1.29, -.18, M, handle=True))
# Shafts of the driven lower roll and the rotor enter through flanged bearings in the rear wall
for x, z, r, start in ((FEED_X, LOWER_Z, .014, .0608), (ROTOR[0], ROTOR[1], .018, .0712)):
    housing += [kit.cylinder('Drive shaft', (x, (start + .20) / 2, z), r, .20 - start, 'Y', M['steel'], segments=20),
                kit.cylinder('Shaft bearing', (x, .189, z), .034, .022, 'Y', M['cast'], segments=28)]
    housing += [kit.cap_screw('Shaft bearing bolt', (x + .026 * math.cos(a), .174, z + .026 * math.sin(a)), 'Y', .006, -1, M['steel']) for a in [TAU * (k + .5) / 4 for k in range(4)]]
hopper = [(4.40, -.10, .895), (4.60, -.10, .895), (4.60, .10, .895), (4.40, .10, .895)]        # pellet funnel under the rotor
throat = [(4.42, -.04, .762), (4.50, -.04, .762), (4.50, .04, .762), (4.42, .04, .762)]
housing += [kit.plate('Pellet funnel', [hopper[k], hopper[(k + 1) % 4], throat[(k + 1) % 4], throat[k]], .003, M['stainless']) for k in range(4)]
housing += [kit.box('Pellet funnel opening', (4.46, 0, .7615), (.08, .08, .002), M['black'], bevel=0),
            kit.box('Pellet outlet frame', (4.806, 0, .665), (.014, .18, .12), M['steel_dark'], bevel=.003),
            *slope('Pellet chute', (4.80, 0, .640), (5.045, 0, .605), .12, M['stainless'], lip=.055),
            kit.box('Loading cylinder bracket', (FEED_X, 0, 1.245), (.05, .18, .02), M['steel_dark'], bevel=.003),
            kit.box('Loading cylinder hanger', (FEED_X, 0, 1.2725), (.02, .02, .035), M['steel_dark'], bevel=0),
            kit.box('Rotor belt guard', (4.555, .262, .935), (.27, .075, .33), M['paint_accent'], bevel=.016, segments=2),
            kit.box('Rotor belt guard rim', (4.555, .226, .935), (.29, .008, .35), M['paint_accent'], bevel=.002),
            kit.box('Feed roll gear head', (FEED_X, .275, LOWER_Z), (.12, .11, .13), M['cast'], bevel=.012, segments=2)]
for label, x, y, z, r, length in (('Rotor motor', 4.62, .445, .844, .08, .22), ('Feed roll motor', FEED_X, .43, LOWER_Z, .05, .16)):
    motor = kit.motor(label, (0, 0, 0), r, length, 1, M, feet=label == 'Rotor motor')
    motor.location, motor.rotation_euler.z = (x, y, z), -math.pi / 2                             # flange toward the line
    housing.append(motor)
housing += [kit.box('Feed roll drive post', (FEED_X, .275, (LOWER_Z - .065 + .74) / 2), (.08, .07, LOWER_Z - .065 - .74), M['paint_dark'], bevel=.003),
            kit.decal('crush', (4.40, -.212, .7225), .07), kit.decal('glove', (4.71, -.212, .7225), .032),
            kit.decal('plate_line', (4.35, -.206, .23), .09)]
housing.append(kit.stack_light('Pelletiser beacon', (4.34, .12, 1.311), M))
# Local operator box on the hood
housing += [kit.box('Pelletiser box post', (4.70, -.06, 1.335), (.04, .04, .06), M['paint_dark'], bevel=.003),
            kit.box('Pelletiser operator box', (4.70, -.07, 1.455), (.17, .09, .20), M['paint'], bevel=.010, segments=2),
            kit.box('Pelletiser display bezel', (4.70, -.117, 1.49), (.13, .008, .08), M['black'], bevel=.002),
            kit.box('Pelletiser display', (4.70, -.122, 1.49), (.112, .003, .062), M['screen'], bevel=0),
            kit.box('Pelletiser stop plate', (4.747, -.116, 1.405), (.042, .004, .042), M['estop_base'], bevel=0)]
housing += [kit.cylinder('Pelletiser button', (4.655 + .046 * k, -.121, 1.405), .011, .012, 'Y', M[key], segments=16) for k, key in enumerate(('lamp_green', 'black', 'estop'))]
kit.join(housing, 'PelletiserHousing')
# Roll and rotor axes lie along world +Y (local X turned by 90 deg about Z): a positive turn moves a roll's top
# toward +X. The lower roll turns positive and the upper negative, so both nip contacts move the strands
# downstream.
for name, z, sign, mat in (('FeedRollLower', NIP_Z - STRAND_R - ROLL_R, 1, M['knurl']),
                           ('FeedRollUpper', NIP_Z + STRAND_R + ROLL_R, -1, M['rubber'])):
    owner = kit.empty(name, (FEED_X, 0, z), group='haul')
    owner.rotation_euler.z = math.pi / 2       # local X along world Y (roll axis)
    parts = [kit.cylinder(name + '_body', (0, 0, 0), ROLL_R, .12, 'X', mat, segments=40)]
    if sign > 0:                                        # clamp nut on the free end of the driven roll
        parts += [kit.cylinder(name + ' washer', (-.0615, 0, 0), .022, .003, 'X', M['steel_dark'], segments=24),
                  kit.hexagon(name + ' nut', (-.068, 0, 0), .024, .010, 'X', M['steel'])]
    for k in range(20 if mat is M['knurl'] else 4):
        ridge = kit.box(name + '_mark', (0, 0, ROLL_R), (.12, .004 if k % 5 else .010, .0015), M['steel_dark'] if k % 5 else M['warning'], bevel=0)
        ridge.rotation_euler.x = TAU * k / (20 if mat is M['knurl'] else 4)
        parts.append(ridge)
    roll = kit.join(parts, name + '_body')
    roll.parent = owner
    kit.spin(owner, 'haul', TURNS['haul'], FRAMES, sign=sign)
    if name == 'FeedRollUpper':
        upper_roll = owner
# Upper (press) roll yoke: side arms on the roll axle and a top beam. Two pneumatic loading cylinders under the
# pelletiser top press the roll onto the strands; for threading the yoke stands 25 mm higher.
ROLL_Z = NIP_Z + STRAND_R + ROLL_R
YOKE_Z = ROLL_Z + ROLL_R + .014
yoke = [upper_roll, kit.box('Press roll yoke beam', (FEED_X, 0, YOKE_Z), (.045, .156, .016), M['paint_accent'], bevel=.003)]
for y in (-.07, .07):
    yoke += [kit.box('Press roll yoke arm', (FEED_X, y, (ROLL_Z + YOKE_Z) / 2), (.035, .008, YOKE_Z - ROLL_Z + .02), M['paint_accent'], bevel=.002),
             kit.cylinder('Press roll axle bearing', (FEED_X, y * .94, ROLL_Z), .012, .02, 'Y', M['steel_dark'], segments=20)]
bpy.context.view_layer.update()
nip = kit.carrier('PressRollYoke')
kit.mount(yoke, nip)
for y in (-.07, .07):
    kit.linked_cylinder('Press roll loading cylinder', (FEED_X, y, 1.235), (FEED_X, y, 1.15), (FEED_X, y, YOKE_Z + .008), .018, .007, M, nip,
                        inset=.025)
OPEN = .025
kit.actuate(nip, FRAMES, (0, 0, OPEN))
# First pellets of the start-up: a small handful that drops from the rotor down the chute onto the classifier deck.
first = []
for k in range(24):
    pellet = kit.cylinder('First pellet', (.012 * math.sin(k * 2.4), .02 * math.cos(k * 1.7), .004 * (k % 3)), STRAND_R, PELLET * MM,
                          'Y' if k % 2 else 'X', M['pellet'], segments=8)
    first.append(pellet)
first = kit.join(first, 'FirstPellets')
FIRST_PATH = [(ROTOR[0] - .01, 0, ROTOR[1] - .065), (4.45, 0, .76), (4.45, 0, .69), (4.75, 0, .66), (5.05, 0, .63), (5.35, 0, .592)]
first.location = FIRST_PATH[0]
rotor = kit.empty('PelletRotor', (ROTOR[0], 0, ROTOR[1]), group='cutter')
rotor.rotation_euler.z = math.pi / 2
parts = [kit.cylinder('Rotor hub', (0, 0, 0), .035, .13, 'X', M['steel'], segments=32),
         kit.cylinder('Rotor journal', (.0675, 0, 0), .018, .007, 'X', M['steel'], segments=20),
         kit.cylinder('Rotor clamp washer', (-.067, 0, 0), .026, .004, 'X', M['steel_dark'], segments=24),
         kit.hexagon('Rotor clamp nut', (-.074, 0, 0), .030, .012, 'X', M['steel'])]
for k in range(EDGES):
    blade = kit.box('Rotor blade', (0, 0, .0425), (.13, .004, .016), M['chrome'], bevel=.0005)
    blade.rotation_euler.x = TAU * k / EDGES
    parts.append(blade)
kit.join(parts, 'PelletRotor_body').parent = rotor
kit.spin(rotor, 'cutter', TURNS['cutter'], FRAMES, sign=-1)     # knife-side blades sweep down past the bed knife edge

# Vibrating classifier on coil springs; the deck passes good pellets on to the octabin, clusters leave at the side
DECK = (4.98, 5.68, .585)                               # x range and top of the screen deck
xc = (DECK[0] + DECK[1]) / 2
cls = [kit.box('Classifier deck', (xc, 0, .58), (.70, .40, .01), M['steel_dark'], bevel=0),
       kit.box('Classifier wall', (xc, -.205, .61), (.70, .01, .09), M['stainless'], bevel=.002),
       kit.box('Classifier wall', (xc, .205, .61), (.70, .01, .09), M['stainless'], bevel=.002),
       kit.box('Classifier inlet wall', (DECK[0], 0, .583), (.01, .40, .036), M['stainless'], bevel=.002)]
cls += [kit.box('Classifier screen bar', (xc, -.19 + .02 * k, DECK[2] + .001), (.69, .004, .003), M['stainless'], bevel=0) for k in range(20)]
cls += [kit.box('Classifier side beam', (xc, y, .555), (.66, .035, .04), M['paint_mid'], bevel=.004) for y in (-.165, .165)]
for x in (xc - .27, xc + .27):
    cls.append(kit.box('Classifier cross beam', (x, 0, .555), (.04, .33, .035), M['paint_mid'], bevel=.003))
    for y in (-.165, .165):
        cls += [kit.torus('Classifier spring', (x, y, z), .020, .0045, 'Z', M['steel_dark'], segments=14, sides=6) for z in (.452, .467, .482, .497, .512, .527)]
        cls += [kit.cylinder('Classifier spring cup', (x, y, z), .027, .008, 'Z', M['steel'], segments=18) for z in (.443, .534)]
for y in (-.27, .27):                                   # unbalance motors on both flanks
    out = 1 if y > 0 else -1
    cls += [kit.motor('Vibration motor', (xc + .05, y, .56), .042, .13, 1, M),
            kit.box('Vibration motor bracket', (xc + .05, y - out * .053, .575), (.13, .024, .07), M['steel_dark'], bevel=.003)]
cls += kit.stand('Classifier stand', xc - .29, xc + .29, -.165, .165, .438, M, front_tie=True)
cls += slope('Pellet outlet chute', (5.675, 0, .578), (5.93, 0, .560), .16, M['stainless'], lip=.05)
cls += [kit.box('Oversize outlet', (5.10, -.245, .545), (.09, .08, .012), M['stainless'], bevel=0),
        kit.box('Oversize outlet front', (5.10, -.284, .50), (.09, .003, .10), M['stainless'], bevel=0),
        kit.box('Oversize outlet cheek', (5.055, -.248, .50), (.003, .075, .10), M['stainless'], bevel=0),
        kit.box('Oversize outlet cheek', (5.145, -.248, .50), (.003, .075, .10), M['stainless'], bevel=0)]
for dx, dy, sx, sy in ((0, -.10, .26, .006), (0, .10, .26, .006), (-.13, 0, .006, .20), (.13, 0, .006, .20)):      # crate for clusters
    cls.append(kit.box('Oversize crate wall', (5.10 + dx, -.335 + dy, .10), (sx, sy, .18), M['hose_blue'], bevel=0))
cls.append(kit.box('Oversize crate floor', (5.10, -.335, .012), (.26, .20, .006), M['hose_blue'], bevel=0))
kit.join(cls, 'Classifier')
# Octabin: eight-sided carton with a liner on a timber pallet
ox, rim = 6.14, .55
binparts = [octagon('Octabin', ox, 0, .335, .012, .125, rim, M['carton']),
            octagon('Octabin liner', ox, 0, .338, .018, rim - .045, rim + .003, M['liner']),
            octagon('Octabin strap', ox, 0, .3365, .004, .24, .256, M['black']),
            octagon('Octabin strap', ox, 0, .3365, .004, .40, .416, M['black']),
            kit.cylinder('Octabin pellets', (ox, 0, .43), .296, .08, 'Z', M['pellet'], radius2=.03, segments=40),
            kit.box('Octabin fill', (ox, 0, .30), (.42, .42, .20), M['pellet'], bevel=0)]
binparts += [kit.box('Pallet runner', (ox, y, .05), (.70, .09, .076), M['timber'], bevel=.003) for y in (-.30, 0, .30)]
binparts += [kit.box('Pallet board', (ox - .30 + .15 * k, 0, z), (.10, .70, .022), M['timber'], bevel=.003) for k in range(5) for z in ((.011, .099) if k % 2 == 0 else (.099,))]
binparts.append(kit.box('Octabin floor', (ox, 0, .118), (.58, .58, .014), M['carton'], bevel=0))
kit.join(binparts, 'Octabin')

# Controls and operator station
kit.cabinet('Control cabinet', (-1.50, .95, 0), (-.62, 1.35, 1.95), M)
kit.stack_light('Stack light', (-1.18, 1.15, 1.95), M)
kit.hmi_pedestal('Operator panel', (-.95, -.78, 0), (-.95, -.78, 1.42), M)   # beside the drive, clear of the barrel view
kit.plant_services('Plant services', -1.50, 6.30, 1.78, M, drops=(3.05, 5.15))

# Flow markers: feed pellets and vacuum-vent vapour (group "resin", they follow the screws during start-up); strand and
# pellet markers (group "flow", steady running only)
_feed = kit.catmull([(.064, .55, AX + .62), (.064, .55, AX + .40), (.064, .30, AX + .37), (.064, .12, AX + .36),
                 (.064, .02, AX + .28), (.064, 0, AX + .12), (.20, Y_A, AX + .002)], 6)
kit.ride('FeedPellet', _feed, 10, kit.path_length(_feed) / 10, 2 * kit.path_length(_feed), M['pellet'], .0035, FRAMES, 'pellet',
         group='resin')
for y in (STRAND_Y[0], STRAND_Y[-1]):
    _strand = kit.catmull([(x, y, z) for x, z in strand_controls])
    count = math.ceil(kit.path_length(_strand) / STRAND_TRAVEL)
    kit.ride('StrandMarker%s' % ('A' if y < 0 else 'B'), _strand, count, STRAND_TRAVEL, STRAND_TRAVEL, M['polymer_marker'], .0032,
             FRAMES)
_pellets = kit.catmull([(KNIFE_X + .006, 0, KNIFE_TOP - .03), (4.45, 0, .80), (4.45, 0, .66), (4.75, 0, .66), (5.05, 0, .62),
                    (5.60, 0, .592), (5.80, 0, .576), (5.93, 0, .567), (6.02, 0, .52), (6.10, 0, .468)], 6)
kit.ride('PelletMarker', _pellets, 12, kit.path_length(_pellets) / 12, 3 * kit.path_length(_pellets), M['pellet'], .003, FRAMES,
         'pellet')
_vapour = kit.catmull([(xv, 0, AX + .08), (xv, .035, LINE_Z), (xv, .12, LINE_Z), (xv, .60, LINE_Z), (xv, TRAP_Y - .008, LINE_Z - .035),
                   (xv, TRAP_Y, LINE_Z - .10), (xv, TRAP_Y, .70)], 6)
kit.ride('VapourMarker', _vapour, 6, kit.path_length(_vapour) / 6, 3 * kit.path_length(_vapour), M['water'], .008, FRAMES,
         group='resin')

kit.bake_linear()
sc.timeline_markers.new('Steady line: all drives at teaching speed (0.1x)', frame=0)

# ---------------------------------------------------------------------- metadata / render
# Start-up: drive turns follow the steady ratios per metre of strand (120 rpm screws, 250 rpm rotor at 6 m/min).
SCREW_PER_M, HAUL_PER_M, ROTOR_PER_M = RPM['screw'] / LINE_SPEED, 1000 / (math.pi * FEED_ROLL), RPM['cutter'] / LINE_SPEED
# Metres of strand run during the side-feeder start, the rotor spin-up and the first pellets: physical turn ratios that
# are not whole loops of the playback clips, so every step visibly turns its drives.
SIDE_RUN, ROTOR_RUN, RUN = .3, .2, .6
STARTUP, CONTROLS = kit.startup(
    ['예열과 온도 안정화가 끝난 모형입니다. 주 스크류와 사이드 피더를 거쳐 스트랜드가 나온 뒤 커터, 피드 롤, 펠릿 순서로 살펴보세요.',
     'The model starts after warm-up and soaking. Follow the main screws and side feeder, then inspect the cutter, feed rolls and first pellets.'],
    [kit.step('screw', ['압출 시작 · 주 스크류', 'Start extruding · main screws'],
              ['주 스크류 슬라이더를 움직여 스트랜드 6가닥이 수조의 가이드 롤 아래와 에어 나이프를 지나 피드 롤에 도달하는지 확인하세요.',
               'Move the main screw slider and follow the six strands under the bath guide rolls and past the air knife to the feed rolls.'],
              once=True, spin={'screw': [round(S_NIP * SCREW_PER_M, 4), 0]}, thread=[0, S_NIP]),
     kit.step('side', ['사이드 피더 기동', 'Start the side feeder'],
              ['스트랜드가 나오고 있습니다. 사이드 피더를 돌려 B5로 부원료를 넣으세요. 사이드 피더는 주 스크류가 도는 동안에만 기동합니다.',
               'The strands are running. Turn the side feeder to add the second component at B5; it only starts while the '
               'main screws turn.'],
              needs=['screw'], once=True,
              spin={'side': [round(SIDE_RUN * RPM['side'] / LINE_SPEED, 4), 0], 'screw': [round(SIDE_RUN * SCREW_PER_M, 4), 0]}),
     kit.step('cutter', ['커터 로터 기동', 'Start the cutter rotor'],
              ['스트랜드를 넣기 전에 커터 로터를 먼저 돌리세요. 로터가 돌지 않으면 피드 롤을 닫을 수 없습니다.',
               'Start the cutter rotor before feeding the strands; the feed rolls cannot close until it turns.'],
              needs=['screw'], once=True,
              spin={'cutter': [round(ROTOR_RUN * ROTOR_PER_M, 4), 0], 'screw': [round(ROTOR_RUN * SCREW_PER_M, 4), 0]}),
     kit.step('nip', ['피드 롤 가압 · 실린더', 'Close the feed rolls · loading cylinders'],
              ['로터가 돌고 있습니다. 가압 실린더로 상부 피드 롤을 내려 스트랜드를 물리세요.',
               'The rotor is turning. Lower the upper feed roll with the loading cylinders to grip the strands.'],
              needs=['screw', 'cutter'], move='nip'),
     kit.step('haul', ['피드 롤 이송 · 첫 펠릿', 'Feed the strands · first pellets'],
              ['피드 롤이 스트랜드를 물었습니다. 피드 롤을 돌려 스트랜드를 커터로 보내 첫 펠릿을 만드세요. 이송이 시작되면 피드 롤을 열 수 없습니다.',
               'The feed rolls grip the strands. Turn them to feed the strands into the cutter for the first pellets; the '
               'rolls stay closed once feeding starts.'],
              needs=['nip'], locks=['nip'], once=True, thread=[S_NIP, S_END],
              spin={'haul': [round(RUN * HAUL_PER_M, 4), 0], 'cutter': [round(RUN * ROTOR_PER_M, 4), 0], 'screw': [round(RUN * SCREW_PER_M, 4), 0]},
              release={'node': 'FirstPellets', 'at': .1, 'path': [kit.three(p) for p in FIRST_PATH]})],
    ['기동 완료 · "자동 공정으로 돌아가기"를 누른 뒤 "재생"을 누르면 정상 운전(0.1배 교육 속도)을 재생합니다.',
     'Start-up complete. Choose "Return to cycle" then "Play" to see steady running at the 0.1x teaching speed.'],
    LOOP)
META = {
    'id': 'compounding', 'duration': LOOP, 'frames': [0, FRAMES],
    'poster': 'assets/equipment/compounding-motion-poster.png', 'model': 'assets/equipment/compounding-motion.glb',
    'center': [2.45, .95, 0], 'span': [8.6, 2.5], 'zoom': [.7, 14],
    'controls': CONTROLS, 'startup': STARTUP,
    'views': [{'key': 'all', 'label': ['전체 라인', 'Whole line'], 'center': [2.45, .95, 0], 'zoom': 1},
              kit.camera_view('screw', ['스크류·배럴 단면', 'Screws & barrel cutaway'], (.64, 0, AX), (1.0, -5.0, 5.2), 6),
              kit.camera_view('finish', ['수조·펠릿타이저', 'Bath & pelletiser'], (3.9, 0, .95), (1.5, -6.0, 2.5), 2.2),
              kit.camera_view('cutter', ['피드 롤·커터', 'Feed rolls & cutter'], (FEED_X + .05, 0, 1.0), (1.0, -6.0, 1.5), 9)],
    # No established compounding temperature profile exists (see the zone table), so block set points are typed
    # into the panel, kept in this browser and shown without a reference band.
    'heat': {'input': 'panel', 'reference': None,
             'title': ['배럴 블록·다이 설정 온도 (여기서 입력)', 'Barrel block and die set points (enter here)'],
             'note': ['이축 컴파운딩의 그레이드별 온도 근거는 확립되지 않아 참고 범위를 표시하지 않습니다. 장비 도면과 그레이드 TDS로 각 블록을 대응한 뒤 '
                      '설정값을 입력하면 색으로 비교합니다. 입력값은 이 브라우저에만 저장되며 실측 온도가 아닙니다. B1은 수냉 공급부입니다.',
                      'No grade-specific temperature basis is established for twin-screw compounding, so no reference band is shown. '
                      'Map each block with the machine drawing and grade TDS, then enter set points to compare them by colour. Entries '
                      'stay in this browser and are not measured temperatures. B1 is the water-cooled feed block.'],
             'scale_labels': {'melt': ['배럴 블록·다이', 'Barrel blocks & die'], 'tool': ['냉각', 'Cooling']},
             'zones': [kit.heat_box('B%d' % (i + 1), 'B%d' % (i + 1), ['B%d' % (i + 1), 'B%d' % (i + 1)],
                                    (i * BLOCK + .004, Y_B + BORE + .003, AX - BLOCK_H / 2 - .003), ((i + 1) * BLOCK - .004, BLOCK_W / 2 + .004, AX + BLOCK_H / 2 + .003))
                       for i in range(1, 10)]
             + [kit.heat_band('adapter', 'die', ['어댑터·다이', 'Adapter & die'], X_END + .005, X_END + .091, .072, AX, full=True),
                kit.heat_box('die', 'die', ['어댑터·다이', 'Adapter & die'], (X_END + .094, -.083, AX - .046), (X_END + .188, .083, AX + .046), half=False)]},
    'stages': [['공급·이송', 'Feed & convey'], ['용융·혼합', 'Melt & mix'], ['탈가스', 'Devolatilization'],
               ['다이·펠릿 절단', 'Die & pelletize']],
    'turns': TURNS, 'cut_edges': EDGES,
    'study': {'rpm': RPM['screw'], 'speed': LINE_SPEED, 'diameter': FEED_ROLL, 'pitch': PELLET},
    'teaching': {'time_scale': TIME_SCALE, 'rpm': {key: round(value, 2) for key, value in RPM.items()},
                 'line_speed_m_min': LINE_SPEED, 'pellet_mm': PELLET, 'feed_roll_mm': FEED_ROLL,
                 'loop_note': 'Each drive turns a whole number of symmetric steps per loop (within 0.6 % of the scaled speed).'},
    'spec': {'basis': 'Pack B grade C teaching values; brand-neutral; not an OEM drawing or PHA setting',
             'screw_d_mm': 32, 'l_d': 40, 'barrel_blocks': 10, 'centre_distance_mm': round(CENTRE / MM, 2),
             'do_di': 1.55, 'shaft_height_mm': round(AX / MM), 'elements': [list(e) for e in ELEMENTS],
             'feed': 'loss-in-weight, B1', 'atmospheric_vent': 'B4', 'side_feeder': 'B5', 'vacuum_vent': 'B9',
             'strand_holes': '6 x 3 mm, 12 mm pitch', 'bath_m': 2.0, 'feed_roll_mm': FEED_ROLL,
             'rotor_mm': 100, 'rotor_blades': EDGES, 'classifier_mm': '700 x 400', 'press_roll_lift_mm': OPEN * 1000,
             'loading_cylinders': 2,
             'sources': 'output/research/pha-equipment-realism-20261017/pack-b-answer-notes.md'},
}

kit.floor('Floor', -1.5, 6.5, -.9, 1.45, M)
kit.publish(OUT, META, int(FRAMES * .3), 'screw', 'Teaching rig; Pack B teaching dimensions, no OEM drawing, process setpoint, CFD or thermal prediction.',
            [nip], [first])
lines.write_manifest()
print('COMPOUNDING_EXPORT_OK', flush=True)
