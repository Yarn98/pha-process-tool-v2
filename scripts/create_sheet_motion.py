"""Real-scale flat-sheet extrusion line (brand-neutral teaching model).

blender -b --factory-startup --python scripts/create_sheet_motion.py

Pack B sheet base (grade C teaching values; output/research/pha-equipment-realism-20261017/pack-b-answer-notes.md):
- D45 30D extruder feeding a 500 x 160 x 120 mm coat-hanger flat die (1 mm lip gap example);
- a 3-roll stack of 250 mm rolls with a 600 mm face: the bearing blocks sit in a portal frame (two box columns per side on
  a bed, tied by crossheads), each roll has a hollow-shaft gear unit with a rotary union on the drive side (separate supply
  and return hoses to a common header) and gap adjusters stand on both sides;
- the web runs as an S through the stack (top-middle nip, round the middle roll, middle-bottom nip, round
  the bottom roll), then over a 2 m roller table (80 mm rolls at 200 mm pitch);
- two 15 mm edge-trim knives, 120 mm haul-off rolls and a winder on a 76 mm core (shown at 250 mm; the rpm
  falls as the roll grows to 500 mm).
For the start-up sequence the top roll, its bearing blocks and rotary union ride a carriage that two hydraulic cylinders
on a crosshead lower onto the sheet (30 mm gap for threading). The bottom roll rides a second carriage: on each side a
gap adjuster (a vertical hydraulic cylinder under the bearing block and a spindle-set wedge stop under the middle roll's
block) raises it from 11 mm to the set gap of the middle-bottom nip. The sheet is built in 100 mm segments tagged with
their distance from the lip, and the wound roll grows from its core while winding starts.
The model runs in real time at a 3 m/min line speed. Every roll turns at the same surface speed,
n = 1000 v / (pi d), and the 250 mm stack rolls turn exactly once per loop.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import pha_blender_kit as kit  # noqa: E402
import create_line_models as lines  # noqa: E402

OUT = ROOT / 'assets/equipment'
FPS = 24
LINE_SPEED = 3.0                                  # m/min
V = LINE_SPEED / 60                               # m/s
STACK_D, TABLE_D, HAUL_D, WOUND_D, CORE_D = 250.0, 80.0, 120.0, 250.0, 76.0
FRAMES = round(math.pi * STACK_D / 1000 / V * FPS)
LOOP = FRAMES / FPS                               # one stack-roll turn
TRAVEL = V * LOOP                                 # web advance per loop
turns_of = lambda d_mm: TRAVEL / (math.pi * d_mm / 1000)
TURNS = {'roll': 1, 'winder': 1, 'screw': 10}
assert abs(turns_of(STACK_D) - 1) < .002 and abs(turns_of(WOUND_D) - 1) < .002
RPM = {'stack': 1000 * LINE_SPEED / (math.pi * STACK_D), 'table': 1000 * LINE_SPEED / (math.pi * TABLE_D),
       'haul': 1000 * LINE_SPEED / (math.pi * HAUL_D), 'winder_at_250': 1000 * LINE_SPEED / (math.pi * WOUND_D),
       'winder_at_500': 1000 * LINE_SPEED / (math.pi * 500), 'screw': TURNS['screw'] / LOOP * 60}

D, AX = .045, 1.00
T = .001                                          # sheet thickness (lip gap example)
WIDTH, TRIMMED = .48, .45                         # 500 mm die, neck-in; 15 mm trimmed each side
FACE = .60
R = STACK_D / 2000
X_E = 0.0                                         # extruder barrel flange
X_DIE = .25                                       # flat die inlet face
X_S = X_DIE + .16 + .024 + .10                    # stack axis: lip exit 100 mm before the nip line
Z_T, Z_M = AX + R + T / 2, AX - R - T / 2
Z_B = Z_M - 2 * R - T
Z_SHEET = Z_B - R - T / 2                         # web level after the bottom roll
TABLE = [X_S + .40 + .2 * k for k in range(10)]
X_TRIM, X_HAUL = X_S + 2.45, X_S + 2.70
WR = WOUND_D / 2000
X_WIND = X_S + 3.25

kit.reset_scene('PHA sheet line')
sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 0, FRAMES
M = kit.palette()
M['sheet'] = kit.material('Polymer / sheet (translucent)', '#3E8C5A', 0, .25, alpha=.75)
M['core'] = kit.material('Paper / winder core', '#B89A6A', 0, .85)



# Local parts: sheet-metal and drive details that this line repeats
def column(name, x, y, z0, z1, mat):
    """Box column on a bolted foot flange, stiffened by two gussets along the bed."""
    parts = [kit.box(name, (x, y, (z0 + z1) / 2), (.08, .08, z1 - z0), mat, bevel=.006, segments=2),
             kit.box(name + ' flange', (x, y, z0 + .009), (.17, .10, .018), mat, bevel=.003)]
    for d in (-1, 1):
        parts.append(kit.plate(name + ' gusset', [(x + d * .04, y, z0 + .018), (x + d * .08, y, z0 + .018), (x + d * .04, y, z0 + .13)], .010, mat))
        parts += [kit.hexagon(name + ' anchor', (x + d * .066, y + e * .032, z0 + .024), .020, .012, 'Z', M['steel']) for e in (-1, 1)]
    return parts


ext = kit.single_screw_extruder('Extruder', D, 30, X_E, AX, M, FRAMES, TURNS['screw'])
head = [kit.cylinder('Adapter', (.068, 0, AX), .055, .135, 'X', M['steel'], segments=40),
        kit.heater_band('Adapter heater', .03, .056, .04, M['heater'], M['ceramic'], (0, AX)),
        kit.box('Screen changer plate', (.10, 0, AX), (.035, .30, .13), M['steel_dark'], bevel=.004),
        kit.box('Screen changer block', (.10, -.20, AX), (.05, .10, .14), M['paint'], bevel=.006),
        kit.cylinder('Screen changer cylinder', (.10, -.32, AX), .025, .16, 'Y', M['chrome']),
        kit.cylinder('Melt pressure sensor', (.06, 0, AX + .085), .006, .06, 'Z', M['stainless']),
        kit.cylinder('Melt pressure head', (.06, 0, AX + .125), .014, .03, 'Z', M['stainless']),
        kit.cable('Melt sensor lead', [(.06, 0, AX + .14), (.05, .02, AX + .20), (-.04, .12, AX + .10), (-.06, .18, AX + .01)], M['cable'], .005),
        kit.cylinder('Feed pipe', (.20, 0, AX), .045, .10, 'X', M['steel'], segments=32),
        kit.heater_band('Feed pipe heater', .185, .046, .05, M['heater'], M['ceramic'], (0, AX)),
        *kit.stand('Die support', X_DIE + .06, X_DIE + .06, -.16, .16, AX - .078, M, tie=.25),
        kit.box('Die saddle', (X_DIE + .06, 0, AX - .069), (.08, .40, .018), M['steel'], bevel=.003),
        kit.decal('hot', (X_DIE + .08, -.262, AX), .10)]
kit.join(head, 'AdapterAndFeedPipe')
lip = kit.flat_die('Flat die', X_DIE, .50, .16, .12, AX, M)

# 3-roll stack. Per side two box columns stand on the bed beam and carry the crosshead with the top gap cylinder; the bearing
# blocks sit between them on linear guides. The columns stay outside the roll silhouettes and every guide arm sits on the
# side away from the web, so the S-wrap stays open to the operator.
BLOCK_Y, POST_X, BED_TOP = FACE / 2 + .07, .205, .14
HALF_BLOCK = kit.bearing_block(R) / 2
CROSSHEAD = Z_T + .41                               # lower face, where the top gap cylinders hang
frame = []
for side in (-1, 1):
    y = side * BLOCK_Y
    frame += [kit.box('Stack bed beam', (X_S - .01, y, (.05 + BED_TOP) / 2), (.62, .11, BED_TOP - .05), M['paint_dark'], bevel=.006),
              kit.box('Stack crosshead', (X_S, y, CROSSHEAD + .04), (.50, .10, .08), M['paint_mid'], bevel=.008, segments=2),
              kit.box('Middle roll bracket', (X_S - (HALF_BLOCK + .165) / 2, y, Z_M), (.165 - HALF_BLOCK + .004, .07, .13), M['paint_mid'], bevel=.004),
              kit.torus('Lifting eye', (X_S - .16, y, CROSSHEAD + .105), .024, .007, 'Y', M['steel'])]
    frame += [kit.leveling_mount('Stack mount', (X_S + dx, y, 0), M, r=.045) for dx in (-.27, .22)]
    for d in (-1, 1):
        post = column('Stack column', X_S + d * POST_X, y, BED_TOP, CROSSHEAD, M['paint_mid'])
        if d < 0:                                   # the wedge spindle of the bottom gap adjuster passes through this column
            kit.subtract(post[0], [kit.cylinder('Spindle bore', (X_S - POST_X, y, (Z_B + Z_M) / 2), .013, .2, 'X', M['steel_dark'], segments=20)])
            post.append(kit.ring('Spindle bushing', X_S - POST_X - .052, X_S - POST_X - .038, .0125, .024, (y, (Z_B + Z_M) / 2), M['brass'], segments=20))
        frame += post
        inner = X_S + d * (POST_X - .04)
        frame.append(kit.plate('Crosshead gusset', [(inner, y, CROSSHEAD), (inner - d * .09, y, CROSSHEAD), (inner, y, CROSSHEAD - .09)], .012, M['paint_mid']))
        guides = [Z_T + .02] if d < 0 else [Z_T + .02, Z_B - .005]
        frame += [kit.box('Linear guide', (inner - d * .0075, y, z), (.015, .026, .25), M['steel'], bevel=.002) for z in guides]
for dx, z in ((-POST_X, CROSSHEAD + .04), (POST_X, CROSSHEAD + .04), (POST_X, .10)):
    frame.append(kit.box('Stack cross tie', (X_S + dx, 0, z), (.07, 2 * BLOCK_Y - .09, .07), M['paint_mid'] if z > 1 else M['paint_dark'], bevel=.006))
front = -BLOCK_Y - .04                              # front face of the operator-side columns
frame += [kit.decal('plate_line', (X_S - .06, -BLOCK_Y - .05, CROSSHEAD + .04), .11), kit.decal('crush', (X_S + .12, -BLOCK_Y - .05, CROSSHEAD + .04), .12),
          kit.cylinder('Gap pressure gauge', (X_S - POST_X, front - .008, CROSSHEAD - .10), .034, .018, 'Y', M['black'], segments=26),
          kit.decal('gauge_bar', (X_S - POST_X, front - .0175, CROSSHEAD - .10), .060)]
frame += kit.button_box('Stack control box', X_S + POST_X + .085, front, 1.12, M)
frame += [kit.box('Stack control bracket', (X_S + POST_X + .05, front + .05, 1.12), (.03, .05, .10), M['paint_dark'], bevel=.003),
          kit.cable('Stack control cable', [(X_S + POST_X + .085, front + .04, 1.02), (X_S + POST_X + .08, front + .05, .90), (X_S + POST_X + .048, front + .05, .75),
                                            (X_S + POST_X + .048, front + .05, .20)], M['rubber'], .008)]

top_roll = kit.roll('TopRoll', X_S, Z_T, R, FACE, M, 'roll', 1, FRAMES, -1, joint=False)   # bottom surface moves +X at the first nip
kit.roll('MiddleRoll', X_S, Z_M, R, FACE, M, 'roll', 1, FRAMES, 1, joint=False)     # the web wraps its +X side, moving down
bottom_roll = kit.roll('BottomRoll', X_S, Z_B, R, FACE, M, 'roll', 1, FRAMES, -1, joint=False)   # the web wraps its -X side
# Drive side of each roll: a hollow-shaft gear unit with its motor and torque arm, then the rotary union. The hoses fan out,
# the higher roll the wider, and drop onto a common water header. They ride the carriages of the top and bottom rolls, so
# each ends in a sleeve that slides over a fixed nipple on the header (30 mm and 10 mm strokes).
Y_UNIT, Y_DROP, HOSE_END = FACE / 2 + .175, FACE / 2 + .42, .42
header = []
for name, z, reach, arms in (('TopRoll', Z_T, .36, (-1, 1)), ('MiddleRoll', Z_M, .24, ()), ('BottomRoll', Z_B, .12, (1,))):
    drive = [kit.cylinder(name + ' drive shaft', (X_S, Y_UNIT, z), .030, .13, 'Y', M['steel'], segments=24),
             kit.box(name + ' gear unit', (X_S, Y_UNIT, z), (.15, .09, .15), M['paint_accent'], bevel=.016, segments=2),
             kit.motor(name + ' motor', (X_S + .19, Y_UNIT, z), .048, .19, -1, M),
             kit.box(name + ' torque arm', (X_S - .135, Y_UNIT - .037, z), (.17, .012, .03), M['steel_dark'], bevel=.002),
             kit.cylinder(name + ' torque bushing', (X_S - POST_X, Y_UNIT - .044, z), .020, .034, 'Y', M['rubber'], segments=16),
             kit.cylinder(name + ' rotary union', (X_S, Y_UNIT + .090, z), .027, .075, 'Y', M['brass'], segments=24),
             kit.cylinder(name + ' union head', (X_S, Y_UNIT + .105, z), .013, .08, 'X', M['brass'], segments=14)]
    for d in arms:                                  # carriage arm and guide shoe, 1.5 mm off the linear guide
        for y in (-BLOCK_Y, BLOCK_Y):
            drive += [kit.box(name + ' guide arm', (X_S + d * .113, y, z), (.058, .060, .070), M['cast'], bevel=.004),
                      kit.box(name + ' guide shoe', (X_S + d * .1415, y, z), (.014, .052, .110), M['steel_dark'], bevel=.003)]
    for d, tag, key in ((-1, 'supply', 'hose_blue'), (1, 'return', 'hose_red')):
        x = X_S + d * reach
        drive.append(kit.tube_path(name + ' ' + tag, [(X_S + d * .036, Y_UNIT + .105, z), (X_S + d * .08, Y_UNIT + .13, z + .004),
                                                      (X_S + d * reach * .8, Y_DROP - .02, z - .05), (x, Y_DROP, z - .15), (x, Y_DROP, HOSE_END)], .012, M[key]))
        sleeve = kit.ring(name + ' hose sleeve', -.060, .025, .0135, .019, mat=M['steel'], segments=20)
        sleeve.rotation_euler.y, sleeve.location = -math.pi / 2, (x, Y_DROP, HOSE_END)
        drive.append(sleeve)
        z_pipe = .16 if d < 0 else .23
        header.append(kit.cylinder(name + ' header nipple', (x, Y_DROP, (z_pipe + HOSE_END - .014) / 2), .011, HOSE_END - .014 - z_pipe, 'Z', M['steel'], segments=14))
        header += kit.ball_valve(name + ' header valve', (x, Y_DROP, .305), .010, 'Z', M)
    kit.join([bpy.data.objects[name + ' stand'], *drive], name + ' stand')
X_END = X_S + .62                                   # connection end of the header, toward the temperature-control unit
unit, cold, warm = kit.water_unit('Roll water unit', X_S + 1.05, 1.20, M)
header += [kit.between('Supply header', (X_S - .42, Y_DROP, .16), (X_END, Y_DROP, .16), .020, M['hose_blue'], segments=18),
           kit.between('Return header', (X_S + .06, Y_DROP, .23), (X_END, Y_DROP, .23), .020, M['hose_red'], segments=18),
           kit.tube_path('Supply hose', [cold, cold + Vector((0, -.05, .12)), (cold.x - .06, .92, .87), (X_END + .16, .80, .40), (X_END + .08, Y_DROP + .01, .17),
                                         (X_END, Y_DROP, .16)], .016, M['hose_blue']),
           kit.tube_path('Return hose', [warm, warm + Vector((0, -.06, .15)), (warm.x - .06, .90, .90), (X_END + .34, .82, .40), (X_END + .12, Y_DROP + .02, .24),
                                         (X_END, Y_DROP, .23)], .016, M['hose_red'])]
for x in (X_S - .30, X_S + .50):
    header += [kit.box('Header post', (x, Y_DROP + .045, .14), (.04, .04, .28), M['paint_dark'], bevel=.003),
               kit.box('Header post foot', (x, Y_DROP + .045, .006), (.14, .12, .012), M['paint_dark'], bevel=.002),
               kit.box('Header clamp', (x, Y_DROP + .012, .195), (.03, .05, .12), M['steel'], bevel=.003)]
kit.join(header, 'RollWaterHeader')

# Gap actuator: the top roll, its bearing blocks and rotary union ride a carriage that two hydraulic cylinders, hanging
# from a crosshead over the stack, lower onto the sheet. For threading the gap stands 30 mm open.
bpy.context.view_layer.update()
nip = kit.carrier('TopRollCarriage')
kit.mount([top_roll, bpy.data.objects['TopRoll stand']], nip)
BLOCK_TOP = Z_T + HALF_BLOCK
for y in (-BLOCK_Y, BLOCK_Y):
    kit.linked_cylinder('Top roll gap cylinder', (X_S, y, CROSSHEAD), (X_S, y, Z_T + .25), (X_S, y, BLOCK_TOP), .035, .016, M, nip, inset=.05)
OPEN = .03
kit.actuate(nip, FRAMES, (0, 0, OPEN))

# Bottom gap adjusters (both sides): the bottom roll, its bearing blocks and rotary union ride a second carriage. A vertical
# hydraulic cylinder on a pedestal pushes each bearing block up against a wedge stop under the middle roll's block; a
# spindle with a handwheel moves the wedge and so sets the middle-bottom gap. For threading the bottom roll stands 10 mm
# low (11 mm gap); the step raises it to the 1 mm model gap (the lip-gap example; a real gap is set while watching the
# gauge and is not the product thickness). Teaching values (grade C), not an OEM drawing.
gap = kit.carrier('BottomRollCarriage', group='gap')
kit.mount([bottom_roll, bpy.data.objects['BottomRoll stand']], gap)
GAP_OPEN = .010
GAP_MM = round((Z_M - Z_B - 2 * R) * 1000, 3)                 # middle-bottom gap with the carriage closed
WEDGE_LO, WEDGE_HI = Z_B + HALF_BLOCK + .0003, Z_M - HALF_BLOCK - .0003
Z_WEDGE = (WEDGE_LO + WEDGE_HI) / 2
adjusters = []
for y in (-BLOCK_Y, BLOCK_Y):
    wedge = kit.box('Bottom gap wedge', (X_S + .02, y, Z_WEDGE), (.10, .05, WEDGE_HI - WEDGE_LO), M['steel_dark'], bevel=.003)
    kit.subtract(wedge, [kit.box('Grease nipple slot', (X_S, y, WEDGE_LO), (.016, .06, .016), M['steel_dark'], bevel=0)])
    kit.linked_cylinder('Bottom gap cylinder', (X_S, y, .16), (X_S, y, .40), (X_S, y, Z_B - HALF_BLOCK), .035, .016, M, gap, inset=.05)
    wheel = X_S - .285
    adjusters += [wedge, kit.box('Bottom gap cylinder flange', (X_S, y, BED_TOP + .010), (.13, .10, .020), M['steel_dark'], bevel=.004),
                  kit.cylinder('Bottom gap spindle', (X_S - .16, y, Z_WEDGE), .008, .27, 'X', M['steel'], segments=12),
                  kit.box('Bottom gap spindle nut', (X_S - .10, y, Z_WEDGE), (.04, .03, .03), M['steel_dark'], bevel=.003),
                  kit.box('Bottom gap scale', (X_S - .10, y, Z_WEDGE + .016), (.05, .02, .002), M['warning'], bevel=0),
                  kit.torus('Bottom gap handwheel', (wheel, y, Z_WEDGE), .055, .007, 'X', M['black'], segments=24),
                  kit.cylinder('Bottom gap handwheel hub', (wheel, y, Z_WEDGE), .016, .030, 'X', M['steel_dark'], segments=16),
                  kit.cylinder('Bottom gap handwheel grip', (wheel - .024, y, Z_WEDGE + .050), .007, .045, 'X', M['black'], segments=12),
                  kit.box('Bottom gap handwheel spoke', (wheel, y, Z_WEDGE), (.008, .108, .010), M['black'], bevel=0),
                  kit.box('Bottom gap handwheel spoke', (wheel, y, Z_WEDGE), (.008, .010, .108), M['black'], bevel=0)]
kit.join(adjusters, 'BottomGapAdjusters')
kit.actuate(gap, FRAMES, (0, 0, -GAP_OPEN))

# Hydraulics: a valve block on the upstream tie feeds the top cylinders; the lines of the bottom cylinders run down the
# downstream columns to the bed. Cylinder ports face -X-Y on the hanging cylinders and +X+Y on the standing ones.
valve_y, valve_z = .12, CROSSHEAD + .105
frame += [kit.box('Gap valve block', (X_S - POST_X, valve_y, valve_z), (.09, .24, .06), M['steel'], bevel=.004),
          kit.box('Gap valve cable box', (X_S - POST_X, valve_y + .17, valve_z + .01), (.08, .07, .08), M['paint_mid'], bevel=.005)]
for k in range(2):
    frame += [kit.box('Gap valve', (X_S - POST_X, valve_y - .06 + .12 * k, valve_z + .055), (.05, .07, .05), M['steel_dark'], bevel=.004),
              *[kit.cylinder('Gap valve solenoid', (X_S - POST_X + d * .055, valve_y - .06 + .12 * k, valve_z + .055), .020, .06, 'X', M['black'], segments=18)
                for d in (-1, 1)]]
PORT = .035 * 1.25 / math.sqrt(2)
for side in (-1, 1):
    y = side * BLOCK_Y
    for k, z in enumerate((Z_T + .378, Z_T + .282)):
        lane = X_S - POST_X + .05 + .016 * k
        frame.append(kit.cable('Top gap hydraulic line', [(X_S - PORT, y - PORT, z), (X_S - .075, y - .055, z + .01), (lane + .01, y - side * .065, CROSSHEAD - .02),
                                                          (lane, y - side * .10, CROSSHEAD + .085), (lane, valve_y + (.04 * k + .03) * side, valve_z)], M['rubber'], .006))
        low = .208 if k else .352
        frame.append(kit.cable('Bottom gap hydraulic line', [(X_S + PORT, y + PORT, low), (X_S + .08, y + .040, low + .01), (X_S + .145, y + .03 - .02 * k, low - .03),
                                                             (X_S + .150, y + .03 - .02 * k, BED_TOP + .16 - .05 * k), (X_S + .145, y + .03 - .02 * k, BED_TOP - .01)], M['rubber'], .006))
kit.join(frame, 'StackFrame')
# Hinged polycarbonate guard over the in-running nips. Its rails lie above the top roll and below the web exit.
kit.guard_panel('Stack nip guard', X_S - .20, X_S + .20, .40, 1.335, -.462, M, handle=True)
kit.join([kit.box('Guard hinge bracket', (X_S + d * .18, (front - .447) / 2, z), (.03, front + .447, .05), M['steel_dark'], bevel=.002)
          for d in (-1, 1) for z in (.55, 1.22)], 'StackGuardBrackets')

# Roller table: rolls in small flange bearings on a welded stand
for k, x in enumerate(TABLE):
    kit.roll('TableRoll%02d' % k, x, Z_SHEET - T / 2 - TABLE_D / 2000, TABLE_D / 2000, .56, M, 'roll', turns_of(TABLE_D), FRAMES, 1,
             mat=M['steel'], marks=0, joint=False, block=.06)
table = kit.stand('Roller table stand', TABLE[0] - .065, TABLE[-1] + .06, -.35, .35, Z_SHEET - T / 2 - TABLE_D / 2000 - .03, M, bays=2, post=.05, tie=.12, front_tie=True)

# Edge trim and haul-off share one stand. Trim: circular shear knives on a cross beam against counter knives on a shaft
# below the sheet; the strips go into suction hoods and through a pipe to the cyclone behind the line.
Z_HAUL, HAUL_R = Z_SHEET - T / 2 - HAUL_D / 2000, HAUL_D / 2000
HAUL_BLOCK = kit.bearing_block(HAUL_R) / 2
DECK, BEAM = Z_HAUL - HAUL_BLOCK, Z_SHEET + .20
trim = kit.stand('Haul-off stand', X_TRIM - .06, X_HAUL + .10, -.35, .35, DECK, M, post=.05, tie=.10, front_tie=True)
trim += [kit.box('Trim beam', (X_TRIM, 0, BEAM), (.05, .76, .05), M['paint'], bevel=.004),
         kit.cylinder('Trim counter shaft', (X_TRIM, 0, Z_SHEET - .032), .010, .70, 'Y', M['steel'], segments=16)]
for side in (-1, 1):
    y = side * TRIMMED / 2
    trim += [kit.box('Trim beam post', (X_TRIM, side * .355, (DECK + BEAM - .025) / 2), (.045, .040, BEAM - .025 - DECK), M['paint'], bevel=.003),
             kit.box('Trim beam foot', (X_TRIM, side * .355, DECK + .005), (.10, .06, .010), M['paint'], bevel=.002),
             kit.box('Trim knife clamp', (X_TRIM, y, BEAM), (.075, .050, .072), M['steel_dark'], bevel=.004),
             kit.cylinder('Trim knife knob', (X_TRIM, y, BEAM + .050), .016, .030, 'Z', M['black'], segments=16),
             kit.box('Trim knife holder', (X_TRIM, y + side * .016, Z_SHEET + .095), (.032, .016, .16), M['steel_dark'], bevel=.003),
             kit.cylinder('Trim knife axle', (X_TRIM, y + side * .010, Z_SHEET + .02), .009, .034, 'Y', M['steel'], segments=14),
             kit.cylinder('Trim knife', (X_TRIM, y, Z_SHEET + .02), .03, .002, 'Y', M['chrome']),
             kit.cylinder('Trim counter knife', (X_TRIM, y - side * .0025, Z_SHEET - .032), .030, .003, 'Y', M['chrome'])]
    guard = kit.ring('Trim knife guard', -.008, .008, .033, .037, mat=M['warning'], segments=28, arc=(.15, math.pi - .15))
    guard.rotation_euler.z, guard.location = math.pi / 2, (X_TRIM, y, Z_SHEET + .02)
    hood_x, hood_y = X_TRIM + .1425, side * .2515
    trim += [guard, kit.span_box('Trim suction hood', (X_TRIM + .10, min(side * .2275, side * .2755), .43), (X_TRIM + .185, max(side * .2275, side * .2755), .515), M['stainless'], bevel=.004),
             kit.box('Trim suction mouth', (X_TRIM + .0998, hood_y, .468), (.001, .036, .066), M['black'], bevel=0),
             kit.cylinder('Trim suction cone', (hood_x, hood_y, .405), .026, .05, 'Z', M['stainless'], segments=20, radius2=.032)]
hood_x = X_TRIM + .1425
trim += kit.pipe_run('Trim suction pipe', [(hood_x, -.2515, .40), (hood_x, -.2515, .165), (hood_x, .57, .165), (hood_x, .57, 1.06), (hood_x, .72, 1.06)], .025, M['stainless'], M, clamps=1)
trim += kit.pipe_run('Trim suction pipe', [(hood_x, .2515, .40), (hood_x, .2515, .165)], .025, M['stainless'], M)

# Haul-off: the upper roll is pressed down by a cylinder on each side; the lower roll carries the gear motor.
kit.roll('HaulRollLower', X_HAUL, Z_HAUL, HAUL_R, .56, M, 'roll', turns_of(HAUL_D), FRAMES, 1, mat=M['steel'], marks=0, joint=False)
kit.roll('HaulRollUpper', X_HAUL, Z_SHEET + T / 2 + HAUL_R, HAUL_R, .56, M, 'roll', turns_of(HAUL_D), FRAMES, -1, mat=M['rubber'], marks=0, joint=False)
Z_CAP = Z_SHEET + T / 2 + HAUL_R + HAUL_BLOCK + .09
for side in (-1, 1):
    y = side * .35
    trim += [kit.box('Haul-off slide post', (X_HAUL + d * (HAUL_BLOCK + .012), y, (DECK + Z_CAP) / 2), (.020, .06, Z_CAP - DECK), M['paint'], bevel=.003) for d in (-1, 1)]
    trim += [kit.box('Haul-off cap', (X_HAUL, y, Z_CAP + .010), (.18, .08, .020), M['paint'], bevel=.004),
             kit.cylinder('Haul-off pressure cylinder', (X_HAUL, y, Z_CAP + .085), .026, .10, 'Z', M['paint_accent'], segments=24),
             kit.box('Haul-off cylinder head', (X_HAUL, y, Z_CAP + .028), (.064, .064, .016), M['steel_dark'], bevel=.003),
             kit.box('Haul-off cylinder cap', (X_HAUL, y, Z_CAP + .142), (.064, .064, .016), M['steel_dark'], bevel=.003),
             kit.cylinder('Haul-off cylinder rod', (X_HAUL, y, Z_CAP - .043), .009, .09, 'Z', M['chrome'], segments=14)]
    trim += [kit.cylinder('Haul-off port', (X_HAUL - .034, y, z), .006, .018, 'X', M['brass'], segments=10) for z in (Z_CAP + .05, Z_CAP + .12)]
    trim.append(kit.cable('Haul-off air line', [(X_HAUL - .043, y, Z_CAP + .12), (X_HAUL - .10, y, Z_CAP + .11), (X_HAUL - .10, .43, Z_CAP - .02), (X_HAUL - .06, .46, .60), (X_HAUL + .10, .39, DECK)],
                          M['rubber'], .005))
trim += [kit.box('Haul-off gear unit', (X_HAUL, .452, Z_HAUL), (.12, .09, .12), M['paint_accent'], bevel=.014, segments=2),
         kit.motor('Haul-off motor', (X_HAUL + .17, .452, Z_HAUL), .045, .18, -1, M),
         kit.box('Haul-off motor bracket', (X_HAUL + .03, .40, DECK - .02), (.08, .07, .03), M['paint_dark'], bevel=.003),
         kit.box('Haul-off sign', (X_HAUL, -.394, Z_CAP + .010), (.135, .004, .068), M['paint'], bevel=0), kit.decal('rollers', (X_HAUL, -.396, Z_CAP + .010), .125)]
kit.join(table + trim, 'RollerTableAndTrim')

# Trim cyclone with its fan over a collecting drum
cx, cy = hood_x, .82
cyclone = kit.stand('Trim cyclone stand', cx - .21, cx + .21, cy - .21, cy + .21, .90, M, post=.035, tie=.16)
cyclone += [kit.box('Trim cyclone plate', (cx, cy, .906), (.455, .455, .012), M['paint_dark'], bevel=.002),
            kit.cylinder('Trim cyclone cone', (cx, cy, .79), .045, .24, 'Z', M['stainless'], segments=32, radius2=.12),
            kit.cylinder('Trim cyclone body', (cx, cy, 1.03), .12, .24, 'Z', M['stainless'], segments=32),
            kit.cylinder('Trim cyclone lid', (cx, cy, 1.156), .13, .012, 'Z', M['steel'], segments=32),
            kit.cylinder('Trim cyclone outlet', (cx, cy, 1.21), .04, .10, 'Z', M['stainless'], segments=20),
            kit.cylinder('Trim drum neck', (cx, cy, .62), .045, .10, 'Z', M['rubber'], segments=20),
            kit.cylinder('Trim drum lid', (cx, cy, .565), .175, .014, 'Z', M['steel'], segments=32),
            kit.cylinder('Trim drum', (cx, cy, .285), .165, .55, 'Z', M['paint_mid'], segments=32),
            *kit.radial_blower('Trim fan', cx, cy, 1.33, M, r=.085)]
cyclone += [kit.cylinder('Trim drum hoop', (cx, cy, z), .170, .012, 'Z', M['steel'], segments=32) for z in (.20, .38)]
kit.join(cyclone, 'TrimCyclone')

winder = kit.roll('Winder', X_WIND, Z_SHEET - T / 2 - WR, WR, TRIMMED + .02, M, 'winder', 1, FRAMES, 1, mat=M['sheet'], marks=3, joint=False)
core = [kit.cylinder('Winder core', (0, 0, 0), CORE_D / 2000, TRIMMED + .14, 'X', M['core'], segments=32)]
kit.join(core, 'Winder_core').parent = winder
# Winder frame: a gusseted pedestal under each bearing on a welded base; the spindle is belt-driven from the rear.
Z_WIND, WIND_Y = Z_SHEET - T / 2 - WR, (TRIMMED + .02) / 2 + .07
seat, x_motor = Z_WIND - kit.bearing_block(WR) / 2, X_WIND + .31
stand = [kit.box('Winder cross beam', (X_WIND + dx, 0, .085), (.06, 2 * WIND_Y - .07, .06), M['paint_dark'], bevel=.004) for dx in (-.20, .20)]
for side in (-1, 1):
    y, x_end = side * WIND_Y, X_WIND + (.42 if side > 0 else .30)
    stand += [kit.span_box('Winder base beam', (X_WIND - .27, y - .04, .05), (x_end, y + .04, .12), M['paint_dark'], bevel=.005),
              kit.box('Winder pedestal', (X_WIND, y, (.12 + seat - .016) / 2), (.12, .07, seat - .136), M['paint'], bevel=.005),
              kit.box('Winder bearing seat', (X_WIND, y, seat - .008), (.22, .09, .016), M['paint'], bevel=.003)]
    stand += [kit.plate('Winder gusset', [(X_WIND + d * .06, y, .12), (X_WIND + d * .19, y, .12), (X_WIND + d * .06, y, seat - .016)], .012, M['paint']) for d in (-1, 1)]
    stand += [kit.hexagon('Winder seat bolt', (X_WIND + d * .098, y + e * .028, seat + .006), .018, .012, 'Z', M['steel']) for d in (-1, 1) for e in (-1, 1)]
    stand += [kit.leveling_mount('Winder mount', (x, y, 0), M, r=.04) for x in (X_WIND - .23, x_end - .05)]
stand += [kit.belt_cover('Winder belt cover', (X_WIND, Z_WIND), (x_motor, .20), .085, .060, .365, .055, M['paint_accent']),
          kit.belt_cover('Winder belt cover edge', (X_WIND, Z_WIND), (x_motor, .20), .092, .067, .417, .006, M['paint_accent']),
          *[kit.hexagon('Winder belt cover bolt', (px, .427, pz), .016, .008, 'Y', M['steel'])
            for px, pz in ((X_WIND - .060, Z_WIND), (X_WIND + .03, Z_WIND + .055), (x_motor + .040, .20), (x_motor - .03, .165))],
          kit.box('Winder motor bracket', (x_motor, .43, .125), (.14, .15, .012), M['paint_dark'], bevel=.002), kit.cross_motor('Winder motor', x_motor, .423, .20, .055, .20, M),
          kit.box('Winder control post', (X_WIND + .26, -WIND_Y, .42), (.04, .04, .60), M['paint_dark'], bevel=.003), kit.decal('crush', (X_WIND, -WIND_Y - .035, .185), .105)]
stand += kit.button_box('Winder control box', X_WIND + .26, -WIND_Y - .04, .80, M)
kit.join(stand, 'WinderFrame')

# The web: lip -> first nip -> round the middle roll (+X side) -> second nip -> round the bottom roll (-X side) -> table
path = [lip, Vector((X_S, 0, AX))]
path += kit.arc_xz(X_S, Z_M, R + T / 2, 90, -90, 36)[1:]
path += kit.arc_xz(X_S, Z_B, R + T / 2, 90, 270, 36)[1:]
path += [Vector((X_TRIM, 0, Z_SHEET))]
# The sheet is built in 100 mm segments tagged with their distance from the lip, split at the first nip, so the start-up
# can grow it; the edge-trim strips appear once the sheet passes the knives.
S_NIP = kit.path_length(path[:2])
S_TRIM = kit.path_length(path)
kit.thread_web('SheetWeb', kit.path_slice(path, 0, S_NIP), WIDTH, T * 2, M['sheet'])
kit.thread_web('SheetWebDrawn', kit.path_slice(path, S_NIP, S_TRIM), WIDTH, T * 2, M['sheet'], s_from=S_NIP)
after = [Vector((X_TRIM, 0, Z_SHEET)), Vector((X_WIND, 0, Z_SHEET))] + kit.arc_xz(X_WIND, Z_SHEET - T / 2 - WR, WR + T / 2, 90, 30, 6)[1:]
kit.thread_web('SheetTrimmed', after, TRIMMED, T * 2, M['sheet'], s_from=S_TRIM)
S_END = S_TRIM + kit.path_length(after)
for side in (-1, 1):
    y = side * (TRIMMED / 2 + .0075)
    strip = [Vector((X_TRIM, y, Z_SHEET)), Vector((X_TRIM + .12, y, Z_SHEET - .04)), Vector((X_TRIM + .25, y, .52))]
    trim_strip = kit.web('EdgeTrim', [Vector((p.x, 0, p.z)) for p in strip], .015, T * 2, M['sheet'])
    trim_strip.location.y = y
    trim_strip['thread_at'] = round(S_TRIM + .05, 5)

# Flow markers on the sheet surface at line speed (front edge), feed pellets and melt in the screw channel
marks = [Vector((p.x, -WIDTH / 2 + .02, p.z)) for p in path] + [Vector((X_WIND - .02, -TRIMMED / 2 + .02, Z_SHEET))]
kit.ride('SheetMarker', marks, math.ceil(kit.path_length(marks) / (TRAVEL / 4)), TRAVEL / 4, TRAVEL, M['polymer_marker'], .006, FRAMES)
feed = kit.catmull([(ext['throat_x'], 0, AX + .75), (ext['throat_x'], 0, AX + .35), (ext['throat_x'], 0, AX + .06)], 6)
kit.ride('FeedPellet', feed, 8, kit.path_length(feed) / 8, 2 * kit.path_length(feed), M['pellet'], .005, FRAMES, 'pellet', group='resin')
melt = [Vector((ext['throat_x'], 0, AX + D * .42)), Vector((X_E - .01, 0, AX + D * .42))]
kit.ride('MeltMarker', melt, 12, kit.path_length(melt) / 12, 2 * kit.path_length(melt) / 12, M['polymer_marker'], .006, FRAMES,
         group='resin')

kit.cabinet('Control cabinet', (ext['x_rear'] - .2, .95, 0), (ext['x_rear'] + .7, 1.35, 1.95), M)
kit.stack_light('Stack light', (ext['x_rear'] + .1, 1.15, 1.95), M)
kit.dryer('Resin dryer', ext['throat_x'] + .15, .98, M, ext['hopper_ports'])
X_DROP = X_S + 1.65                                 # water and air take-off beside the temperature-control unit
kit.plant_services('Plant services', ext['x_rear'] - .3, X_WIND + .5, 1.78, M, drops=(X_DROP,))
kit.join([kit.hose('Unit cooling supply', (X_DROP - .13, 1.41, .65), (X_S + 1.325, 1.30, .45), .012, M['hose_blue'], sag=.10),
          kit.hose('Unit cooling return', (X_DROP, 1.41, .65), (X_S + 1.325, 1.20, .35), .012, M['hose_red'], sag=.16)], 'UnitCoolingHoses')
kit.hmi_pedestal('Operator panel', (ext['x_rear'] + .3, -.70, 0), (ext['x_rear'] + .3, -.70, 1.42), M)
kit.bake_linear()

# Start-up: screw and roll turns follow the steady line ratios (10 screw turns per stack-roll turn of 785 mm).
SCREW_PER_M, STACK_PER_M = TURNS['screw'] / TRAVEL, 1000 / (math.pi * STACK_D)
WIND = 2.0                                           # metres of sheet wound during the winding step (compressed growth)
STARTUP, CONTROLS = kit.startup(
    ['예열과 온도 안정화가 끝난 모형입니다. 롤 간격을 조절한 뒤 시트가 세 롤 사이를 S자로 지나 권취기에 도달하는 과정을 따라가세요.',
     'The model starts after warm-up and soaking. Adjust the gaps and follow the S-shaped web path through the three rolls to the winder.'],
    [kit.step('screw', ['압출 시작 · 스크류 회전', 'Start extruding · screw'],
              ['스크류를 돌려 용융 시트를 평다이에서 열린 상단·중단 롤 사이로 보내세요.',
               'Turn the screw to push the melt sheet from the flat die into the open gap between the top and middle rolls.'],
              once=True, spin={'screw': [round(S_NIP * SCREW_PER_M, 4), 0]}, thread=[0, S_NIP]),
     kit.step('nip', ['롤 갭 닫힘 · 유압 실린더', 'Close the roll gap · hydraulic cylinders'],
              ['시트가 롤 사이에 들어왔습니다. 유압 실린더로 상단 롤을 내려 갭을 닫으세요. 롤 갭은 제품 두께와 같지 않으며 실제로는 두께를 보며 '
               '맞춥니다.',
               'The sheet is between the rolls. Lower the top roll with the hydraulic cylinders to close the gap; the roll gap '
               'is not the product thickness and is set while watching the gauge.'],
              needs=['screw'], move='nip'),
     kit.step('gap', ['하단 롤 갭 설정 · 갭 조정기', 'Set the bottom roll gap · gap adjusters'],
              ['상단 갭이 닫혔습니다. 양쪽 갭 조정기의 유압 실린더로 하단 롤을 올려 쐐기 스토퍼에 붙이세요. 중단·하단 롤 갭이 11 mm에서 '
               '모형의 1 mm까지 줄어듭니다. 쐐기 위치는 스핀들 핸들로 정하며, 실제 갭은 제품 두께와 같지 않고 두께를 보며 맞춥니다.',
               'The top gap is closed. Raise the bottom roll with the hydraulic cylinders of both gap adjusters until its bearing '
               'blocks rest on the wedge stops; the middle-bottom gap closes from 11 mm to the model\'s 1 mm. The spindle handwheel '
               'sets the wedge; a real gap is not the product thickness and is set while watching the gauge.'],
              needs=['nip'], move='gap',
              readout={'from': round(GAP_MM + GAP_OPEN * 1000, 3), 'to': GAP_MM, 'unit': 'mm', 'digits': 1}),
     kit.step('roll', ['롤 스택 이송', 'Draw with the roll stack'],
              ['두 갭이 닫혔습니다. 롤 스택을 돌려 시트를 S자로 감아 롤러 테이블, 트림, 인취를 거쳐 권취기까지 보내세요. 이송이 시작되면 '
               '갭을 열 수 없습니다.',
               'Both gaps are closed. Run the stack to draw the sheet through its S-wrap over the roller table, trim and haul-off '
               'to the winder; the gaps stay closed once drawing starts.'],
              needs=['gap'], locks=['nip', 'gap'], once=True, thread=[S_NIP, S_END],
              spin={'roll': [round((S_END - S_NIP) * STACK_PER_M, 4), 0], 'screw': [round((S_END - S_NIP) * SCREW_PER_M, 4), 0]}),
     kit.step('winder', ['권취 시작', 'Start winding'],
              ['시트가 권취 코어에 닿았습니다. 권취기를 돌려 감으세요. 모형은 76 mm 코어에서 250 mm 권취 롤까지를 압축해 보여줍니다.',
               'The sheet has reached the winder core. Turn the winder to wind it; the model compresses the growth from the '
               '76 mm core to a 250 mm roll.'],
              needs=['roll'], once=True,
              spin={'winder': [round(WIND * 1000 / (math.pi * (CORE_D + WOUND_D) / 2), 4), 0], 'roll': [round(WIND * STACK_PER_M, 4), 0],
                    'screw': [round(WIND * SCREW_PER_M, 4), 0]},
              wind={'node': 'Winder_body', 'core': round(CORE_D / WOUND_D, 4)})],
    ['기동 완료 · "자동 공정으로 돌아가기"를 누른 뒤 "재생"을 누르면 정상 운전(3 m/min)을 재생합니다.',
     'Start-up complete. Choose "Return to cycle" then "Play" to see steady running at 3 m/min.'],
    LOOP, pinned={'nip': 1, 'gap': 1})
X_LAST = X_WIND + .42                               # rear end of the winder base
centre = [(ext['x_rear'] + X_LAST) / 2, .85, 0]
META = {
    'id': 'sheet', 'duration': LOOP, 'frames': [0, FRAMES],
    'poster': 'assets/equipment/sheet-motion-poster.png', 'model': 'assets/equipment/sheet-motion.glb',
    'center': centre, 'span': [X_LAST - ext['x_rear'] + .5, 2.4], 'zoom': [.7, 12],
    'controls': CONTROLS, 'startup': STARTUP,
    # The stack close-up looks almost square-on so the S-wrap reads in one plane.
    'views': [{'key': 'all', 'label': ['전체 라인', 'Whole line'], 'center': centre, 'zoom': 1},
              kit.camera_view('screw', ['스크류·배럴 단면', 'Screw & barrel cutaway'], (-.7, 0, AX), (1.2, -6.0, 5.2), 3.4),
              kit.camera_view('stack', ['평다이·3롤 스택', 'Flat die & 3-roll stack'], (X_S + .02, 0, .86), (4.4, -6.6, 2.1), 3.3),
              kit.camera_view('finish', ['트림·인취·권취', 'Trim, haul-off & winder'], (X_HAUL, 0, .55), (1.5, -6.0, 2.5), 3)],
    'heat': {'input': 'process', 'reference': 'process',
             'title': ['배럴·다이 존 온도 (입력한 설정값)', 'Barrel and die zone temperatures (entered set points)'],
             'note': kit.PROCESS_HEAT_NOTE, 'scale_labels': {'melt': ['배럴·다이', 'Barrel & die'], 'tool': ['칠 롤', 'Chill rolls']},
             'zones': kit.extruder_heat(ext, ['zone1', 'zone2', 'zone3', 'zone4', 'zone5'])
             + [kit.heat_box('die', 'die', ['평다이', 'Flat die'], (X_DIE - .003, -.262, AX - .066), (X_DIE + .163, .262, AX + .066), half=False),
                kit.heat_roll_ends('chill_top', 'chillTop', ['상단 롤', 'Top roll'], X_S, Z_T, R + .004, FACE),
                kit.heat_roll_ends('chill_mid', 'chillMid', ['중단 롤', 'Middle roll'], X_S, Z_M, R + .004, FACE),
                kit.heat_roll_ends('chill_bot', 'chillBot', ['하단 롤', 'Bottom roll'], X_S, Z_B, R + .004, FACE)]},
    'stages': [['공급·용융', 'Feed & melt'], ['평다이·롤 접촉', 'Flat die & roll contact'], ['냉각·인취', 'Cool & haul off'],
               ['트림·권취', 'Trim & wind']],
    'turns': TURNS,
    'study': {'rpm': round(RPM['screw'], 1), 'speed': LINE_SPEED, 'diameter': STACK_D},
    'teaching': {'time_scale': 1, 'line_speed_m_min': LINE_SPEED, 'rpm': {key: round(value, 3) for key, value in RPM.items()},
                 'roll_mm': {'stack': STACK_D, 'table': TABLE_D, 'haul': HAUL_D, 'winder_now': WOUND_D, 'core': CORE_D},
                 'bottom_gap_mm': {'open': round(GAP_MM + GAP_OPEN * 1000, 3), 'set': GAP_MM},
                 'loop_note': 'Real time: the 250 mm stack rolls turn once per loop; every roll keeps the same surface speed.'},
    'spec': {'basis': 'Pack B grade C teaching values; brand-neutral; not an OEM drawing or PHA setting',
             'screw_d_mm': 45, 'l_d': 30, 'flat_die_mm': '500 x 160 x 120', 'lip_gap_mm': 1.0, 'stack': '3 x 250 mm, face 600 mm',
             'web_path': 'S-wrap: top-middle nip, middle roll, middle-bottom nip, bottom roll', 'roller_table': '2000 mm, 80 mm rolls at 200 mm',
             'trim_mm_each_side': 15, 'gap_threading_mm': OPEN * 1000, 'gap_cylinders': 2,
             'bottom_gap_adjusters': {'per_side': 'vertical hydraulic cylinder under the bottom roll bearing block, wedge stop under the '
                                                  'middle roll block, wedge spindle with handwheel and scale',
                                      'threading_open_mm': GAP_OPEN * 1000, 'set_gap_mm': GAP_MM,
                                      'note': 'model gap = lip-gap example; a real gap is set on the gauge and is not the product thickness',
                                      'grade': 'C teaching values; not an OEM drawing'},
             'haul_off_mm': HAUL_D, 'winder_core_mm': CORE_D, 'winder_max_mm': 500,
             'sources': 'output/research/pha-equipment-realism-20261017/pack-b-answer-notes.md'},
}

kit.floor('Floor', ext['x_rear'] - .3, X_WIND + .5, -.9, 1.45, M)
kit.publish(OUT, META, round(FRAMES * .4), 'stack', 'Teaching rig; Pack B teaching dimensions, no OEM drawing, roll temperature or gap setting.', [nip, gap])
lines.write_manifest()
print('SHEET_EXPORT_OK', flush=True)
