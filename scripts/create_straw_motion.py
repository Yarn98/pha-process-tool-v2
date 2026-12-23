"""Real-scale four-lane drinking-straw extrusion line (brand-neutral teaching model).

blender -b --factory-startup --python scripts/create_straw_motion.py

Pack B straw line (grade C teaching values, output/research/pha-equipment-realism-20261017/
pack-b-answer-notes.md):
- D50 33D single-screw extruder, shaft 1000 mm high, three barrel zones and a water-cooled feed throat;
- a 150 x 200 mm tube head with four outlets at 40 mm pitch, mandrel air and centring bolts;
- an 800 mm vacuum sizing tank (optional on real lines) and a 4000 x 300 x 120 mm stainless cooling bath with three
  guide pulleys, an air wipe and an optional laser diameter gauge;
- a belt haul-off with 400 mm contact and 80 mm belts, one belt pair per two lanes (one 80 mm pair cannot span four
  lanes at 40 mm pitch), and a 120 mm rotary cutter with one knife (one cut per revolution);
- straws 6 mm OD x 0.25 mm wall, cut to 200 mm, falling down a chute into a collection bin.
The model runs in real time: 12 m/min, 60 straws/min per lane (240/min for four lanes). One 5 s loop holds five cuts,
five cutter turns, four 80 mm haul-off pulley turns and eight 40 mm guide-pulley turns (both within 0.6 %), and five
turns of a 60 rpm teaching screw speed.

For the start-up sequence both upper belts ride a carriage on two guide columns that two pneumatic cylinders (one per
belt pair) lower onto the lanes (40 mm lift for threading), and the lanes are built in 150 mm segments tagged with their
distance from the die so the player can grow them out of the head.

It replaces the borrowed Straw Optimizer v2 rig; that snapshot stays in assets/equipment/sources for provenance.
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
import create_line_models as lines  # noqa: E402  (control schema and equipment-models.js writer)

OUT = ROOT / 'assets/equipment'
TAU = math.tau
FPS = 24
LINE_SPEED = 12.0                    # m/min
CUT = .2                             # straw length, m
LOOP = 5.0                           # s: five cuts per lane
FRAMES = round(LOOP * FPS)
TRAVEL = LINE_SPEED / 60 * LOOP      # 1.0 m of straw per loop
PULLEY_D, GUIDE_D, KNIFE_D = 80.0, 40.0, 120.0     # mm
RPM = {'screw': 60.0, 'haul': 1000 * LINE_SPEED / (math.pi * PULLEY_D), 'guide': 1000 * LINE_SPEED / (math.pi * GUIDE_D),
       'cutter': LINE_SPEED / CUT}   # one knife: one cut per revolution
TURNS = {'screw': 5, 'haul': 4, 'guide': 8, 'cutter': 5}   # whole turns per loop
for _key, _turns in TURNS.items():
    _exact = RPM[_key] * LOOP / 60
    assert abs(_turns - _exact) / _exact < .006, (_key, _exact)

D, AX = .05, 1.00
LANES = (-.06, -.02, .02, .06)       # four lanes at 40 mm pitch; lane 1 on the operator side (-Y)
STRAW_R, STRAW_IN = .003, .00275     # 6 mm OD, 0.25 mm wall
ADAPTER = (0.0, .15)
HEAD = (.15, .35)                    # tube head 150 mm diameter x 200 mm
HEAD_R = .075
TIP = HEAD[1] + .028                 # outlet face of the die tips
VAC = (.50, 1.30)                    # vacuum sizing tank, 800 mm
BATH = (1.45, 5.45)                  # cooling bath, 4000 mm
WATER = AX + .03                     # water surface 30 mm above the straws
BATH_FLOOR = WATER - .12             # 120 mm deep
GUIDES = (2.45, 3.45, 4.45)
WIPE_X, GAUGE_X = 5.56, 5.80
HAUL = (6.10, 6.50)                  # 400 mm belt contact
PULLEY_R, GUIDE_R, KNIFE_R = PULLEY_D / 2000, GUIDE_D / 2000, KNIFE_D / 2000
BELTS = (-.042, .042)                # two 80 mm belt pairs, each gripping two lanes
CUT_X = 6.95                         # rotary cutter axis
ROTOR_Z = AX - STRAW_R - .001 + KNIFE_R      # the knife tip passes 1 mm below the straws
TRAY_END, CHUTE_END = CUT_X + .40, (CUT_X + .85, .66)
END = CUT_X + 1.20

kit.reset_scene('PHA straw extrusion line')
sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 0, FRAMES
M = kit.palette()
M['water'] = kit.material('Water / warm bath', '#5E9EA6', 0, .05, alpha=.3)
M['belt'] = kit.material('Rubber / haul-off belt', '#2B2D2F', 0, .75)
M['straw'] = kit.material('Polymer / straw', '#E3DCC2', 0, .38)
M['tote'] = kit.material('Plastic / blue tote', '#3F6FA3', 0, .5)


def fan(name, x, y, mats, r=.11):
    """Air-wipe blower on a base plate with rubber feet, motor toward the line. Returns (parts, outlet point)."""
    z = r + .10
    parts = kit.radial_blower(name, x, y, z, mats, r=r)
    parts += [kit.box(name + ' base plate', (x, y - .06, .075), (r * 2.6, r * 3.0, .02), mats['paint_dark'], bevel=.004),
              kit.box(name + ' saddle', (x, y, .10), (r * 1.5, r * .8, .05), mats['paint_dark'], bevel=.003),
              kit.box(name + ' motor saddle', (x, y - r * 1.05, (z - r * .55 + .085) / 2), (r * .8, r * .6, z - r * .55 - .085), mats['paint_dark'], bevel=.003),
              kit.cylinder(name + ' outlet spigot', (x + r * .5, y, z + r * 1.25 + .025), .024, .06, 'Z', mats['steel'], segments=20)]
    parts += [kit.cylinder(name + ' mount', (x + dx * r, y - .06 + dy * r, .033), .024, .066, 'Z', mats['rubber'], segments=14) for dx in (-1, 1) for dy in (-1.2, 1.2)]
    return parts, Vector((x + r * .5, y, z + r * 1.25 + .05))


ext = kit.single_screw_extruder('Extruder', D, 33, ADAPTER[0], AX, M, FRAMES, TURNS['screw'], zones=3)   # zone1-zone3

# Adapter with screen changer and melt sensors, then the four-outlet tube head with mandrel air
HX = (HEAD[0] + HEAD[1]) / 2
head = [kit.cylinder('Adapter', ((ADAPTER[0] + ADAPTER[1]) / 2, 0, AX), .06, ADAPTER[1] - ADAPTER[0], 'X', M['steel'], segments=40),
        kit.heater_band('Adapter heater', .04, .061, .04, M['heater'], M['ceramic'], (0, AX)),
        kit.cylinder('Melt pressure sensor', (.05, 0, AX + .09), .006, .06, 'Z', M['stainless'], segments=14),
        kit.cylinder('Melt pressure head', (.05, 0, AX + .13), .014, .03, 'Z', M['stainless'], segments=20),
        kit.cable('Melt pressure lead', [(.05, 0, AX + .145), (.045, .02, AX + .20), (.10, .11, AX + .12), (.18, .13, AX + .02)], M['cable'], .004),
        kit.cylinder('Melt temperature probe', (.135, 0, AX + .085), .004, .05, 'Z', M['copper'], segments=12)]
# Slide-plate screen changer: the hydraulic cylinder on tie rods pushes the plate across the melt channel
head += [kit.box('Screen changer plate', (.10, 0, AX), (.035, .32, .14), M['steel_dark'], bevel=.004),
         kit.box('Screen changer flange', (.10, -.168, AX), (.075, .016, .14), M['steel'], bevel=.003),
         kit.cylinder('Screen changer rod', (.10, -.225, AX), .013, .11, 'Y', M['chrome'], segments=20),
         kit.cylinder('Screen changer cylinder', (.10, -.345, AX), .033, .13, 'Y', M['paint_accent'], segments=28)]
head += [kit.box('Screen changer cylinder cap', (.10, y, AX), (.080, .024, .080), M['steel_dark'], bevel=.004) for y in (-.276, -.414)]
head += [kit.cylinder('Screen changer tie rod', (.10 + dx, -.29, AX + dz), .005, .26, 'Y', M['steel'], segments=10) for dx in (-.031, .031) for dz in (-.031, .031)]
for y, end in ((-.276, -.19), (-.414, -.26)):           # hoses drop to bulkhead fittings in the machine base
    head += [kit.cylinder('Screen changer port', (.10, y, AX - .047), .008, .016, 'Z', M['brass'], segments=12),
             kit.cylinder('Screen changer bulkhead', (-.03, end, ext['frame_top'] + .010), .013, .024, 'Z', M['brass'], segments=12),
             kit.cable('Screen changer hose', [(.10, y, AX - .055), (.09, y, AX - .13), (-.02, end - .02, AX - .16), (-.03, end, ext['frame_top'] + .02)], M['rubber'], .007)]
head += [kit.cylinder('Tube head body', (HX, 0, AX), HEAD_R, HEAD[1] - HEAD[0], 'X', M['steel'], segments=48),
         kit.cylinder('Tube head face plate', (HEAD[1] + .006, 0, AX), HEAD_R - .004, .012, 'X', M['steel_dark'], segments=48),
         *kit.stand('Tube head support', HX, HX, -.09, .09, AX - .120, M, tie=.25),
         kit.box('Tube head saddle', (HX, 0, AX - .111), (.06, .14, .018), M['steel'], bevel=.002),
         kit.box('Tube head terminal box', (HX, .150, AX - .03), (.18, .06, .10), M['paint_mid'], bevel=.005),
         kit.box('Tube head terminal bracket', (HX, .118, AX - .10), (.05, .010, .10), M['paint_dark'], bevel=.002),
         kit.decal('hot', (HEAD[0] + .010, -.0755, AX), .046, ((1, 0, 0), (0, 0, 1)))]
# Mandrel air: filter-regulator on a floor post, one needle valve per lane on the head
AIR = (HEAD[0] + .05, .30)
head += [kit.box('Mandrel air manifold', (AIR[0], 0, AX + HEAD_R + .022), (.03, .16, .02), M['brass'], bevel=.002),
         kit.box('Mandrel air post', (AIR[0], AIR[1] + .05, .60), (.035, .035, 1.20), M['paint_dark'], bevel=.003),
         kit.box('Mandrel air post foot', (AIR[0], AIR[1] + .05, .007), (.18, .18, .014), M['paint_dark'], bevel=.003),
         kit.box('Mandrel air regulator', (AIR[0], AIR[1], AX + .16), (.066, .070, .060), M['paint_mid'], bevel=.005),
         kit.cylinder('Mandrel air regulator knob', (AIR[0], AIR[1], AX + .21), .022, .040, 'Z', M['black'], segments=20),
         kit.cylinder('Mandrel air filter bowl', (AIR[0], AIR[1], AX + .095), .024, .070, 'Z', M['smoked'], segments=20),
         kit.cylinder('Mandrel air gauge', (AIR[0], AIR[1] - .043, AX + .16), .026, .016, 'Y', M['black'], segments=24),
         kit.decal('gauge_bar', (AIR[0], AIR[1] - .0512, AX + .16), .047),
         kit.hose('Mandrel air line', (AIR[0] - .034, AIR[1], AX + .16), (AIR[0], .08, AX + HEAD_R + .022), .006, M['hose_blue'], sag=.01, bulge=(-.03, 0, 0)),
         kit.cylinder('Mandrel air bulkhead', (ADAPTER[0] + .040, .25, .66), .012, .024, 'X', M['brass'], segments=12),
         kit.cable('Mandrel air supply', [(AIR[0] + .034, AIR[1], AX + .16), (AIR[0] + .055, AIR[1], AX + .06), (AIR[0] + .02, AIR[1] - .01, .85), (AIR[0] - .09, .26, .69), (ADAPTER[0] + .05, .25, .66)], M['hose_blue'], .006)]
for x in (HEAD[0] + .04, HEAD[0] + .10, HEAD[0] + .16):
    head.append(kit.heater_band('Tube head heater', x, HEAD_R + .001, .05, M['heater'], M['ceramic'], (0, AX), angle=math.pi * .26, lead=(x, .150, AX + .02)))
for y in LANES:
    head += [kit.cylinder('Die tip', (HEAD[1] + .021, y, AX), .009, .018, 'X', M['steel_dark'], radius2=.005, segments=24),
             kit.cylinder('Mandrel air fitting', (AIR[0], y, AX + HEAD_R + .006), .004, .012, 'Z', M['brass'], segments=12),
             kit.cylinder('Mandrel air needle valve', (AIR[0], y, AX + HEAD_R + .042), .0075, .020, 'Z', M['black'], segments=12)]
for i in range(8):
    a = TAU * (i + .5) / 8
    head.append(kit.cap_screw('Die centring bolt', (HEAD[1] + .012, .062 * math.cos(a), AX + .062 * math.sin(a)), 'X', .007, 1, M['steel']))
kit.join(head, 'AdapterAndTubeHead')


def tank(name, x0, x1, floor_z, wall_top, lid=None):
    """Stainless water tank across the lanes (300 mm wide) in a drip tray on a welded stand."""
    xc, length = (x0 + x1) / 2, x1 - x0
    parts = [kit.box(name + ' floor', (xc, 0, floor_z), (length, .30, .003), M['stainless'], bevel=0),
             kit.box(name + ' water', (xc, 0, (floor_z + WATER) / 2), (length - .01, .294, WATER - floor_z), M['water'], bevel=0),
             kit.box(name + ' drip tray', (xc, 0, floor_z - .0075), (length + .09, .42, .012), M['stainless'], bevel=.003)]
    for y in (-.151, .151):
        parts.append(kit.box(name + ' wall', (xc, y, (floor_z + wall_top) / 2), (length, .003, wall_top - floor_z), M['stainless'], bevel=0))
        parts.append(kit.box(name + ' rim', (xc, y * 1.05, wall_top - .003), (length + .01, .022, .006), M['stainless'], bevel=.001))
    for x in (x0, x1):
        parts.append(kit.box(name + ' end', (x, 0, (floor_z + wall_top) / 2), (.004, .30, wall_top - floor_z), M['stainless'], bevel=0))
        parts.append(kit.box(name + ' lane seal', (x, 0, AX), (.016, .20, .045), M['rubber'], bevel=.002))
    if lid:
        parts.append(kit.box(name + ' lid', (xc, 0, wall_top + .003), (length, .30, .006), M[lid], bevel=0))
    return parts + kit.stand(name + ' stand', x0 + .10, x1 - .10, -.165, .165, floor_z - .0135, M, bays=max(1, round(length / 1.35)))


# Vacuum sizing tank: sizing plates hold the OD while the vacuum draws the soft tube onto them; clamped clear lid.
VX, VTOP = (VAC[0] + VAC[1]) / 2, AX + .10
vac = tank('Vacuum tank', VAC[0], VAC[1], AX - .12, VTOP, lid='smoked')
for x in (VAC[0] + .03, VAC[0] + .26, VAC[0] + .52):
    vac.append(kit.box('Sizing plate', (x, 0, AX - .02), (.008, .24, .16), M['brass'], bevel=.001))
    for y in LANES:
        vac.append(kit.ring('Sizing sleeve', x - .012, x + .012, STRAW_R + .0002, STRAW_R + .004, (y, AX), M['brass'], segments=16))
for x in (VAC[0] + .06, VX, VAC[1] - .06):              # toggle clamps in front, hinges behind
    vac += [kit.box('Lid clamp', (x, -.165, VTOP - .012), (.028, .012, .050), M['steel_dark'], bevel=.003),
            kit.box('Lid clamp hook', (x, -.152, VTOP + .011), (.022, .036, .008), M['steel'], bevel=.002),
            kit.cylinder('Lid hinge', (x, .160, VTOP + .006), .007, .07, 'X', M['steel'], segments=12)]
vac += [kit.box('Pump shelf', (VX, 0, .2125), (VAC[1] - VAC[0] - .20, .36, .02), M['paint_mid'], bevel=.003),
        kit.vacuum_pump('Vacuum pump', VX, .02, M, z=.2225),
        kit.cable('Vacuum line', [(VX + .055, .02, .53), (VX + .05, .09, .68), (VX - .02, .265, .84), (VX - .08, .27, AX), (VX - .10, .165, AX + .065)], M['rubber'], .014),
        kit.cylinder('Vacuum fitting', (VX - .10, .163, AX + .065), .020, .022, 'Y', M['brass'], segments=18),
        kit.cylinder('Vacuum gauge', (VAC[1] - .14, -.161, AX + .02), .032, .016, 'Y', M['black'], segments=26),
        kit.decal('gauge_bar', (VAC[1] - .14, -.1692, AX + .02), .058),
        kit.decal('plate_line', (VAC[0] + .16, -.1528, AX - .03), .10)]
kit.join(vac, 'VacuumSizingTank')

# Cooling bath: warm water (the CB0400A source gives 70-75 C), three guide pulleys under the lanes, air wipe at exit
BX = (BATH[0] + BATH[1]) / 2
bath = tank('Cooling bath', BATH[0], BATH[1], BATH_FLOOR, AX + .05)
heater, warm, back = kit.water_unit('Bath temperature control unit', BX - .15, .66, M)
FEED_IN, FEED_OUT = (BX - .85, .160, AX - .02), (BX + .60, .160, BATH_FLOOR + .035)
bath += [heater, kit.hose('Bath supply', warm, FEED_IN, .014, M['hose_red'], sag=-.07), kit.hose('Bath return', back, FEED_OUT, .014, M['hose_blue'], sag=-.07),
         *[kit.cylinder('Bath hose fitting', p, .018, .020, 'Y', M['brass'], segments=16) for p in (FEED_IN, FEED_OUT)],
         *kit.pipe_run('Bath drain', [(BATH[1] - .24, .15, BATH_FLOOR + .02), (BATH[1] - .24, .28, BATH_FLOOR + .02), (BATH[1] - .24, .28, .06)], .014, M['stainless'], M, clamps=1),
         *kit.ball_valve('Bath drain valve', (BATH[1] - .24, .28, .52), .013, 'Z', M),
         kit.cylinder('Bath thermometer well', (BATH[0] + .25, .12, WATER + .01), .004, .05, 'Z', M['stainless'], segments=12),
         kit.cylinder('Bath thermometer', (BX, -.161, AX - .02), .032, .016, 'Y', M['black'], segments=26),
         kit.decal('gauge_c', (BX, -.1692, AX - .02), .058),
         kit.decal('plate_line', (BATH[0] + .30, -.1528, AX - .02), .10)]
for x in [(a + b) / 2 for a, b in zip((BATH[0],) + GUIDES, GUIDES + (BATH[1],))]:     # combs keep the 40 mm lane pitch
    bath.append(kit.box('Lane spacer comb', (x, 0, AX + STRAW_R + .005), (.006, .20, .01), M['stainless'], bevel=0))
    bath += [kit.box('Lane comb hanger', (x, y, AX + .032), (.012, .004, .054), M['stainless'], bevel=0) for y in (-.100, .100)]
    bath.append(kit.box('Lane comb bridge', (x, 0, AX + .056), (.022, .318, .006), M['stainless'], bevel=.001))
TABLE = AX - .125                                       # upper face of the measuring table that carries air wipe and gauge
bath += [kit.box('Air wipe upper', (WIPE_X, 0, AX + .025), (.04, .22, .03), M['steel'], bevel=.003),
         kit.box('Air wipe lower', (WIPE_X, 0, AX - .025), (.04, .22, .03), M['steel'], bevel=.003)]
for y in (-.095, .095):
    bath += [kit.cylinder('Air wipe column', (WIPE_X, y, (TABLE + AX + .06) / 2), .007, AX + .06 - TABLE, 'Z', M['chrome'], segments=14),
             kit.cylinder('Air wipe clamp knob', (WIPE_X, y, AX + .062), .012, .016, 'Z', M['black'], segments=12)]
blower, outlet = fan('Air wipe blower', WIPE_X + .10, .56, M)
bath += blower
for z, reach in ((AX + .025, .22), (AX - .025, .16)):
    bath += [kit.cylinder('Air wipe spigot', (WIPE_X, .120, z), .013, .03, 'Y', M['brass'], segments=16),
             kit.cable('Air wipe line', [outlet, outlet + Vector((0, -.02, .22)), (WIPE_X + .03, .13 + reach, z - .02), (WIPE_X, .132, z)], M['rubber'], .015)]
kit.join(bath, 'CoolingBath')
for i, x in enumerate(GUIDES):
    kit.roll('BathGuidePulley%d' % (i + 1), x, AX - STRAW_R - GUIDE_R, GUIDE_R, .18, M, 'haul', TURNS['guide'], FRAMES, 1,
             mat=M['stainless'], joint=False)

# Laser diameter gauge (optional on real lines): O-frame round the lanes with emitter and receiver heads
gauge = [kit.box('Gauge frame top', (GAUGE_X, 0, AX + .11), (.05, .32, .03), M['paint'], bevel=.004),
         kit.box('Gauge frame bottom', (GAUGE_X, 0, AX - .11), (.05, .32, .03), M['paint'], bevel=.004),
         kit.box('Gauge emitter', (GAUGE_X, 0, AX + .07), (.06, .22, .05), M['steel_dark'], bevel=.004),
         kit.box('Gauge receiver', (GAUGE_X, 0, AX - .07), (.06, .22, .05), M['steel_dark'], bevel=.004),
         kit.box('Gauge emitter window', (GAUGE_X, 0, AX + .0445), (.018, .18, .002), M['smoked'], bevel=0),
         kit.box('Gauge receiver window', (GAUGE_X, 0, AX - .0445), (.018, .18, .002), M['smoked'], bevel=0),
         kit.box('Gauge display bracket', (GAUGE_X, -.10, AX + .135), (.03, .03, .03), M['steel_dark'], bevel=.002),
         kit.box('Gauge display housing', (GAUGE_X, -.10, AX + .195), (.14, .06, .10), M['paint_dark'], bevel=.006),
         kit.box('Gauge display', (GAUGE_X, -.1315, AX + .200), (.11, .003, .06), M['screen'], bevel=0),
         kit.cable('Gauge cable', [(GAUGE_X, .10, AX + .125), (GAUGE_X, .13, AX + .17), (GAUGE_X, .22, AX + .05), (GAUGE_X, .20, TABLE - .05), (GAUGE_X, .155, .22)], M['cable'], .005)]
for y in (-.15, .15):
    gauge.append(kit.box('Gauge frame side', (GAUGE_X, y, AX), (.05, .02, .25), M['paint'], bevel=.003))
gauge.append(kit.box('Measuring table', ((WIPE_X + GAUGE_X) / 2 + .01, 0, TABLE - .006), (.36, .36, .012), M['stainless'], bevel=.002))
gauge += kit.stand('Gauge stand', WIPE_X - .01, GAUGE_X + .03, -.13, .13, TABLE - .012, M, front_tie=True)
kit.join(gauge, 'DiameterGauge')

# Belt haul-off: lower and upper belts, two pairs side by side, on drums turning at 1000 v / (pi d)
MID = (HAUL[0] + HAUL[1]) / 2
haul = [kit.box('Haul-off frame', (MID, .02, AX - .30), (.70, .44, .04), M['paint_dark']),
        kit.box('Haul-off housing', (MID, .19, AX), (.70, .02, .52), M['paint'], bevel=.006),
        kit.box('Haul-off cover', (MID, .02, AX + .27), (.72, .40, .022), M['paint'], bevel=.008, segments=2),
        kit.guard_panel('Haul-off guard', HAUL[0] - .1, HAUL[1] + .1, AX - .24, AX + .25, -.15, M, handle=True),
        kit.box('Haul-off gear head', (HAUL[1] - .05, .255, AX), (.14, .11, .26), M['cast'], bevel=.012, segments=2)]
geared = kit.motor('Haul-off gearmotor', (0, 0, 0), .06, .20, 1, M)
geared.rotation_euler.z, geared.location = -math.pi / 2, (HAUL[1] - .05, .43, AX)
haul.append(geared)
haul += [kit.box('Belt cylinder bracket', (MID, y, AX + .2575), (.06, .05, .005), M['steel_dark'], bevel=0) for y in BELTS]
haul += kit.stand('Haul-off stand', HAUL[0] - .10, HAUL[1] + .10, -.15, .19, AX - .32, M, post=.06, front_tie=True)
haul += [kit.decal('plate_line', (MID, -.2005, AX - .30), .055),
         kit.box('Haul-off box post', (HAUL[1] + .02, -.07, AX + .30), (.04, .04, .05), M['paint_dark'], bevel=.003),
         kit.box('Haul-off operator box', (HAUL[1] + .02, -.08, AX + .415), (.17, .09, .19), M['paint'], bevel=.010, segments=2),
         kit.box('Haul-off display bezel', (HAUL[1] + .02, -.127, AX + .445), (.13, .008, .08), M['black'], bevel=.002),
         kit.box('Haul-off display', (HAUL[1] + .02, -.132, AX + .445), (.112, .003, .062), M['screen'], bevel=0),
         kit.box('Haul-off stop plate', (HAUL[1] + .067, -.126, AX + .365), (.042, .004, .042), M['estop_base'], bevel=0)]
haul += [kit.cylinder('Haul-off button', (HAUL[1] - .025 + .046 * k, -.131, AX + .365), .011, .012, 'Y', M[key], segments=16)
         for k, key in enumerate(('lamp_green', 'black', 'estop'))]
GUIDE_X, GUIDE_Y, GUIDE_R = (HAUL[0] + .03, HAUL[1] - .03), .13, .009
for x in GUIDE_X:                                   # the upper belt carriage slides on two rear guide columns
    haul.append(kit.cylinder('Upper belt guide column', (x, GUIDE_Y, AX + .16), GUIDE_R, .20, 'Z', M['chrome'], segments=16))
kit.join(haul, 'HaulOffFrame')
Z_BELT = {'Lower': AX - STRAW_R - PULLEY_R - .002, 'Upper': AX + STRAW_R + PULLEY_R + .002}
upper = []                                          # parts on the upper belt carriage (closed pose)
for side, z in Z_BELT.items():
    runs = []
    for y in BELTS:
        runs += [kit.box('Belt %s top run' % side, ((HAUL[0] + HAUL[1]) / 2, y, z + PULLEY_R + .001), (HAUL[1] - HAUL[0], .08, .003), M['belt'], bevel=0),
                 kit.box('Belt %s bottom run' % side, ((HAUL[0] + HAUL[1]) / 2, y, z - PULLEY_R - .001), (HAUL[1] - HAUL[0], .08, .003), M['belt'], bevel=0)]
    belt = kit.join(runs, 'Belt' + side)
    if side == 'Upper':
        upper.append(belt)
    # Lower drums: their top run moves +X (positive turn about +Y); upper drums: their bottom run moves +X.
    sign = 1 if side == 'Lower' else -1
    for x, end in ((HAUL[0], 'In'), (HAUL[1], 'Out')):
        owner = kit.empty('BeltPulley%s%s' % (side, end), (x, 0, z), group='haul')
        owner.rotation_euler.z = math.pi / 2
        kit.join([kit.cylinder('Pulley drum', (0, 0, 0), PULLEY_R, .18, 'X', M['steel'], segments=32),
                  kit.box('Pulley mark', (0, 0, PULLEY_R * .7), (.182, .012, .012), M['warning'], bevel=0)],
                 'BeltPulley%s%s_body' % (side, end)).parent = owner
        kit.spin(owner, 'haul', TURNS['haul'], FRAMES, sign=sign)
        if side == 'Upper':
            upper.append(owner)
    # Belt cleats on the operator-side pair ride the loop at line speed (50 mm pitch divides the 1 m per loop).
    r, inner = PULLEY_R + .003, 1 if side == 'Lower' else -1
    loop = [Vector((HAUL[0] + (HAUL[1] - HAUL[0]) * i / 16, BELTS[0] - .042, z + inner * r)) for i in range(17)]
    loop += [Vector((HAUL[1] + r * math.sin(a), BELTS[0] - .042, z + inner * r * math.cos(a))) for a in [math.pi * i / 10 for i in range(1, 10)]]
    loop += [Vector((HAUL[1] - (HAUL[1] - HAUL[0]) * i / 16, BELTS[0] - .042, z - inner * r)) for i in range(17)]
    loop += [Vector((HAUL[0] - r * math.sin(a), BELTS[0] - .042, z - inner * r * math.cos(a))) for a in [math.pi * i / 10 for i in range(1, 11)]]
    kit.ride('BeltCleat' + side, loop, math.ceil(kit.path_length(loop) / .05), .05, TRAVEL, M['warning'], .004, FRAMES, group='haul')
    if side == 'Upper':
        upper += [obj for obj in sc.objects if obj.name.startswith('BeltCleatUpper')]
# Upper belt carriage: frame bars on the drum axles, a pressure beam and guide bushings carry both upper belts, their
# drums and cleats. One pneumatic cylinder over each belt pair pushes the beam down; for threading it stands 40 mm higher.
BEAM_Z = Z_BELT['Upper'] + PULLEY_R + .016           # pressure beam centre, 13.5 mm above the upper belts' top runs
upper += [kit.box('Upper belt frame bar', ((HAUL[0] + HAUL[1]) / 2, y, Z_BELT['Upper']), (HAUL[1] - HAUL[0] + .04, .008, .026),
                  M['steel'], bevel=.002) for y in (-.098, .098)]
# The beam is bored where the guide columns pass through it inside the bushings (1 mm clearance on the column).
beam = kit.box('Upper belt pressure beam', ((HAUL[0] + HAUL[1]) / 2, .025, BEAM_Z), (HAUL[1] - HAUL[0] - .04, .23, .02), M['paint_accent'], bevel=.003)
kit.subtract(beam, [kit.cylinder('Guide bore', (x, GUIDE_Y, BEAM_Z), GUIDE_R + .001, .04, 'Z', M['paint_accent'], segments=16) for x in GUIDE_X])
upper += [beam]
upper += [kit.ring('Upper belt guide bushing', BEAM_Z - .02, BEAM_Z + .02, GUIDE_R + .0002, .016, (0, 0), M['steel_dark'], segments=16)
          for _ in range(2)]
for bushing, x in zip(upper[-2:], GUIDE_X):
    bushing.rotation_euler.y = -math.pi / 2         # ring axis X -> Z
    bushing.location = (x, GUIDE_Y, 0)
bpy.context.view_layer.update()
nip = kit.carrier('UpperBeltCarriage')
kit.mount(upper, nip)
for y in BELTS:
    kit.linked_cylinder('Belt pressure cylinder', ((HAUL[0] + HAUL[1]) / 2, y, AX + .255), ((HAUL[0] + HAUL[1]) / 2, y, AX + .17),
                        ((HAUL[0] + HAUL[1]) / 2, y, BEAM_Z + .01), .018, .007, M, nip, inset=.025)
OPEN = .04
kit.actuate(nip, FRAMES, (0, 0, OPEN))

# Rotary cutter: one knife on a 120 mm rotor above the lanes shears them against a bed knife once per turn.
# The knife points down at frame 0, so it cuts at 0, 1, 2 ... s; its tip moves downstream at the bottom.
rotor = kit.empty('CutterRotor', (CUT_X, 0, ROTOR_Z), group='cutter')
rotor.rotation_euler.z = math.pi / 2              # local X (spin axis) across the line
kit.join([kit.cylinder('Rotor hub', (0, 0, 0), .025, .19, 'X', M['steel'], segments=32),
          kit.box('Fly knife', (0, 0, -(KNIFE_R + .03) / 2), (.17, .004, KNIFE_R - .03), M['chrome'], bevel=0),
          kit.box('Knife holder', (0, .006, -.04), (.17, .008, .03), M['steel_dark'], bevel=.001),
          kit.box('Rotor counterweight', (0, 0, .035), (.17, .024, .02), M['steel_dark'], bevel=.002)], 'CutterRotor_body').parent = rotor
kit.spin(rotor, 'cutter', TURNS['cutter'], FRAMES, sign=-1)
rotor['cut_frames'] = [round(k * FRAMES / TURNS['cutter']) for k in range(TURNS['cutter'])]
COVER = ROTOR_Z + .10
cutter = [kit.box('Bed knife', (CUT_X - .008, 0, AX - STRAW_R - .006), (.012, .17, .012), M['steel_dark'], bevel=.001),
          kit.box('Inlet bushing block', (CUT_X - .05, 0, AX), (.02, .17, .03), M['steel'], bevel=.002),
          kit.box('Cutter bed', (CUT_X, 0, AX - .06), (.22, .27, .09), M['paint'], bevel=.006),
          *kit.machine_base('Cutter base', CUT_X - .15, CUT_X + .15, -.17, .30, AX - .105, M),
          kit.cylinder('Cutter coupling', (CUT_X, .135, ROTOR_Z), .025, .03, 'Y', M['warning'], segments=24),
          kit.box('Cutter servo flange', (CUT_X, .152, ROTOR_Z), (.10, .012, .10), M['steel'], bevel=.002),
          kit.box('Cutter servo motor', (CUT_X, .215, ROTOR_Z), (.088, .115, .088), M['black'], bevel=.008, segments=2),
          kit.box('Cutter servo encoder', (CUT_X, .290, ROTOR_Z), (.080, .036, .080), M['steel_dark'], bevel=.006),
          kit.cylinder('Cutter servo plug', (CUT_X, .262, ROTOR_Z + .052), .012, .024, 'Z', M['steel'], segments=16),
          kit.cable('Cutter servo cable', [(CUT_X, .262, ROTOR_Z + .062), (CUT_X + .02, .28, ROTOR_Z + .11), (CUT_X + .10, .33, ROTOR_Z - .02), (CUT_X + .10, .29, AX - .105)], M['rubber'], .007),
          kit.box('Cutter servo bracket', (CUT_X, .152, (AX - .105 + ROTOR_Z - .05) / 2), (.10, .012, ROTOR_Z - .05 - AX + .105), M['steel'], bevel=.002),
          kit.box('Cutter top cover', (CUT_X, 0, COVER), (.24, .29, .016), M['paint'], bevel=.005),
          kit.guard_panel('Cutter guard', CUT_X - .11, CUT_X + .11, AX - .015, ROTOR_Z + .095, -.134, M, frame=.022),
          kit.cylinder('Cutter guard knob', (CUT_X + .098, -.156, AX + .07), .011, .016, 'Y', M['black'], segments=16)]
for y in (-.105, .105):
    cutter += [kit.box('Rotor bearing block', (CUT_X, y, ROTOR_Z), (.06, .03, .06), M['steel_dark'], bevel=.004),
               kit.box('Rotor bearing post', (CUT_X, y, (AX - .015 + ROTOR_Z - .03) / 2), (.05, .020, ROTOR_Z - .015 - AX), M['steel'], bevel=.002)]
cutter.append(kit.box('Cutter rear wall', (CUT_X, .130, (AX - .015 + ROTOR_Z + .095) / 2), (.22, .006, ROTOR_Z + .11 - AX), M['paint'], bevel=.002))
cutter += [kit.box('Cutter corner post', (CUT_X + dx, y, (AX - .015 + ROTOR_Z + .095) / 2), (.014, .014, ROTOR_Z + .11 - AX), M['paint'], bevel=.002)
           for dx in (-.103, .103) for y in (-.112, .120)]
cutter += [kit.decal('crush', (CUT_X - .045, -.1352, AX - .062), .10), kit.box('Cutter stop plate', (CUT_X + .065, -.137, AX - .062), (.046, .004, .046), M['estop_base'], bevel=0),
           kit.cylinder('Cutter stop', (CUT_X + .065, -.147, AX - .062), .015, .018, 'Y', M['estop'], segments=20)]
for y in LANES:
    cutter.append(kit.ring('Inlet bushing', CUT_X - .062, CUT_X - .038, STRAW_R + .0003, .006, (y, AX), M['brass'], segments=16))
# Exit tray, chute and collection tote; the pieces' path runs STRAW_R + 1.5 mm above the tray and chute plates.
LIFT = STRAW_R + .0015
slope = math.atan2(AX - CHUTE_END[1], CHUTE_END[0] - TRAY_END)
drop = LIFT / math.cos(slope)
# Kit meshes are built around the world origin, so the chute is made there, then tilted and placed.
for part, y, z, size in (('Discharge chute', 0, 0, (.22, .003)), ('Discharge chute lip', -.110, .022, (.003, .045)), ('Discharge chute lip', .110, .022, (.003, .045))):
    chute = kit.box(part, (0, y, z), (math.hypot(CHUTE_END[0] - TRAY_END, AX - CHUTE_END[1]), *size), M['stainless'], bevel=0)
    chute.rotation_euler.y = slope
    chute.location = ((TRAY_END + CHUTE_END[0]) / 2, 0, (AX + CHUTE_END[1]) / 2 - drop)
    cutter.append(chute)
TX = (CUT_X + .02 + TRAY_END) / 2
cutter.append(kit.box('Exit tray', (TX, 0, AX - LIFT), (TRAY_END - CUT_X - .02, .20, .003), M['stainless'], bevel=0))
cutter += [kit.box('Exit tray lip', (TX + .05, y, AX + .010), (TRAY_END - CUT_X - .12, .003, .03), M['stainless'], bevel=0) for y in (-.100, .100)]
cutter += kit.stand('Exit tray stand', TRAY_END - .19, TRAY_END - .035, -.085, .085, AX - LIFT - .002, M, post=.035, front_tie=True)
cutter += [kit.between('Discharge chute strut', (TRAY_END - .035, y, .60), (TRAY_END + .27, y, AX - .27 * math.tan(slope) - drop - .006), .009, M['paint_dark'], segments=12) for y in (-.085, .085)]
# Collection tote on a trolley, with straws already collected lying in loose layers
BIN = (CUT_X + .98, .365)                               # tote centre (x) and floor height
cutter.append(kit.box('Collection tote floor', (BIN[0], 0, BIN[1] - .004), (.42, .42, .008), M['tote'], bevel=0))
for dx, dy, sx, sy in ((-.21, 0, .008, .42), (.21, 0, .008, .42), (0, -.21, .42, .008), (0, .21, .42, .008)):
    cutter += [kit.box('Collection tote wall', (BIN[0] + dx, dy, BIN[1] + .12), (sx, sy, .245), M['tote'], bevel=0),
               kit.box('Collection tote rim', (BIN[0] + dx * 1.02, dy * 1.02, BIN[1] + .238), (sx + .016, sy + .016, .018), M['tote'], bevel=.003),
               kit.box('Trolley rail', (BIN[0] + dx * .86, dy * .86, BIN[1] - .022), (max(sx * .86, .03), max(sy * .86, .03), .028), M['stainless'], bevel=.002)]
cutter.append(kit.box('Trolley shelf', (BIN[0], 0, .165), (.40, .40, .016), M['stainless'], bevel=.003))
for dx in (-.18, .18):
    for dy in (-.18, .18):
        cutter += [kit.box('Trolley post', (BIN[0] + dx, dy, (.11 + BIN[1] - .01) / 2), (.028, .028, BIN[1] - .12), M['stainless'], bevel=.002),
                   kit.box('Trolley castor fork', (BIN[0] + dx, dy, .092), (.040, .034, .044), M['steel'], bevel=.003),
                   kit.cylinder('Trolley castor', (BIN[0] + dx, dy, .042), .042, .026, 'Y', M['rubber'], segments=18)]
cutter.append(kit.tube_path('Trolley handle', [(BIN[0] + .19, -.18, BIN[1] - .03), (BIN[0] + .27, -.18, BIN[1] + .30), (BIN[0] + .28, -.10, BIN[1] + .40), (BIN[0] + .28, .10, BIN[1] + .40), (BIN[0] + .27, .18, BIN[1] + .30),
                                             (BIN[0] + .19, .18, BIN[1] - .03)], .010, M['stainless'], resolution=4, bevel_resolution=2))
for k in range(48):
    pile = kit.ring('Collected straw', -CUT / 2, CUT / 2, STRAW_IN, STRAW_R, (0, 0), M['straw'], segments=8)
    pile.location = (BIN[0] + .08 * math.sin(k * 2.4), -.18 + .023 * (k % 16) + .007 * (k // 16), BIN[1] + STRAW_R + .006 * (k // 16))
    pile.rotation_euler.z = .35 * math.sin(k * 1.7)
    cutter.append(pile)
bpy.context.view_layer.update()                   # the chute and the pile carry object rotations into the join
kit.join(cutter, 'RotaryCutter')

# Straws: continuous hollow lanes from the die tips to the cutter, built in 150 mm segments (all four lanes per segment)
# tagged with their distance from the die so the start-up can grow them; the 200 mm lead past the knife exists only
# until the first cut. Cut pieces leave along the tray and chute.
S_CUT = CUT_X - TIP
S_NIP = HAUL[0] + .08 - TIP                          # fronts 80 mm inside the belts, where they can grip them
S_END = S_CUT + CUT
lanes = (kit.thread_tubes('StrawLanes', [[(TIP, y, AX), (TIP + S_NIP, y, AX)] for y in LANES], STRAW_R, M['straw'], step=.15,
                          r_in=STRAW_IN, segments=16)
         + kit.thread_tubes('StrawLanesDrawn', [[(TIP + S_NIP, y, AX), (CUT_X, y, AX)] for y in LANES], STRAW_R, M['straw'], step=.15,
                            s_from=S_NIP, r_in=STRAW_IN, segments=16))
extra = kit.thread_tubes('StrawLead', [[(CUT_X, y, AX), (CUT_X + CUT, y, AX)] for y in LANES], STRAW_R, M['straw'], step=.1,
                         s_from=S_CUT, extra_from=S_CUT, r_in=STRAW_IN, segments=16)
first = kit.join([kit.ring('First straw', -CUT / 2 + .001, CUT / 2 - .001, STRAW_IN - .0002, STRAW_R - .0001, (y, 0), M['straw'], segments=12)
                  for y in LANES], 'FirstStraws')
first.location = (CUT_X + CUT / 2, 0, AX)
FIRST_PATH = [(CUT_X + CUT / 2, 0, AX), (TRAY_END, 0, AX), (CHUTE_END[0], 0, CHUTE_END[1])]
# A piece's front end leaves the cutter at s = 0 (still uncut, inside the lane's mesh) and its rear end passes the
# knife at s = CUT, on a cut frame; downstream it is a chain of 200 mm pieces. 1 m per loop is five pieces.
for lane, y in enumerate(LANES):
    path = [Vector((CUT_X - CUT / 2, y, AX)), Vector((TRAY_END, y, AX)), Vector((CHUTE_END[0], y, CHUTE_END[1]))]
    length = kit.path_length(path)
    pieces = math.ceil(length / CUT) + 1
    for i in range(pieces):
        piece = kit.ring('CutStraw%d_%02d' % (lane + 1, i), -CUT / 2 + .001, CUT / 2 - .001, STRAW_IN - .0002, STRAW_R - .0001, (0, 0), M['straw'], segments=12)
        piece['motion_group'] = 'flow'
        for frame in range(FRAMES + 1):
            s = (i * CUT + TRAVEL * frame / FRAMES) % (pieces * CUT)
            here = min(s, length)
            ahead, behind = kit.point_at(path, min(here + .005, length)), kit.point_at(path, max(here - .005, 0))
            piece.location = kit.point_at(path, here)
            piece.rotation_euler.y = -math.atan2(ahead.z - behind.z, ahead.x - behind.x)
            piece.scale = (1, 1, 1) if s <= length else (.001, .001, .001)
            piece.keyframe_insert('location', frame=frame)
            piece.keyframe_insert('rotation_euler', index=1, frame=frame)
            piece.keyframe_insert('scale', frame=frame)

# Flow markers: pellets into the throat, melt along the screw channel, marks on the operator-side straw
feed = kit.catmull([(ext['throat_x'], 0, AX + .75), (ext['throat_x'], 0, AX + .35), (ext['throat_x'], 0, AX + .06)], 6)
kit.ride('FeedPellet', feed, 8, kit.path_length(feed) / 8, 2 * kit.path_length(feed), M['pellet'], .005, FRAMES, 'pellet', group='resin')
melt = [Vector((ext['throat_x'], 0, AX + D * .42)), Vector((ADAPTER[0] - .01, 0, AX + D * .42))]
kit.ride('MeltMarker', melt, 12, kit.path_length(melt) / 12, 2 * kit.path_length(melt) / 12, M['polymer_marker'], .006, FRAMES,
         group='resin')
surface = [Vector((TIP + .02, LANES[0] - STRAW_R - .0008, AX)), Vector((CUT_X - .06, LANES[0] - STRAW_R - .0008, AX))]
kit.ride('StrawMark', surface, math.ceil(kit.path_length(surface) / .5), .5, TRAVEL, M['polymer_marker'], .0025, FRAMES)

# Operator station, cabinet and services behind the line
kit.cabinet('Control cabinet', (ext['x_rear'] - .2, .95, 0), (ext['x_rear'] + .7, 1.35, 1.95), M)
kit.stack_light('Stack light', (ext['x_rear'] + .1, 1.15, 1.95), M)
kit.dryer('Resin dryer', ext['throat_x'] + .15, .98, M, ext['hopper_ports'])
kit.plant_services('Plant services', ext['x_rear'] - .3, END + .1, 1.78, M, drops=(2.30, 5.15))
kit.hmi_pedestal('Operator panel', (ext['x_rear'] + .3, -.70, 0), (ext['x_rear'] + .3, -.70, 1.42), M)

kit.bake_linear()
sc.timeline_markers.new('Knife at the bottom: cut', frame=0)

centre = [(ext['x_rear'] + END) / 2, .95, 0]


def zone(key, field, label, ref, base):
    """Heat zone compared with the CB0400A source row at ``ref`` (see equipment-motion.js heatRange)."""
    return {**base(key, field, label), 'ref': ref}


heat_zones = [zone('feed', 'feed', ['공급부 (수냉)', 'Feed throat (water-cooled)'], ['stages', 0],
                   lambda k, f, l: kit.heat_box(k, f, l, (ext['throat_x'] - 1.5 * D, -1.2 * D - .004, AX - 1.2 * D - .003),
                                                (ext['throat_x'] + 1.5 * D, 1.2 * D + .004, AX + 1.2 * D + .003), group='tool', half=False))]
for i, ((x0, x1), name) in enumerate(zip(ext['heaters'], (['고체 이송', 'solid conveying'], ['압축·용융', 'compression/melting'], ['계량', 'metering']))):
    heat_zones.append(zone('Z%d' % (i + 1), 'zone%d' % (i + 1), ['존 %d · %s' % (i + 1, name[0]), 'Zone %d · %s' % (i + 1, name[1])], ['stages', i + 1],
                           lambda k, f, l, x0=x0, x1=x1: kit.heat_band(k, f, l, x0, x1, ext['r_out'] + .012, AX)))
heat_zones += [zone('die', 'die', ['튜브 헤드', 'Tube head'], ['straw', 'die'],
                    lambda k, f, l: kit.heat_band(k, f, l, HEAD[0] + .005, HEAD[1] - .005, HEAD_R + .014, AX, full=True))]
# Bath water: a strip behind the lanes in each tank, so the straws stay visible.
for key, (x0, x1), floor_z in (('vacuum_water', VAC, AX - .12), ('bath_water', BATH, BATH_FLOOR)):
    heat_zones.append(zone(key, 'bath', ['수조 물 (진공·냉각)', 'Bath water (vacuum & cooling)'], ['straw', 'waterBath'],
                           lambda k, f, l, x0=x0, x1=x1, floor_z=floor_z: kit.heat_box(k, f, l, (x0 + .01, .08, floor_z + .003), (x1 - .01, .148, WATER), group='tool')))

# Start-up: screw and drum turns follow the steady line ratios (60 rpm at 12 m/min = 5 screw turns per metre). The knife
# starts at the top (half a turn) so the first cut falls half-way through the cutter step.
SCREW_PER_M, HAUL_PER_M = RPM['screw'] / LINE_SPEED, 1000 / (math.pi * PULLEY_D)
STARTUP, CONTROLS = kit.startup(
    ['예열과 온도 안정화가 끝난 모형입니다. 네 가닥의 튜브가 진공 사이징조와 냉각 수조를 지나 인취 벨트와 회전 커터에 도달하는 과정을 따라가세요.',
     'The model starts after warm-up and soaking. Trace four tubes through vacuum sizing and cooling to the belt haul-off and rotary cutter.'],
    [kit.step('screw', ['압출 시작 · 스크류 회전', 'Start extruding · screw'],
              ['스크류 슬라이더를 움직여 튜브 네 가닥이 인취 벨트에 도달하는지 확인하세요. 맨드렐 공기가 튜브 속을 열어 둡니다.',
               'Move the screw slider to bring all four tubes to the belt haul-off. Mandrel air keeps the tubes open.'],
              once=True, spin={'screw': [round(S_NIP * SCREW_PER_M, 4), 0]}, thread=[0, S_NIP]),
     kit.step('nip', ['인취 벨트 닫힘 · 가압 실린더', 'Close the belts · pressure cylinders'],
              ['튜브가 벨트 사이에 들어왔습니다. 가압 실린더로 상부 벨트를 내려 네 가닥을 무세요.',
               'The tubes are between the belts. Lower the upper belts with the pressure cylinders to grip all four.'],
              needs=['screw'], move='nip'),
     kit.step('haul', ['인취 이송', 'Haul-off draw'],
              ['벨트가 튜브를 물었습니다. 인취를 돌려 튜브를 회전 커터 너머 배출 트레이까지 보내세요. 인취가 시작되면 벨트를 열 수 없습니다.',
               'The belts grip the tubes. Run the haul-off to draw them past the rotary cutter onto the exit tray; the belts '
               'stay closed once hauling starts.'],
              needs=['nip'], locks=['nip'], once=True, thread=[S_NIP, S_END],
              spin={'haul': [round((S_END - S_NIP) * HAUL_PER_M, 4), 0], 'screw': [round((S_END - S_NIP) * SCREW_PER_M, 4), 0]}),
     kit.step('cutter', ['첫 절단 · 회전 커터', 'First cut · rotary cutter'],
              ['튜브가 트레이에 올라왔습니다. 커터를 한 바퀴 돌려 첫 절단을 하세요. 칼날이 아래를 지날 때 네 가닥이 함께 잘립니다.',
               'The tubes are on the tray. Turn the cutter once for the first cut; all four lanes are cut as the knife passes below.'],
              needs=['haul'], once=True, spin={'cutter': [1, .5], 'haul': [round(CUT * HAUL_PER_M, 4), 0], 'screw': [round(CUT * SCREW_PER_M, 4), 0]},
              release={'node': 'FirstStraws', 'at': .5, 'cut_s': round(S_CUT, 5), 'path': [kit.three(p) for p in FIRST_PATH]})],
    ['기동 완료 · "자동 공정으로 돌아가기"를 누른 뒤 "재생"을 누르면 정상 운전(12 m/min, 분당 240개)을 재생합니다.',
     'Start-up complete. Choose "Return to cycle" then "Play" to see steady running at 12 m/min, 240 straws/min.'],
    LOOP)
META = {
    'id': 'straw', 'duration': LOOP, 'frames': [0, FRAMES],
    'poster': 'assets/equipment/straw-motion-poster.png', 'model': 'assets/equipment/straw-motion.glb',
    'center': centre, 'span': [END - ext['x_rear'] + .6, 2.4], 'zoom': [.7, 18],
    'controls': CONTROLS, 'startup': STARTUP,
    'views': [{'key': 'all', 'label': ['전체 라인', 'Whole line'], 'center': centre, 'zoom': 1},
              kit.camera_view('screw', ['스크류·배럴 단면', 'Screw & barrel cutaway'], (-.9, 0, AX), (1.2, -6.0, 5.2), 3.0),
              kit.camera_view('head', ['튜브 헤드·진공 사이징', 'Tube head & vacuum sizing'], (.62, 0, AX), (1.0, -5.0, 2.4), 6),
              kit.camera_view('bath', ['냉각 수조·가이드 풀리', 'Cooling bath & guide pulleys'], (3.45, 0, AX), (1.5, -6.0, 3.0), 2.4),
              kit.camera_view('finish', ['벨트 인취·회전 커터', 'Belt haul-off & rotary cutter'], (6.62, 0, AX), (1.0, -5.0, 2.2), 6)],
    'heat': {'input': 'panel', 'reference': {'grade': 'CB0400A'},
             'title': ['스트로 라인 설정 온도 (여기서 입력) · CB0400A 자료 대비', 'Straw line set points (enter here) · against the CB0400A source'],
             'note': ['스트로 탭에는 공정 입력 양식이 없어 여기에 입력한 설정값을 색으로 표시합니다. 이 브라우저에만 저장되며 실측 온도가 아닙니다. '
                      '참고 범위는 CJ PHACT CB0400A 자료의 단계별 배럴 온도, 다이와 수조 온도이며 다른 그레이드에는 맞지 않을 수 있습니다. '
                      '존 번호는 호퍼 쪽부터이니 실제 설비의 존 배치와 맞춰 입력하세요. 굵은 테두리는 범위 밖, 빗금은 미입력입니다.',
                      'The straw tab has no process form, so set points typed here are shown in colour. They stay in this browser and '
                      'are not measured temperatures. Reference bands are the CJ PHACT CB0400A source stage barrel temperatures, die '
                      'and bath temperatures and may not suit other grades. Zones are numbered from the hopper; match them to the '
                      'machine. A heavy outline marks values outside the band and hatching marks missing values.'],
             'scale_labels': {'melt': ['배럴·헤드', 'Barrel & head'], 'tool': ['공급부·수조', 'Feed throat & baths']},
             'zones': heat_zones},
    'stages': [['공급·용융', 'Feed & melt'], ['튜브 헤드·진공 사이징', 'Tube head & vacuum sizing'], ['수조 냉각·인취', 'Bath cooling & haul-off'],
               ['회전 절단·배출', 'Rotary cut & discharge']],
    'turns': {key: TURNS[key] for key in ('screw', 'haul', 'cutter')}, 'cut_edges': 1,
    'study': {'rpm': RPM['screw'], 'speed': LINE_SPEED, 'diameter': PULLEY_D, 'pitch': CUT * 1000},
    'teaching': {'time_scale': 1, 'rpm': {key: round(value, 3) for key, value in RPM.items()}, 'line_speed_m_min': LINE_SPEED,
                 'cut_length_mm': CUT * 1000, 'pulley_mm': PULLEY_D, 'guide_pulley_mm': GUIDE_D, 'knife_mm': KNIFE_D,
                 'lanes': len(LANES), 'lane_pitch_mm': 40, 'straw_mm': {'od': STRAW_R * 2000, 'wall': (STRAW_R - STRAW_IN) * 1000, 'length': CUT * 1000},
                 'straws_per_min': {'lane': LINE_SPEED / CUT, 'line': len(LANES) * LINE_SPEED / CUT},
                 'loop_note': 'Real time: five cuts per 5 s loop; drums and pulleys turn a whole number of times per loop (within 0.6 %).'},
    'spec': {'basis': 'Pack B grade C teaching values; brand-neutral; not an OEM drawing or PHA setting',
             'screw_d_mm': 50, 'l_d': 33, 'heating_zones': 3, 'shaft_height_mm': 1000, 'tube_head_mm': {'d': 150, 'length': 200},
             'vacuum_sizing_mm': 800, 'bath_mm': [4000, 300, 120], 'guide_pulleys': len(GUIDES),
             'haul_off': {'contact_mm': 400, 'belt_width_mm': 80, 'pairs': len(BELTS), 'threading_lift_mm': OPEN * 1000,
                          'pressure_cylinders': len(BELTS)}, 'cutter': {'d_mm': KNIFE_D, 'knives': 1},
             'previous_rig': 'Straw Optimizer v2 snapshot (assets/equipment/sources/straw-optimizer-v2.blend), replaced by this real-scale rig',
             'sources': 'output/research/pha-equipment-realism-20261017/pack-b-answer-notes.md'},
}

kit.floor('Floor', ext['x_rear'] - .3, END + .2, -.9, 1.45, M)
kit.publish(OUT, META, round(FRAMES * .5), 'head', 'Teaching rig; Pack B teaching dimensions, no OEM drawing, process setpoint or sizing design.',
            [nip], extra + [first])
lines.write_manifest()
print('STRAW_EXPORT_OK', flush=True)
