"""Real-scale cast-film line (brand-neutral teaching model).

blender -b --factory-startup --python scripts/create_castfilm_motion.py

Pack B cast-film base (grade C teaching values; output/research/pha-equipment-realism-20261017/pack-b-answer-notes.md):
- D45 30D extruder on a raised frame feeds a 500 mm flat die that points down;
- the melt curtain falls freely through an 80 mm air gap onto a 400 mm chill roll with a 600 mm face and is
  pinned by a 550 mm air knife;
- the film wraps the chill roll for 180 deg and transfers to a 200 mm second roll, then a 200 mm downstream roll;
- a traversing O-frame thickness gauge (700 mm) and edge trim follow, then a dancer and a two-spindle turret winder on
  76 mm cores (shown at 200 mm; the rpm falls as the roll grows to 500 mm).
The rolls sit on a welded frame whose upstream columns also carry the die gantry; hollow-shaft gear units, rotary unions and
the water header stand on the drive side, so the operator side stays open.
For the start-up sequence the air knife and its hose ride a slide that two pneumatic cylinders push radially in to the
chill roll (50 mm back for threading); the film is built in segments tagged with their distance from the lip, and the
wound roll grows from its core while winding starts. The dancer roll hangs in a film loop on a 240 mm pivot arm: threaded
slack it rests on its stops, and taking up the tension lifts it 6 deg (25 mm) to its working position while the loop
follows it (shape key). The turret then indexes 180 deg to change the full roll for an empty core without stopping the line
(cut and transfer not modelled). Dancer and turret sizes are teaching values (grade C), not an OEM drawing.
The model runs in real time at a 10 m/min line speed. The 400 mm chill roll turns once per loop and the 200 mm
rolls twice; every roll keeps the same surface speed, n = 1000 v / (pi d).
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import pha_blender_kit as kit  # noqa: E402
import create_line_models as lines  # noqa: E402

OUT = ROOT / 'assets/equipment'
TAU = math.tau
FPS = 24
LINE_SPEED = 10.0                                  # m/min
V = LINE_SPEED / 60
CHILL_D, SECOND_D, THIRD_D, GUIDE_D, WOUND_D, CORE_D = 400.0, 200.0, 200.0, 100.0, 200.0, 76.0
FRAMES = round(math.pi * CHILL_D / 1000 / V * FPS)
LOOP = FRAMES / FPS                                # one chill-roll turn
TRAVEL = V * LOOP
turns_of = lambda d_mm: TRAVEL / (math.pi * d_mm / 1000)
TURNS = {'roll': 1, 'winder': 2, 'screw': 8}
for _d in (CHILL_D, SECOND_D, GUIDE_D, WOUND_D):
    assert abs(turns_of(_d) - round(turns_of(_d))) < .003, _d
RPM = {'chill': 1000 * LINE_SPEED / (math.pi * CHILL_D), 'second': 1000 * LINE_SPEED / (math.pi * SECOND_D),
       'winder_at_76': 1000 * LINE_SPEED / (math.pi * CORE_D), 'winder_at_200': 1000 * LINE_SPEED / (math.pi * WOUND_D),
       'winder_at_500': 1000 * LINE_SPEED / (math.pi * 500), 'screw': TURNS['screw'] / LOOP * 60}

D, AX = .045, 1.55                                 # raised extruder: the die points down onto the chill roll
T = .0008                                          # drawn film thickness (exaggerated for visibility)
WIDTH, TRIMMED, FACE = .48, .44, .60
R1, R2, R3, RG, RW = CHILL_D / 2000, SECOND_D / 2000, THIRD_D / 2000, GUIDE_D / 2000, WOUND_D / 2000
X_C = .55                                          # chill roll axis
LAND = 100                                         # landing angle on the chill roll (deg from +X): just past top-dead-centre
AIR_GAP = .08
DIE_H = .16 + .024                                 # flat die inlet face to lip exit
Z_LIP = AX - .09 - DIE_H                           # the melt pipe drops 90 mm into the die inlet
X_LIP = X_C + R1 * math.cos(math.radians(LAND))    # the curtain falls vertically onto the landing line
Z_C = Z_LIP - AIR_GAP - R1 * math.sin(math.radians(LAND))
Z_2 = Z_C - R1 - R2 - T                            # second roll below the chill roll (transfer nip)
Z_EXIT = Z_2 - R2 - T / 2
X_3 = X_C + .55
X_GAUGE, X_TRIM = X_C + 1.15, X_C + 1.65
X_DANCER, X_WIND = X_C + 2.05, X_C + 2.55

kit.reset_scene('PHA cast film line')
sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 0, FRAMES
M = kit.palette()
M['film'] = kit.material('Polymer / film (translucent)', '#3E8C5A', 0, .2, alpha=.55)
M['core'] = kit.material('Paper / winder core', '#B89A6A', 0, .85)


# Local parts: sheet-metal and drive details that this line repeats
def column(name, x, y, z0, z1, width, mat, rib=.12):
    """Box column, ``width`` along the line, on a bolted foot flange with two gussets of height ``rib`` along the bed."""
    parts = [kit.box(name, (x, y, (z0 + z1) / 2), (width, .08, z1 - z0), mat, bevel=.006, segments=2),
             kit.box(name + ' flange', (x, y, z0 + .009), (width + .09, .10, .018), mat, bevel=.003)]
    for d in (-1, 1):
        face = x + d * width / 2
        parts.append(kit.plate(name + ' gusset', [(face, y, z0 + .018), (face + d * .04, y, z0 + .018), (face, y, z0 + rib)], .010, mat))
        parts += [kit.hexagon(name + ' anchor', (face + d * .026, y + e * .032, z0 + .024), .020, .012, 'Z', M['steel']) for e in (-1, 1)]
    return parts


ext = kit.single_screw_extruder('Extruder', D, 30, -.35, AX, M, FRAMES, TURNS['screw'], zones=3)   # schema zone1-zone3
x_lip = X_LIP
feed = [kit.cylinder('Adapter', (-.28, 0, AX), .055, .135, 'X', M['steel'], segments=40),
        kit.box('Screen changer plate', (-.25, 0, AX), (.035, .30, .13), M['steel_dark'], bevel=.004),
        kit.box('Screen changer block', (-.25, -.20, AX), (.05, .10, .14), M['paint'], bevel=.006),
        kit.cylinder('Screen changer cylinder', (-.25, -.32, AX), .025, .16, 'Y', M['chrome']),
        kit.tube_path('Melt pipe', [(-.20, 0, AX), (x_lip - .12, 0, AX), (x_lip, 0, AX - .02), (x_lip, 0, AX - .09)], .035, M['steel']),
        kit.cylinder('Melt pipe flange', (-.205, 0, AX), .060, .025, 'X', M['steel_dark'], segments=32),
        kit.cylinder('Die inlet flange', (x_lip, 0, AX - .078), .055, .022, 'Z', M['steel_dark'], segments=32),
        kit.cylinder('Melt pressure sensor', (0, 0, AX + .06), .006, .06, 'Z', M['stainless']),
        kit.cylinder('Melt pressure head', (0, 0, AX + .10), .014, .03, 'Z', M['stainless']),
        kit.cable('Melt sensor lead', [(0, 0, AX + .115), (-.01, .02, AX + .17), (-.20, .12, AX + .10), (-.40, .18, AX + .01)], M['cable'], .005)]
for x in (-.12, .11, .35):
    feed.append(kit.heater_band('Melt pipe heater', x, .036, .07, M['heater'], M['ceramic'], (0, AX), lead=(x - .12, .10, AX + .06)))
kit.join(feed, 'AdapterAndMeltPipe')
# Flat die built lips +X at the origin, then turned so the lips point down onto the chill roll.
lip_local = kit.flat_die('Flat die', 0.0, .50, .16, .12, 0.0, M)
die = bpy.data.objects['Flat die']
die.matrix_world = Matrix.Translation((x_lip, 0, AX - .09)) @ Matrix.Rotation(math.radians(90), 4, 'Y')
lip = die.matrix_world @ lip_local
assert abs(lip.z - Z_LIP) < 1e-6 and abs(lip.x - X_LIP) < 1e-6
# The die hangs on two threaded rods from a cross beam of the gantry (see the chill stand), clear above the melt pipe.
Z_GANTRY = AX + .11
hanger = [kit.box('Die beam', (x_lip, 0, Z_GANTRY), (.08, 2 * (FACE / 2 + .07) - .076, .08), M['paint_mid'], bevel=.006)]
for side in (-1, 1):
    y, z_lug = side * .30, AX - .12
    hanger += [kit.box('Die lug', (x_lip, side * .291, z_lug), (.050, .058, .035), M['steel_dark'], bevel=.003),
               kit.cylinder('Die hanger rod', (x_lip, y, (z_lug - .04 + Z_GANTRY + .07) / 2), .008, Z_GANTRY + .07 - z_lug + .04, 'Z', M['steel'], segments=12)]
    hanger += [kit.hexagon('Die hanger nut', (x_lip, y, z), .026, .014, 'Z', M['steel']) for z in (z_lug - .025, z_lug + .025, Z_GANTRY - .047, Z_GANTRY + .047)]
# Chill, second and third rolls. Per side an upstream column stands on the bed beam: it carries the chill roll bearing on a
# console and the arm of the die gantry. A second column holds the second roll from downstream and a pedestal the third roll,
# so the chill wrap (+X side) and the S-transfer (-X side of the second roll) stay open to the operator.
Z_3 = Z_EXIT - T / 2 - R3
kit.roll('ChillRoll', X_C, Z_C, R1, FACE, M, 'roll', 1, FRAMES, 1, joint=False)   # top moves +X: the film wraps its +X side
kit.roll('SecondRoll', X_C, Z_2, R2, FACE, M, 'roll', turns_of(SECOND_D), FRAMES, -1, joint=False)   # S-transfer, leaves along +X
kit.roll('ThirdRoll', X_3, Z_3, R3, FACE, M, 'roll', turns_of(THIRD_D), FRAMES, 1, joint=False)
BLOCK_Y, BED_TOP = FACE / 2 + .07, .14
HALF_1, HALF_2 = kit.bearing_block(R1) / 2, kit.bearing_block(R2) / 2
X_UP, X_MID, X_TIE = X_C - .30, X_C + .28, X_3 + .09
front = -BLOCK_Y - .04                              # front face of the operator-side columns
stand = []
for side in (-1, 1):
    y = side * BLOCK_Y
    inner = X_UP + .06                              # downstream face of the upstream column
    shelf = Z_C - HALF_1
    stand += [kit.box('Chill bed beam', ((X_UP - .13 + X_3 + .15) / 2, y, (.05 + BED_TOP) / 2), (X_3 + .15 - X_UP + .13, .11, BED_TOP - .05), M['paint_dark'], bevel=.006),
              *column('Chill stand column', X_UP, y, BED_TOP, Z_GANTRY - .04, .12, M['paint_mid'], rib=.20),
              *column('Second roll column', X_MID, y, BED_TOP, Z_2 + HALF_2, .08, M['paint_mid']),
              *column('Third roll pedestal', X_3, y, BED_TOP, Z_3 - HALF_2 - .016, .10, M['paint_mid']),
              kit.box('Third roll seat', (X_3, y, Z_3 - HALF_2 - .008), (.20, .095, .016), M['paint_mid'], bevel=.003),
              kit.box('Second roll arm', ((X_C + HALF_2 + X_MID - .04) / 2, y, Z_2), (X_MID - .04 - X_C - HALF_2 + .006, .07, .11), M['paint_mid'], bevel=.004),
              kit.box('Chill roll shelf', ((inner + X_C + HALF_1 + .02) / 2, y, shelf - .014), (X_C + HALF_1 + .02 - inner, .085, .028), M['paint_mid'], bevel=.003),
              kit.plate('Chill roll console', [(inner, y, shelf - .02), (X_C - HALF_1 + .002, y, shelf - .02), (X_C - HALF_1 + .002, y, Z_C + .07), (inner, y, Z_C + .19)], .07, M['paint_mid']),
              kit.plate('Chill shelf rib', [(inner, y, shelf - .14), (X_C + .02, y, shelf - .027), (inner, y, shelf - .027)], .016, M['paint_mid']),
              kit.box('Die gantry arm', ((X_UP - .06 + x_lip + .10) / 2, y, Z_GANTRY), (x_lip + .16 - X_UP, .08, .08), M['paint_mid'], bevel=.006, segments=2),
              kit.plate('Die gantry gusset', [(inner, y, Z_GANTRY - .04), (inner, y, Z_GANTRY - .17), (inner + .13, y, Z_GANTRY - .04)], .012, M['paint_mid']),
              kit.torus('Lifting eye', (X_UP, y, Z_GANTRY + .065), .024, .007, 'Y', M['steel'])]
    stand += [kit.hexagon('Chill bearing bolt', (X_C + d * (HALF_1 - .025), y + e * .026, shelf - .034), .022, .012, 'Z', M['steel']) for d in (-1, 1) for e in (-1, 1)]
    stand += [kit.leveling_mount('Chill stand mount', (x, y, 0), M, r=.045) for x in (X_UP - .05, X_MID - .13, X_3 + .08)]
stand += [kit.box('Gantry cross tie', (X_UP, 0, Z_GANTRY), (.08, 2 * BLOCK_Y - .076, .08), M['paint_mid'], bevel=.006)]
stand += [kit.box('Chill bed tie', (x, 0, .10), (.07, 2 * BLOCK_Y - .10, .06), M['paint_dark'], bevel=.004) for x in (X_UP, X_MID, X_TIE)]
stand += [kit.louvre_panel('Chill stand cover', X_UP + .065, X_MID - .045, BED_TOP + .02, Z_EXIT - .075, front + .012, M, side=-1),
          kit.decal('plate_line', (X_UP, front, 1.36), .10), kit.decal('rollers', (X_UP, front, 1.24), .11),
          kit.box('Chill control bracket', (X_UP - .075, front + .05, 1.00), (.04, .05, .10), M['paint_dark'], bevel=.003),
          *kit.button_box('Chill control box', X_UP - .125, front, 1.00, M),
          kit.cable('Chill control cable', [(X_UP - .125, front + .04, .90), (X_UP - .115, front + .05, .78), (X_UP - .068, front + .05, .62), (X_UP - .068, front + .05, BED_TOP + .10)],
                    M['rubber'], .008)]

# Drive side: a hollow-shaft gear unit with motor and torque arm on the chill and second rolls, then the rotary union of
# every roll. The hoses drop onto a common header fed by the temperature-control unit; the higher roll takes the wider fan.
Y_UNIT, Y_SUPPLY, Y_RETURN = FACE / 2 + .175, FACE / 2 + .50, FACE / 2 + .42
header = []
for name, x, z, half, motor_r, reach in (('ChillRoll', X_C, Z_C, .09, .055, .16), ('SecondRoll', X_C, Z_2, .065, .048, .08), ('ThirdRoll', X_3, Z_3, 0, 0, .08)):
    y_union, drive = FACE / 2 + .125, []
    if half:
        y_union, length = Y_UNIT + .045, motor_r * 4
        drive += [kit.cylinder(name + ' drive shaft', (x, Y_UNIT, z), .030, .13, 'Y', M['steel'], segments=24),
                  kit.box(name + ' gear unit', (x, Y_UNIT, z), (2 * half, .09, 2 * half), M['paint_accent'], bevel=.016, segments=2),
                  kit.motor(name + ' motor', (x + half + .02 + length / 2, Y_UNIT, z), motor_r, length, -1, M),
                  kit.box(name + ' torque arm', ((X_UP + x - half) / 2, Y_UNIT - .037, z), (x - half - X_UP + .03, .012, .03), M['steel_dark'], bevel=.002),
                  kit.cylinder(name + ' torque bushing', (X_UP, Y_UNIT - .044, z), .020, .034, 'Y', M['rubber'], segments=16)]
    drive += [kit.cylinder(name + ' rotary union', (x, y_union + .040, z), .027, .090, 'Y', M['brass'], segments=24),
              kit.cylinder(name + ' union head', (x, y_union + .060, z), .013, .08, 'X', M['brass'], segments=14)]
    for d, tag, key, y_drop, z_pipe in ((-1, 'supply', 'hose_blue', Y_SUPPLY, .16), (1, 'return', 'hose_red', Y_RETURN, .23)):
        xd, z_end = x + d * reach, .36
        drive.append(kit.tube_path(name + ' ' + tag, [(x + d * .036, y_union + .060, z), (x + d * (reach * .4 + .03), y_union + .085, z + .004),
                                                      (x + d * reach * .95, y_drop - .03, z - .06), (xd, y_drop, max(z - .20, z_end + .04)), (xd, y_drop, z_end)], .012, M[key]))
        header.append(kit.cylinder(name + ' header nipple', (xd, y_drop, (z_pipe + z_end + .004) / 2), .0115, z_end + .004 - z_pipe, 'Z', M['steel'], segments=14))
        header += kit.ball_valve(name + ' header valve', (xd, y_drop, .305), .010, 'Z', M)
    kit.join([bpy.data.objects[name + ' stand'], *drive], name + ' stand')
X_END = 1.32                                        # connection end of the header, toward the temperature-control unit
unit, cold, warm = kit.water_unit('Roll water unit', X_END + .43, 1.20, M)
header += [kit.between('Supply header', (X_C - .20, Y_SUPPLY, .16), (X_END, Y_SUPPLY, .16), .020, M['hose_blue'], segments=18),
           kit.between('Return header', (X_C + .05, Y_RETURN, .23), (X_END, Y_RETURN, .23), .020, M['hose_red'], segments=18),
           kit.tube_path('Supply hose', [cold, cold + Vector((0, -.05, .12)), (cold.x - .06, .92, .87), (X_END + .16, .86, .40), (X_END + .08, Y_SUPPLY + .01, .17),
                                         (X_END, Y_SUPPLY, .16)], .016, M['hose_blue']),
           kit.tube_path('Return hose', [warm, warm + Vector((0, -.06, .15)), (warm.x - .06, .90, .90), (X_END + .34, .82, .40), (X_END + .12, Y_RETURN + .02, .24),
                                         (X_END, Y_RETURN, .23)], .016, M['hose_red'])]
for x in (X_C + .30, X_END - .06):
    header += [kit.box('Header post', (x, Y_SUPPLY + .045, .14), (.04, .04, .28), M['paint_dark'], bevel=.003),
               kit.box('Header post foot', (x, Y_SUPPLY + .045, .006), (.14, .12, .012), M['paint_dark'], bevel=.002),
               kit.box('Header clamp', (x, Y_SUPPLY - .02, .195), (.03, .15, .02), M['steel'], bevel=.003)]
kit.join(header, 'RollWaterHeader')

# Air knife: a pressure tube with a slotted lip that pins the curtain on the landing line
knife_angle = math.radians(LAND - 12)
kx, kz = X_C + (R1 + .03) * math.cos(knife_angle), Z_C + (R1 + .03) * math.sin(knife_angle)
knife = kit.box('Air knife', (0, 0, 0), (.03, .55, .05), M['stainless'], bevel=.004)
knife.location, knife.rotation_euler.y = (kx, 0, kz), -knife_angle
# The air hose leaves the pressure tube, climbs over the rear bearing, passes behind the frame and drops to the blower outlet.
# It rides the slide with the knife, so it stops 5 mm short of the fixed outlet (55 mm with the knife drawn back for
# threading).
radial = Vector((math.cos(knife_angle), 0, math.sin(knife_angle)))
down = Vector((math.sin(knife_angle), 0, -math.cos(knife_angle)))     # film travel over the roll top
centre_k = Vector((kx, 0, kz))
tube = centre_k + down * .042 + radial * .005
bpy.context.view_layer.update()
knife = kit.join([knife, kit.cylinder('Air knife tube', tube, .016, .56, 'Y', M['stainless'], segments=24),
                  *[kit.cylinder('Air knife end cap', tube + Vector((0, side * .283, 0)), .019, .012, 'Y', M['steel_dark'], segments=24) for side in (-1, 1)]], 'Air knife')
BLOWER = Vector((kx - .4, .70, .212))
OUTLET_TOP = .405
hose = kit.tube_path('Air knife hose', [(tube.x, .286, tube.z), (tube.x + .015, .33, tube.z + .035), (kx + .05, .42, kz + .12), (kx, .52, Z_C + R1 + .16), (X_C - .22, .58, Z_C + .05),
                                        (BLOWER.x, BLOWER.y, OUTLET_TOP + .10), (BLOWER.x, BLOWER.y, OUTLET_TOP + .005)], .02, M['rubber'])
stand += [*kit.radial_blower('Air knife blower', BLOWER.x - .065, BLOWER.y, BLOWER.z, M, r=.13),
          kit.cylinder('Air knife blower outlet', (BLOWER.x, BLOWER.y, OUTLET_TOP - .018), .026, .036, 'Z', M['steel_dark'], segments=24),
          kit.box('Air knife blower base', (BLOWER.x - .065, BLOWER.y - .06, .045), (.30, .30, .03), M['paint_dark'], bevel=.004),
          kit.box('Air knife blower saddle', (BLOWER.x - .065, BLOWER.y, .085), (.16, .09, .06), M['paint_dark'], bevel=.004)]
stand += [kit.cylinder('Air knife blower mount', (BLOWER.x - .065 + dx, BLOWER.y - .06 + dy, .015), .022, .03, 'Z', M['rubber'], segments=16)
          for dx in (-.12, .12) for dy in (-.12, .12)]
# Air knife slide: for threading the knife and its hose stand 50 mm back from the chill roll. Two pneumatic cylinders,
# 75 mm downstream of the knife (clear of the die) on a bracket hung from the die beam, push it radially in through arms
# on the knife to pin the curtain on the landing line. Cylinder body 190-90 mm out from the knife, clevis at 20 mm: drawn
# back 50 mm the clevis still stands 11 mm clear of the cylinder head.
OPEN = .05
CYL_CAP, CYL_END, CYL_ATTACH = .19, .09, .02
arms = []
for y in (-.22, .22):
    arm = kit.box('Air knife arm', (0, 0, 0), (.02, .04, .10), M['steel_dark'], bevel=.002)
    arm.location, arm.rotation_euler.y = centre_k + down * .05 + radial * .01 + Vector((0, y, 0)), -knife_angle
    arms.append(arm)
    cap = centre_k + down * .075 + radial * CYL_CAP + Vector((0, y, 0))
    hanger += [kit.box('Air knife bracket hanger', (cap.x, y, (cap.z + .01 + Z_GANTRY + .02) / 2), (.03, .03, Z_GANTRY + .01 - cap.z), M['steel_dark'], bevel=.002),
               kit.box('Air knife bracket hanger', ((cap.x - .015 + x_lip + .035) / 2, y, Z_GANTRY), (cap.x - x_lip - .05, .03, .04), M['steel_dark'], bevel=.002)]
bracket = kit.box('Air knife cylinder bracket', (0, 0, 0), (.024, .50, .05), M['steel_dark'], bevel=.003)
bracket.location, bracket.rotation_euler.y = centre_k + down * .075 + radial * (CYL_CAP + .012), -knife_angle
hanger.append(bracket)
kit.join(hanger, 'DieHanger')
kit.join(stand, 'ChillStand')
bpy.context.view_layer.update()
nip = kit.carrier('AirKnifeSlide')
kit.mount([knife, hose] + arms, nip)
for y in (-.22, .22):
    side_k = centre_k + down * .075 + Vector((0, y, 0))
    kit.linked_cylinder('Air knife cylinder', side_k + radial * CYL_CAP, side_k + radial * CYL_END, side_k + radial * CYL_ATTACH, .016, .006, M, nip,
                        inset=.03)
kit.actuate(nip, FRAMES, tuple(radial * OPEN))

# Traversing O-frame gauge, edge trim, guide roll, dancer and winder
Z_GAUGE = Z_EXIT - .205                              # underside of the O-frame on its stand
gauge = kit.stand('Gauge stand', X_GAUGE - .10, X_GAUGE + .10, -.475, .475, Z_GAUGE, M, tie=.12, front_tie=True)
for side, z in ((-1, Z_EXIT - .145), (1, Z_EXIT + .145)):
    gauge += [kit.box('Gauge beam', (X_GAUGE, 0, z), (.13, .86, .088), M['paint'], bevel=.008, segments=2),
              kit.box('Gauge guide rail', (X_GAUGE, 0, z - side * .049), (.035, .84, .010), M['steel'], bevel=.002)]
for side in (-1, 1):
    gauge.append(kit.box('Gauge end housing', (X_GAUGE, side * .475, Z_EXIT + .005), (.20, .11, .42), M['paint'], bevel=.012, segments=2))
face_y = -.530
gauge += [kit.box('Gauge display frame', (X_GAUGE, face_y - .003, Z_EXIT + .115), (.15, .008, .10), M['black'], bevel=.002),
          kit.box('Gauge display', (X_GAUGE, face_y - .008, Z_EXIT + .115), (.13, .003, .08), M['screen'], bevel=0),
          kit.decal('plate_line', (X_GAUGE, face_y, Z_EXIT - .115), .11),
          kit.cable('Gauge cable', [(X_GAUGE + .05, .53, Z_EXIT - .10), (X_GAUGE + .05, .60, Z_EXIT - .16), (X_GAUGE + .05, .58, .30), (X_GAUGE + .05, .60, .012)], M['rubber'], .009)]
gauge += [kit.cylinder('Gauge status lamp', (X_GAUGE + dx, face_y - .006, Z_EXIT + .035), .009, .012, 'Y', M[key], segments=16) for dx, key in ((-.05, 'lamp_green'), (0, 'lamp_amber'), (.05, 'lamp_red'))]
kit.join(gauge, 'GaugeFrame')
head = kit.empty('GaugeHead', (X_GAUGE, 0, Z_EXIT), group='gauge')
kit.join([kit.box('Gauge source', (0, 0, .065), (.06, .06, .036), M['warning'], bevel=.004), kit.box('Gauge source carriage', (0, 0, .086), (.09, .10, .010), M['steel_dark'], bevel=.002),
          kit.cylinder('Gauge source nose', (0, 0, .040), .018, .016, 'Z', M['steel'], segments=20),
          kit.box('Gauge detector', (0, 0, -.065), (.06, .06, .036), M['steel_dark'], bevel=.004), kit.box('Gauge detector carriage', (0, 0, -.086), (.09, .10, .010), M['steel_dark'], bevel=.002),
          kit.cylinder('Gauge detector nose', (0, 0, -.040), .018, .016, 'Z', M['steel'], segments=20)], 'GaugeHead_body').parent = head
for frame in range(FRAMES + 1):                    # one full traverse and return per loop (illustrative)
    head.location.y = .35 * math.sin(TAU * frame / FRAMES)
    head.keyframe_insert('location', index=1, frame=frame)
# Edge trim and guide roll share one stand: circular shear knives on a cross beam against counter knives on a shaft below the
# film; the strips drop into suction cones and go through a pipe to the cyclone behind the line.
X_GUIDE, GUIDE_BLOCK = X_TRIM + .2, .08
DECK, BEAM = Z_EXIT - T / 2 - RG - GUIDE_BLOCK / 2, Z_EXIT + .20
trim = kit.stand('Trim stand', X_TRIM - .16, X_TRIM + .04, -.335, .335, DECK, M, tie=.10, front_tie=True)
trim += [kit.box('Guide roll rail', ((X_TRIM + .0625 + X_GUIDE + .055) / 2, side * .335, DECK - .0225), (X_GUIDE - X_TRIM - .0075, .0405, .0405), M['paint_dark'], bevel=.003)
         for side in (-1, 1)]                       # cantilevered: the dancer pivot shaft passes below
trim += [kit.box('Trim beam', (X_TRIM, 0, BEAM), (.05, .73, .05), M['paint'], bevel=.004),
         kit.cylinder('Trim counter shaft', (X_TRIM, 0, Z_EXIT - .032), .010, .67, 'Y', M['steel'], segments=16),
         kit.box('Trim sign', (X_TRIM, -.3665, BEAM), (.125, .003, .064), M['paint'], bevel=0), kit.decal('crush', (X_TRIM, -.368, BEAM), .115)]
x_hood = X_TRIM + .0925
for side in (-1, 1):
    y = side * TRIMMED / 2
    trim += [kit.box('Trim beam post', (X_TRIM, side * .340, (DECK + BEAM - .025) / 2), (.045, .040, BEAM - .025 - DECK), M['paint'], bevel=.003),
             kit.box('Trim beam foot', (X_TRIM, side * .340, DECK + .005), (.10, .06, .010), M['paint'], bevel=.002),
             kit.box('Trim knife clamp', (X_TRIM, y, BEAM), (.075, .050, .072), M['steel_dark'], bevel=.004),
             kit.cylinder('Trim knife knob', (X_TRIM, y, BEAM + .050), .016, .030, 'Z', M['black'], segments=16),
             kit.box('Trim knife holder', (X_TRIM, y + side * .016, Z_EXIT + .095), (.032, .016, .16), M['steel_dark'], bevel=.003),
             kit.cylinder('Trim knife axle', (X_TRIM, y + side * .010, Z_EXIT + .02), .009, .034, 'Y', M['steel'], segments=14),
             kit.cylinder('Trim knife', (X_TRIM, y, Z_EXIT + .02), .025, .002, 'Y', M['chrome']),
             kit.cylinder('Trim counter knife', (X_TRIM, y - side * .0025, Z_EXIT - .032), .030, .003, 'Y', M['chrome']),
             kit.cylinder('Trim suction cone', (x_hood, side * .23, Z_EXIT - .042), .022, .06, 'Z', M['stainless'], segments=24, radius2=.034),
             kit.cylinder('Trim suction mouth', (x_hood, side * .23, Z_EXIT - .0115), .031, .001, 'Z', M['black'], segments=24)]
    guard = kit.ring('Trim knife guard', -.008, .008, .028, .032, mat=M['warning'], segments=28, arc=(.15, math.pi - .15))
    guard.rotation_euler.z, guard.location = math.pi / 2, (X_TRIM, y, Z_EXIT + .02)
    trim.append(guard)
trim += kit.pipe_run('Trim suction pipe', [(x_hood, -.23, Z_EXIT - .06), (x_hood, -.23, .165), (x_hood, .57, .165), (x_hood, .57, 1.06), (x_hood, .72, 1.06)], .022, M['stainless'], M, clamps=1)
trim += kit.pipe_run('Trim suction pipe', [(x_hood, .23, Z_EXIT - .06), (x_hood, .23, .165)], .022, M['stainless'], M)
kit.join(trim, 'EdgeTrim')
kit.roll('FilmGuideRoll', X_GUIDE, Z_EXIT - T / 2 - RG, RG, .56, M, 'roll', turns_of(GUIDE_D), FRAMES, 1, mat=M['steel'], joint=False, block=GUIDE_BLOCK)

# Trim cyclone with its fan over a collecting drum
cx, cy = x_hood, .82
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
dancer_z = Z_EXIT - .20
dancer_roll = kit.roll('DancerRoll', X_DANCER, dancer_z, RG, .56, M, 'roll', turns_of(GUIDE_D), FRAMES, -1, mat=M['steel'], joint=False)


def bearing_ring(name, center, y, r_in, r_out, width, mat):
    """Bearing housing (hollow, axis along Y) round a pivot shaft that turns inside it."""
    ring = kit.ring(name, -width / 2, width / 2, r_in, r_out, (0, 0), mat, segments=32)
    ring.rotation_euler.z = math.pi / 2               # the ring axis (local X) along world Y
    ring.location = (center.x, y, center.z)
    return ring


# Dancer (teaching values, grade C): the dancer roll hangs in a loop of the film on a pivot arm, 240 mm from a pivot shaft
# that turns in bearing housings on two posts. Film tension lifts the roll against its load; a position sensor on the
# pivot trims the winder speed to hold the working position. Threaded slack, the arm rests on rubber stops 6 deg (25 mm at
# the roll) lower; taking up the tension raises it to the working position, and the film loop follows the roll.
ARM, DANCER_SWING = .24, math.radians(6)
P_D = Vector((X_DANCER - ARM, 0, dancer_z))
dancer_arm = [kit.cylinder('Dancer pivot shaft', (P_D.x, 0, P_D.z), .015, .85, 'Y', M['steel'], segments=20)]
for y in (-.38, .38):
    dancer_arm.append(kit.box('Dancer arm', ((P_D.x - .02 + X_DANCER + .03) / 2, y, P_D.z), (ARM + .05, .02, .04), M['paint_accent'], bevel=.004))
kit.join(dancer_arm, 'DancerArm')
STOP_X = P_D.x + .16
# Rubber stop (15 mm radius) top: the tilted arm underside at the stop's far edge, less 0.5 mm.
stop_top = P_D.z - (STOP_X + .015 - P_D.x) * math.tan(DANCER_SWING) - .02 / math.cos(DANCER_SWING) - .0005
dancer_frame = [kit.box('Dancer cross tie', (P_D.x + .235, 0, .070), (.05, .74, .05), M['paint_dark'], bevel=.003)]
for side in (-1, 1):
    y, y_stop = side * .415, side * .38
    dancer_frame += [bearing_ring('Dancer pivot housing', P_D, y, .0155, .038, .03, M['cast']),
                     kit.box('Dancer base beam', (P_D.x + .10, side * .402, .070), (.33, .080, .060), M['paint_dark'], bevel=.004),
                     kit.box('Dancer post', (P_D.x, y, (.10 + P_D.z - .036) / 2), (.07, .03, P_D.z - .036 - .10), M['paint'], bevel=.004),
                     kit.box('Dancer post foot', (P_D.x + .01, side * .410, .106), (.13, .060, .012), M['paint'], bevel=.002),
                     kit.plate('Dancer post gusset', [(P_D.x + .035, y, .112), (P_D.x + .075, y, .112), (P_D.x + .035, y, .24)], .010, M['paint']),
                     kit.box('Dancer stop post', (STOP_X, y_stop, (.10 + stop_top - .026) / 2), (.03, .03, stop_top - .026 - .10), M['paint'], bevel=.003),
                     kit.hexagon('Dancer stop nut', (STOP_X, y_stop, stop_top - .024), .024, .008, 'Z', M['steel']),
                     kit.cylinder('Dancer stop', (STOP_X, y_stop, stop_top - .01), .015, .02, 'Z', M['rubber'], segments=16)]
    dancer_frame += [kit.leveling_mount('Dancer mount', (x, side * .402, 0), M, r=.034) for x in (P_D.x - .03, P_D.x + .235)]
dancer_frame += [kit.cylinder('Dancer position sensor', (P_D.x, -.45, P_D.z), .022, .04, 'Y', M['black'], segments=20),
                 kit.cable('Dancer sensor lead', [(P_D.x, -.462, P_D.z - .020), (P_D.x - .005, -.468, P_D.z - .07), (P_D.x - .02, -.440, .22), (P_D.x - .05, -.446, .108)], M['cable'], .005)]
kit.join(dancer_frame, 'DancerFrame')
bpy.context.view_layer.update()
dancer = kit.carrier('DancerCarrier', group='dancer')
kit.mount([dancer_roll, bpy.data.objects['DancerRoll stand'], bpy.data.objects['DancerArm']], dancer)
kit.turn_about(dancer, FRAMES, P_D, 'Y', lambda f: DANCER_SWING * (1 - f))     # slack on the stops -> working position

# Two-spindle turret winder (teaching values, grade C): the winding spindle and a spare core sit 400 mm apart on two
# turret arms that turn about a shaft between them. A full roll is changed without stopping the line: the turret indexes
# 180 deg, the full roll swings down to the standby position and the empty core comes over the top to the winding position.
wind_z = Z_EXIT - .02
winder = kit.roll('Winder', X_WIND, wind_z - RW, RW, TRIMMED + .02, M, 'winder', 2, FRAMES, 1, mat=M['film'], marks=3, joint=False)
kit.join([kit.cylinder('Winder core', (0, 0, 0), CORE_D / 2000, TRIMMED + .14, 'X', M['core'], segments=32)], 'Winder_core').parent = winder
SPACING = .40
P_T = Vector((X_WIND + SPACING / 2, 0, wind_z - RW))
X_SPARE = X_WIND + SPACING
turret = [kit.cylinder('Turret shaft', (P_T.x, 0, P_T.z), .03, .86, 'Y', M['steel'], segments=24)]
for side in (-1, 1):
    turret += [kit.box('Turret arm', (P_T.x, side * .355, P_T.z), (SPACING + .22, .03, .10), M['paint_accent'], bevel=.006),
               kit.cylinder('Turret hub', (P_T.x, side * .3775, P_T.z), .05, .015, 'Y', M['steel_dark'], segments=24),
               kit.box('Spare chuck block', (X_SPARE, side * .30, P_T.z), (.10, .08, .10), M['steel_dark'], bevel=.006)]
turret += [kit.belt_cover('Spindle belt cover', (X_WIND, P_T.z), (X_SPARE, P_T.z), .066, .066, .3715, .012, M['paint_mid'])]      # winding drive inside the rear arm
for x in (X_WIND, X_SPARE):
    turret += [kit.cylinder('Spindle cap', (x, -.3745, P_T.z), .034, .009, 'Y', M['steel'], segments=28)]
    turret += [kit.hexagon('Spindle cap bolt', (x + .024 * math.cos(a), -.3805, P_T.z + .024 * math.sin(a)), .010, .004, 'Y', M['steel_dark']) for a in (.5, 2.6, 4.7)]
kit.join(turret, 'TurretArms')
kit.join([kit.cylinder('Spare core', (X_SPARE, 0, P_T.z), CORE_D / 2000, TRIMMED + .14, 'Y', M['core'], segments=32)], 'SpareCore')
turret_frame = [kit.box('Turret cross tie', (P_T.x + dx, 0, .085), (.07, .80, .06), M['paint_dark'], bevel=.004) for dx in (-.27, .27)]
for side in (-1, 1):
    y = side * .42
    turret_frame += [bearing_ring('Turret bearing housing', P_T, y, .0305, .068, .06, M['cast']),
                     kit.box('Turret base beam', (P_T.x, y, .090), (.72, .090, .080), M['paint_dark'], bevel=.005),
                     kit.box('Turret column', (P_T.x, y, (.13 + P_T.z - .062) / 2), (.13, .058, P_T.z - .062 - .13), M['paint'], bevel=.005, segments=2),
                     kit.box('Turret column foot', (P_T.x, y, .138), (.34, .084, .016), M['paint'], bevel=.003)]
    turret_frame += [kit.plate('Turret column gusset', [(P_T.x + d * .065, y, .146), (P_T.x + d * .16, y, .146), (P_T.x + d * .065, y, .33)], .012, M['paint']) for d in (-1, 1)]
    turret_frame += [kit.hexagon('Turret foot bolt', (P_T.x + d * .150, y + e * .028, .152), .020, .012, 'Z', M['steel']) for d in (-1, 1) for e in (-1, 1)]
    turret_frame += [kit.hexagon('Turret housing bolt', (P_T.x + .049 * math.cos(a), y + side * .033, P_T.z + .049 * math.sin(a)), .016, .008, 'Y', M['steel'])
                     for a in [TAU * (k + .5) / 6 for k in range(6)]]
    turret_frame += [kit.leveling_mount('Turret mount', (P_T.x + dx, y, 0), M, r=.042) for dx in (-.30, .30)]
turret_frame += [kit.cylinder('Turret index gearbox', (P_T.x, .490, P_T.z), .062, .08, 'Y', M['paint_accent'], segments=28), kit.cross_motor('Turret index motor', P_T.x, .53, P_T.z, .045, .14, M),
                 kit.box('Winder control post', (P_T.x + .32, -.42, .48), (.04, .04, .70), M['paint_dark'], bevel=.003), *kit.button_box('Winder control box', P_T.x + .32, -.46, .90, M),
                 kit.decal('rollers', (P_T.x, -.449, .225), .115)]
kit.join(turret_frame, 'TurretFrame')
bpy.context.view_layer.update()
turret_carrier = kit.carrier('TurretCarrier', group='turret')
kit.mount([winder, bpy.data.objects['Winder stand'], bpy.data.objects['TurretArms'], bpy.data.objects['SpareCore']], turret_carrier)
kit.turn_about(turret_carrier, FRAMES, P_T, 'Y', lambda f: -math.pi * kit.smoothstep(f))   # winding spindle down and away

# Film path: curtain -> landing on the chill roll -> 180 deg wrap (+X side) -> transfer under the second roll ->
# over the third roll -> gauge -> trim -> guide roll -> dancer -> winder
land = kit.arc_xz(X_C, Z_C, R1 + T / 2, LAND, LAND, 1)[0]
path = [lip, land]
path += kit.arc_xz(X_C, Z_C, R1 + T / 2, LAND, -90, 48)[1:]
path += kit.arc_xz(X_C, Z_2, R2 + T / 2, 90, 270, 24)[1:]
path += [Vector((X_3 - .05, 0, Z_EXIT)), Vector((X_TRIM + .2, 0, Z_EXIT))]
# The film is built in 100 mm segments tagged with their distance from the lip, split at the landing line, so the
# start-up can grow the curtain onto the chill roll and then draw it on.
S_LAND = kit.path_length(path[:2])
S_TRIM = kit.path_length(path)
kit.thread_web('CastFilmWeb', kit.path_slice(path, 0, S_LAND), WIDTH, T * 2, M['film'], step=.04)
kit.thread_web('CastFilmWebDrawn', kit.path_slice(path, S_LAND, S_TRIM), WIDTH, T * 2, M['film'], s_from=S_LAND)


def cross_tangent(c1, r1, c2, r2, sense):
    """Internal tangent for a web that leaves circle 1 (centre c1, radius r1, XZ plane) and lands on circle 2 turning
    the other way: ``sense`` +1 leaves circle 1 clockwise in this view (its top moving +X), -1 anticlockwise. Returns the
    leaving and landing points."""
    d = c2 - c1
    a, b = (d.z, -d.x) if sense > 0 else (-d.z, d.x)
    rho = math.hypot(a, b)
    for phi in (math.atan2(b, a) + math.acos((r1 + r2) / rho), math.atan2(b, a) - math.acos((r1 + r2) / rho)):
        u = Vector((math.cos(phi), 0, math.sin(phi)))
        n = Vector((-u.z, 0, u.x)) * sense
        leave, land = c1 + n * r1, c2 - n * r2
        if (land - leave).dot(u) > 0:
            return leave, land
    raise ValueError('no internal tangent')


# After the trim the film runs over the guide roll, down into a loop round the dancer's underside and up onto the left of
# the winding roll; both free spans are tangents between the rolls. The dancer part of the path also has its slack pose
# (the arm on its stops), and the trimmed film carries a shape key from that pose to the working one.
degrees = lambda p, c: math.degrees(math.atan2(p.z - c.z, p.x - c.x))
rf = RG + T / 2
G, DN, WC = Vector((X_TRIM + .2, 0, Z_EXIT - T / 2 - RG)), Vector((X_DANCER, 0, dancer_z)), Vector((X_WIND, 0, wind_z - RW))
g_leave, d_land = cross_tangent(G, rf, DN, rf, 1)
d_leave, w_land = cross_tangent(DN, rf, WC, RW + T / 2, -1)
guide_arc = kit.arc_xz(G.x, G.z, rf, 90, degrees(g_leave, G), 8)
dancer_arc = kit.arc_xz(DN.x, DN.z, rf, degrees(d_land, DN) % 360, degrees(d_leave, DN) % 360, 12)
after = guide_arc + dancer_arc + [w_land]
slack = Matrix.Rotation(DANCER_SWING, 3, 'Y')
slack_after = guide_arc + [P_D + slack @ (p - P_D) for p in dancer_arc] + [w_land]
TAKE_UP = kit.path_length(slack_after) - kit.path_length(after)      # film the winder takes up as the dancer rises
film_keys = []
for segment in kit.thread_web_keyed('CastFilmTrimmed', after, slack_after, TRIMMED, T * 2, M['film'], 'dancer', 'Tensioned', s_from=S_TRIM):
    if segment.data.shape_keys:
        block = segment.data.shape_keys.key_blocks['Tensioned']
        for frame, value in ((0, 0.0), (FRAMES, 1.0)):      # follows the dancer clip in Blender (and in still exports)
            block.value = value
            block.keyframe_insert('value', frame=frame)
        film_keys.append(block)
S_END = S_TRIM + kit.path_length(after)

marks = [Vector((p.x, -WIDTH / 2 + .02, p.z)) for p in path[1:]]
kit.ride('FilmMarker', marks, math.ceil(kit.path_length(marks) / (TRAVEL / 4)), TRAVEL / 4, TRAVEL, M['polymer_marker'], .006, FRAMES)
pellets = kit.catmull([(ext['throat_x'], 0, AX + .75), (ext['throat_x'], 0, AX + .35), (ext['throat_x'], 0, AX + .06)], 6)
kit.ride('FeedPellet', pellets, 8, kit.path_length(pellets) / 8, 2 * kit.path_length(pellets), M['pellet'], .005, FRAMES, 'pellet',
         group='resin')
melt = [Vector((ext['throat_x'], 0, AX + D * .42)), Vector((-.36, 0, AX + D * .42))]
kit.ride('MeltMarker', melt, 12, kit.path_length(melt) / 12, 2 * kit.path_length(melt) / 12, M['polymer_marker'], .006, FRAMES,
         group='resin')

kit.cabinet('Control cabinet', (ext['x_rear'] - .2, .95, 0), (ext['x_rear'] + .7, 1.35, 1.95), M)
kit.stack_light('Stack light', (ext['x_rear'] + .1, 1.15, 1.95), M)
kit.dryer('Resin dryer', ext['throat_x'] + .15, .98, M, ext['hopper_ports'])
X_DROP = X_END + 1.03                               # water and air take-off beside the temperature-control unit
kit.plant_services('Plant services', ext['x_rear'] - .3, X_WIND + .7, 1.78, M, height=2.6, drops=(X_DROP,))
kit.join([kit.hose('Unit cooling supply', (X_DROP - .13, 1.41, .65), (X_END + .705, 1.30, .45), .012, M['hose_blue'], sag=.10),
          kit.hose('Unit cooling return', (X_DROP, 1.41, .65), (X_END + .705, 1.20, .35), .012, M['hose_red'], sag=.16)], 'UnitCoolingHoses')
# The barrel axis stands 1.55 m high: a grating platform with steps and a handrail below it gives access to the hopper and heaters.
PX0, PX1, PY0, PY1, PZ = ext['x_rear'] + .58, ext['x_rear'] + 1.78, -.86, -.38, .35
platform = kit.stand('Platform stand', PX0 + .03, PX1 - .03, PY0 + .03, PY1 - .03, PZ - .02, M, bays=2, post=.04, tie=.10)
platform += [kit.box('Platform grating bar', ((PX0 + PX1) / 2, PY0 + .02 + (PY1 - PY0 - .04) * k / 12, PZ - .008), (PX1 - PX0, .008, .024), M['stainless'], bevel=0) for k in range(13)]
platform += [kit.box('Platform grating tie', (PX0 + .03 + (PX1 - PX0 - .06) * k / 8, (PY0 + PY1) / 2, PZ - .012), (.008, PY1 - PY0 - .02, .012), M['stainless'], bevel=0) for k in range(9)]
platform += [kit.box('Platform nosing', (PX1 + .002, (PY0 + PY1) / 2, PZ - .008), (.010, PY1 - PY0, .030), M['warning'], bevel=.002),
             kit.box('Platform step', (PX1 + .15, (PY0 + PY1) / 2, .17), (.24, PY1 - PY0 - .06, .025), M['stainless'], bevel=.003),
             kit.box('Platform step nosing', (PX1 + .272, (PY0 + PY1) / 2, .17), (.008, PY1 - PY0 - .06, .030), M['warning'], bevel=.002)]
platform += [kit.plate('Platform step cheek', [(PX1, y, .30), (PX1, y, .012), (PX1 + .27, y, .012), (PX1 + .27, y, .157), (PX1 + .03, y, .157)], .010, M['paint_dark']) for y in (PY0 + .035, PY1 - .035)]
rail = [Vector((PX1 - .05, PY0, PZ + 1.0)), Vector((PX0, PY0, PZ + 1.0)), Vector((PX0, PY1, PZ + 1.0))]
for drop, radius in ((0, .019), (.5, .013)):
    platform += kit.pipe_run('Platform handrail', [p - Vector((0, 0, drop)) for p in rail], radius, M['warning'], M)
platform += [kit.cylinder('Platform rail post', (x, y, PZ + .49), .017, 1.02, 'Z', M['warning'], segments=14)
             for x, y in ((PX1 - .05, PY0), ((PX0 + PX1) / 2, PY0), (PX0 + .05, PY0), (PX0, PY1))]
kit.join(platform, 'AccessPlatform')
kit.hmi_pedestal('Operator panel', (ext['x_rear'] + .3, -.70, 0), (ext['x_rear'] + .3, -.70, 1.42), M)
kit.bake_linear()

# Start-up: screw and roll turns follow the steady line ratios (8 screw turns per chill-roll turn of 1.257 m).
SCREW_PER_M, CHILL_PER_M = TURNS['screw'] / TRAVEL, 1000 / (math.pi * CHILL_D)
WIND = 3.0                                           # metres of film wound during the winding step (compressed growth)
INDEX_M = 1.0                                        # metres of film the line runs while the turret indexes (about 6 s)
STARTUP, CONTROLS = kit.startup(
    ['예열과 온도 안정화가 끝난 모형입니다. 칠 롤에 필름을 밀착시킨 뒤 두께 측정과 트림, 댄서, 터릿 권취 순서로 살펴보세요.',
     'The model starts after warm-up and soaking. Follow film pinning on the chill roll, gauging, trimming, dancer travel and turret winding.'],
    [kit.step('screw', ['압출 시작 · 스크류 회전', 'Start extruding · screw'],
              ['스크류를 돌려 용융 커튼을 평다이에서 에어 갭을 지나 칠 롤 위 착지선까지 내려보내세요.',
               'Turn the screw to let the melt curtain fall from the flat die through the air gap onto the landing line of '
               'the chill roll.'],
              once=True, spin={'screw': [round(S_LAND * SCREW_PER_M, 4), 0]}, thread=[0, S_LAND]),
     kit.step('nip', ['에어 나이프 접근 · 실린더', 'Bring in the air knife · cylinders'],
              ['커튼이 칠 롤에 닿았습니다. 실린더로 에어 나이프를 밀어 넣어 착지선에서 커튼을 롤에 밀착시키세요. 밀착이 약하면 필름과 롤 '
               '사이에 공기가 갇혀 냉각이 고르지 않습니다.',
               'The curtain touches the chill roll. Push the air knife in with the cylinders to pin it on the landing line; '
               'weak pinning traps air between film and roll and cools it unevenly.'],
              needs=['screw'], move='nip'),
     kit.step('roll', ['롤 이송', 'Draw with the rolls'],
              ['커튼이 칠 롤에 밀착되었습니다. 롤을 돌려 필름을 2·3번 롤, 두께 측정, 트림, 댄서를 거쳐 권취기까지 보내세요. 이송이 시작되면 '
               '에어 나이프를 뺄 수 없습니다.',
               'The curtain is pinned. Run the rolls to draw the film over the second and third rolls, gauge, trim and dancer '
               'to the winder; the air knife stays in once drawing starts.'],
              needs=['nip'], locks=['nip'], once=True, thread=[S_LAND, S_END],
              spin={'roll': [round((S_END - S_LAND) * CHILL_PER_M, 4), 0], 'screw': [round((S_END - S_LAND) * SCREW_PER_M, 4), 0]}),
     kit.step('tension', ['권취 장력 걸기 · 댄서', 'Take up the tension · dancer'],
              ['필름이 권취 코어에 닿았습니다. 권취기를 천천히 돌려 늘어진 필름을 감으세요. 장력이 생기면 댄서 롤이 하한 스토퍼에서 작동 '
               '위치까지 25 mm 올라오고, 필름 루프가 그만큼 짧아집니다. 이후에는 댄서 위치 센서가 권취 속도를 보정해 이 위치를 유지하며, '
               '장력이 변하면 댄서가 오르내려 받아냅니다.',
               'The film has reached the winder core. Turn the winder slowly to take up the slack. As the tension builds, the '
               'dancer roll rises 25 mm from its lower stops to the working position and the film loop shortens with it. From '
               'then on the dancer position sensor trims the winder speed to hold that position, and the dancer rises or falls '
               'to absorb tension changes.'],
              needs=['roll'], move='dancer', morph='dancer', spin={'winder': [round(TAKE_UP * 1000 / (math.pi * CORE_D), 4), 0]}),
     kit.step('winder', ['권취 시작', 'Start winding'],
              ['댄서가 작동 위치에 섰습니다. 권취기를 돌려 감으세요. 모형은 76 mm 코어에서 200 mm 권취 롤까지를 압축해 보여줍니다.',
               'The dancer stands at its working position. Turn the winder to wind the film; the model compresses the growth '
               'from the 76 mm core to a 200 mm roll.'],
              needs=['tension'], locks=['tension'], once=True,
              spin={'winder': [round(WIND * 1000 / (math.pi * (CORE_D + WOUND_D) / 2), 4), 0], 'roll': [round(WIND * CHILL_PER_M, 4), 0],
                    'screw': [round(WIND * SCREW_PER_M, 4), 0]},
              wind={'node': 'Winder_body', 'core': round(CORE_D / WOUND_D, 4)}),
     kit.step('turret', ['권취 교체 · 터릿 180° 인덱싱', 'Change the roll · turret 180° index'],
              ['권취 롤이 찼습니다. 라인을 멈추지 않고 터릿을 180° 돌려, 다 감긴 롤은 아래로 돌아 대기 위치로 가고 빈 코어는 위로 넘어와 권취 '
               '위치에 서게 하세요. 실제 권취기는 이때 새 코어에 필름을 붙이고 잘라 넘깁니다. 모형은 절단·전사를 생략하므로 필름 끝은 새 '
               '코어 위에서 기다립니다.',
               'The roll is full. Without stopping the line, index the turret 180°: the full roll swings down to the standby '
               'position and the empty core comes over the top to the winding position. A real winder now lays the film onto '
               'the new core and cuts it; the model leaves out the cut and transfer, so the film end waits above the new core.'],
              needs=['winder'], locks=['winder'], once=True, move='turret',
              spin={'roll': [round(INDEX_M * CHILL_PER_M, 4), 0], 'screw': [round(INDEX_M * SCREW_PER_M, 4), 0],
                    'winder': [round(INDEX_M * 1000 / (math.pi * WOUND_D), 4), 0]})],
    ['기동 완료 · "자동 공정으로 돌아가기"를 누른 뒤 "재생"을 누르면 정상 운전(10 m/min)을 재생합니다.',
     'Start-up complete. Choose "Return to cycle" then "Play" to see steady running at 10 m/min.'],
    LOOP, pinned={'nip': 1, 'dancer': 1, 'turret': 0})
X_LAST = X_WIND + .62                               # downstream end of the turret base with its control box
centre = [(ext['x_rear'] + X_LAST) / 2, 1.06, 0]
META = {
    'id': 'castfilm', 'duration': LOOP, 'frames': [0, FRAMES],
    'poster': 'assets/equipment/castfilm-motion-poster.png', 'model': 'assets/equipment/castfilm-motion.glb',
    'center': centre, 'span': [X_LAST - ext['x_rear'] + .5, 2.6], 'zoom': [.7, 12],
    'controls': CONTROLS, 'startup': STARTUP,
    'views': [{'key': 'all', 'label': ['전체 라인', 'Whole line'], 'center': centre, 'zoom': 1},
              kit.camera_view('screw', ['스크류·배럴 단면', 'Screw & barrel cutaway'], (-1.0, 0, AX), (1.2, -6.0, 5.2), 3.4),
              kit.camera_view('chill', ['다이·에어 갭·칠 롤', 'Die, air gap & chill roll'], (X_C + .08, 0, Z_C + .03), (4.4, -6.6, 1.9), 3.5),
              kit.camera_view('finish', ['게이지·트림·권취', 'Gauge, trim & winder'], (X_TRIM + .3, 0, Z_EXIT - .2), (1.5, -6.0, 2.5), 3)],
    'heat': {'input': 'process', 'reference': 'process',
             'title': ['배럴·다이 존 온도 (입력한 설정값)', 'Barrel and die zone temperatures (entered set points)'],
             'note': kit.PROCESS_HEAT_NOTE, 'scale_labels': {'melt': ['배럴·다이', 'Barrel & die'], 'tool': ['칠 롤', 'Chill roll']},
             'zones': kit.extruder_heat(ext, ['zone1', 'zone2', 'zone3'])
             + [kit.heat_box('die', 'die', ['평다이', 'Flat die'], (X_LIP - .066, -.262, Z_LIP + .024), (X_LIP + .066, .262, Z_LIP + DIE_H + .003), half=False),
                kit.heat_roll_ends('chill', 'chillTop', ['칠 롤', 'Chill roll'], X_C, Z_C, R1 + .004, FACE)]},
    'stages': [['공급·용융', 'Feed & melt'], ['에어 갭·칠 롤 고정', 'Air gap & pinning'], ['냉각·두께 측정', 'Cool & gauge'],
               ['트림·권취', 'Trim & wind']],
    'turns': TURNS,
    'study': {'rpm': round(RPM['screw'], 1), 'speed': LINE_SPEED, 'diameter': CHILL_D},
    'teaching': {'time_scale': 1, 'line_speed_m_min': LINE_SPEED, 'air_gap_mm': AIR_GAP * 1000, 'landing_deg': LAND,
                 'rpm': {key: round(value, 3) for key, value in RPM.items()},
                 'roll_mm': {'chill': CHILL_D, 'second': SECOND_D, 'third': THIRD_D, 'guide': GUIDE_D, 'winder_now': WOUND_D,
                             'core': CORE_D},
                 'dancer': {'arm_mm': ARM * 1000, 'swing_deg': round(math.degrees(DANCER_SWING), 3),
                            'rise_mm': round(ARM * math.sin(DANCER_SWING) * 1000, 2), 'take_up_mm': round(TAKE_UP * 1000, 2)},
                 'turret': {'spindle_spacing_mm': SPACING * 1000, 'index_deg': 180, 'index_film_m': INDEX_M},
                 'loop_note': 'Real time: the 400 mm chill roll turns once per loop and the 200 mm rolls twice; one surface speed.'},
    'spec': {'basis': 'Pack B grade C teaching values; brand-neutral; not an OEM drawing or PHA setting',
             'screw_d_mm': 45, 'l_d': 30, 'die_width_mm': 500, 'air_gap_mm': 80, 'rolls_mm': '400 / 200 / 200, face 600',
             'pinning': 'air knife 550 mm', 'air_knife_retract_mm': OPEN * 1000, 'air_knife_cylinders': 2, 'chill_wrap_deg': 180, 'gauge': 'traversing O-frame 700 mm', 'edge_trim': True,
             'winder': '76 mm core to 500 mm on a two-spindle turret, with a dancer',
             'dancer': {'type': 'pivot arm with the roll in a film loop, position sensor on the pivot shaft, rubber lower stops',
                        'arm_mm': ARM * 1000, 'threading_to_working_deg': round(math.degrees(DANCER_SWING), 3),
                        'control': 'the position sensor trims the winder speed to hold the working position',
                        'grade': 'C teaching values; not an OEM drawing'},
             'turret': {'type': 'two spindles on two turret arms, index gear motor', 'spindle_spacing_mm': SPACING * 1000,
                        'index_deg': 180, 'transfer': 'cut and transfer to the new core not modelled',
                        'grade': 'C teaching values; not an OEM drawing'},
             'sources': 'output/research/pha-equipment-realism-20261017/pack-b-answer-notes.md'},
}

kit.floor('Floor', ext['x_rear'] - .3, X_WIND + .7, -.9, 1.45, M)
kit.publish(OUT, META, round(FRAMES * .4), 'chill', 'Teaching rig; Pack B teaching dimensions, no OEM drawing, chill-roll temperature or pinning setting.',
            [nip, dancer, turret_carrier], keys=film_keys)
lines.write_manifest()
print('CASTFILM_EXPORT_OK', flush=True)
