"""Real-scale single-screw profile extrusion line (brand-neutral teaching model).

blender -b --factory-startup --python scripts/create_extrusion_motion.py

Pack B single-screw base (grade C teaching values, output/research/pha-equipment-realism-20261017/
pack-b-answer-notes.md):
- D45 screw over 30D with 4 heating zones (Pack B lists 5; the model follows the app's zone1-zone4 inputs so the
  heat map maps one band to one entry); the shaft is 1000 mm high, with a 135 mm (3D) adapter;
- a tube profile die feeding a 2.5 m vacuum calibration and cooling bath;
- a belt haul-off with 500 mm contact and 100 mm wide belts;
- a flying saw (200 mm travel, 500 mm cut length) and a 1.5 m run-out table.
For the start-up sequence the upper belt rides a carriage on two guide columns that two pneumatic cylinders lower onto
the profile (45 mm lift for threading), and the profile is built in 100 mm segments tagged with their distance from the
die so the player can grow it out of the die.
The model runs in real time: 3 m/min line speed (6 cuts/min, one cut per 10 s loop) and a 60 rpm teaching
screw speed.
"""
import json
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
LINE_SPEED = 3.0                     # m/min
CUT = .5                             # cut length, m
LOOP = CUT / (LINE_SPEED / 60)       # 10 s: one cut per loop
FRAMES = round(LOOP * FPS)
PULLEY_D = 80.0                      # haul-off belt pulley, mm
RPM = {'screw': 60.0, 'haul': 1000 * LINE_SPEED / (math.pi * PULLEY_D)}
SAW_CYCLES_MIN = LINE_SPEED / CUT
TURNS = {'screw': 10, 'haul': 2, 'cutter': 1}        # whole turns (cutter: saw cycles) per loop
for _key, _turns in TURNS.items():
    _exact = (SAW_CYCLES_MIN if _key == 'cutter' else RPM[_key]) * LOOP / 60
    assert abs(_turns - _exact) / _exact < .006, (_key, _exact)

D = .045
AX = 1.00
PROFILE_R = .016                     # 32 mm tube
BORE_R = PROFILE_R * .8             # illustrative wall only, not a product tolerance
ADAPTER = (0.0, .135)
DIE = (.135, .335)
BATH = (.45, 2.95)
WATER = AX + .01                     # spray/immersion level just above the profile axis
HAUL = (3.20, 3.70)                  # belt contact length 500 mm
PULLEY_R = PULLEY_D / 2000
SAW_X0, SAW_TRAVEL = 4.00, .20
RUNOUT = (4.45, 5.95)
SAW_START = 0.0                      # the clamp closes and the carriage travels at the start of the loop


kit.reset_scene('PHA profile extrusion line')
sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 0, FRAMES
M = kit.palette()
M['water'] = kit.material('Water / calibration bath', '#5E9EA6', 0, .05, alpha=.3)
M['belt'] = kit.material('Rubber / haul-off belt', '#2B2D2F', 0, .75)

ext = kit.single_screw_extruder('Extruder', D, 30, ADAPTER[0], AX, M, FRAMES, TURNS['screw'], zones=4)   # schema zone1-zone4

# Adapter with a slide-plate screen changer and melt sensors, then the tube die
head = [kit.cylinder('Adapter', ((ADAPTER[0] + ADAPTER[1]) / 2, 0, AX), .055, ADAPTER[1] - ADAPTER[0], 'X', M['steel'], segments=40),
        kit.heater_band('Adapter heater', .03, .056, .04, M['heater'], M['ceramic'], (0, AX)),
        kit.box('Screen changer plate', (.095, 0, AX), (.035, .30, .13), M['steel_dark'], bevel=.004),
        kit.box('Screen changer block', (.095, -.20, AX), (.05, .10, .14), M['paint'], bevel=.006),
        kit.cylinder('Screen changer cylinder', (.095, -.32, AX), .025, .16, 'Y', M['chrome']),
        kit.cylinder('Melt pressure sensor', (.06, 0, AX + .085), .006, .06, 'Z', M['stainless']),
        kit.cylinder('Melt pressure head', (.06, 0, AX + .125), .014, .03, 'Z', M['stainless']),
        kit.cylinder('Melt temperature probe', (.12, 0, AX + .08), .004, .05, 'Z', M['copper']),
        kit.cylinder('Tube die body', ((DIE[0] + DIE[1]) / 2, 0, AX), .06, DIE[1] - DIE[0], 'X', M['steel'], segments=40),
        kit.cylinder('Tube die tip', (DIE[1] + .01, 0, AX), .03, .02, 'X', M['steel_dark'], radius2=.02),
        kit.box('Die support', ((DIE[0] + DIE[1]) / 2, 0, (ext['frame_top'] + AX - .06) / 2 - .1),
                (.06, .10, AX - .06 - ext['frame_top'] + .2), M['paint_dark'])]
for x in (DIE[0] + .05, DIE[0] + .13):
    head.append(kit.heater_band('Die heater', x, .061, .05, M['heater'], M['ceramic'], (0, AX)))
for i in range(6):
    a = TAU * i / 6
    head.append(kit.cap_screw('Die centring bolt', (DIE[1] - .02, .045 * math.cos(a), AX + .045 * math.sin(a)), 'X', .008, 1, M['steel']))
kit.join(head, 'AdapterAndDie')

# Vacuum calibration and cooling bath (stainless, lid with windows)
bath = [kit.box('Bath tank', ((BATH[0] + BATH[1]) / 2, 0, AX - .05), (BATH[1] - BATH[0], .30, .002), M['stainless'], bevel=0)]
for y in (-.151, .151):
    bath.append(kit.box('Bath wall', ((BATH[0] + BATH[1]) / 2, y, AX), (BATH[1] - BATH[0], .002, .10), M['stainless'], bevel=0))
for x in BATH:
    end = kit.box('Bath end', (x, 0, AX), (.004, .30, .10), M['stainless'], bevel=0)
    kit.boolean_cut(end, (x, 0, AX), (.012, .04, .04))
    bath.append(end)
bath += [kit.box('Bath water', ((BATH[0] + BATH[1]) / 2, 0, (AX - .049 + WATER) / 2), (BATH[1] - BATH[0] - .01, .296, WATER - AX + .049),
                 M['water'], bevel=0),
         kit.box('Bath lid', ((BATH[0] + BATH[1]) / 2, .08, AX + .056), (BATH[1] - BATH[0], .14, .004), M['stainless'], bevel=0),
         kit.box('Bath lid window', ((BATH[0] + BATH[1]) / 2, -.07, AX + .056), (BATH[1] - BATH[0], .16, .004), M['glass'], bevel=0),
         kit.ring('Calibrator sleeve', BATH[0]+.01, BATH[0]+.19, PROFILE_R+.0005, PROFILE_R+.006, (0, AX), M['brass']),
         kit.box('Bath frame', ((BATH[0] + BATH[1]) / 2, 0, AX - .07), (BATH[1] - BATH[0] + .04, .34, .03), M['paint_dark']),
         kit.box('Vacuum pump', (1.2, .32, .25), (.30, .24, .30), M['paint_accent'], bevel=.01),
         kit.box('Water tank', (2.2, .32, .25), (.50, .24, .40), M['stainless'], bevel=.006),
         kit.hose('Vacuum hose', (1.2, .20, .40), (1.0, .15, AX - .04), .015, M['rubber'], sag=.05),
         kit.hose('Water return', (2.2, .20, .45), (2.4, .15, AX - .06), .015, M['hose_blue'], sag=.05)]
for x in (BATH[0] + .1, (BATH[0] + BATH[1]) / 2, BATH[1] - .1):
    for y in (-.14, .14):
        bath.append(kit.box('Bath leg', (x, y, (AX - .085) / 2), (.04, .04, AX - .085), M['paint_dark']))
for x in [BATH[0] + .3 + .4 * i for i in range(6)]:
    bath.append(kit.cylinder('Spray nozzle', (x, 0, AX + .04), .006, .02, 'Z', M['brass']))
kit.join(bath, 'CalibrationBath')

# Belt haul-off: two motor-driven belts squeeze the profile over the 500 mm contact length
haul = [kit.box('Haul-off frame', ((HAUL[0] + HAUL[1]) / 2, .02, AX - .32), (.80, .44, .04), M['paint_dark']),
        kit.box('Haul-off housing', ((HAUL[0] + HAUL[1]) / 2, .19, AX), (.80, .02, .55), M['paint'], bevel=.006),
        kit.box('Haul-off cover', ((HAUL[0] + HAUL[1]) / 2, .02, AX + .29), (.80, .38, .02), M['paint'], bevel=.006),
        kit.guard_panel('Haul-off guard', HAUL[0] - .1, HAUL[1] + .1, AX - .25, AX + .27, -.15, M, handle=True),
        kit.box('Haul-off gearmotor', (HAUL[1] - .05, .30, AX), (.14, .18, .14), M['paint_accent'], bevel=.008)]
for x in (HAUL[0] + .05, HAUL[1] - .05):
    for y in (-.13, .13):
        haul.append(kit.box('Haul-off leg', (x, y, (AX - .34) / 2), (.04, .04, AX - .34), M['paint_dark']))
GUIDE_X, GUIDE_Y, GUIDE_R = (HAUL[0] + .03, HAUL[1] - .03), .12, .009
for x in GUIDE_X:                                   # the upper belt carriage slides on two rear guide columns
    haul.append(kit.cylinder('Upper belt guide column', (x, GUIDE_Y, AX + .18), GUIDE_R, .20, 'Z', M['chrome'], segments=16))
kit.join(haul, 'HaulOffFrame')
upper = []                                          # parts on the upper belt carriage (closed pose)
for side, z in (('Lower', AX - PROFILE_R - PULLEY_R - .004), ('Upper', AX + PROFILE_R + PULLEY_R + .004)):
    belt = kit.join([kit.box('Belt %s top run' % side, ((HAUL[0] + HAUL[1]) / 2, 0, z + PULLEY_R + .002), (HAUL[1] - HAUL[0], .10, .004), M['belt'], bevel=0),
                     kit.box('Belt %s bottom run' % side, ((HAUL[0] + HAUL[1]) / 2, 0, z - PULLEY_R - .002), (HAUL[1] - HAUL[0], .10, .004), M['belt'], bevel=0)],
                    'Belt' + side)
    if side == 'Upper':
        upper.append(belt)
    # Lower belt: its top run moves +X (positive turn about +Y); upper belt: its bottom run moves +X.
    sign = 1 if side == 'Lower' else -1
    for x, end in ((HAUL[0], 'In'), (HAUL[1], 'Out')):
        owner = kit.empty('BeltPulley%s%s' % (side, end), (x, 0, z), group='haul')
        owner.rotation_euler.z = math.pi / 2
        parts = [kit.cylinder('Pulley body', (0, 0, 0), PULLEY_R, .11, 'X', M['steel'], segments=32),
                 kit.box('Pulley mark', (0, 0, PULLEY_R * .7), (.112, .012, .012), M['warning'], bevel=0)]
        kit.join(parts, 'BeltPulley%s%s_body' % (side, end)).parent = owner
        kit.spin(owner, 'haul', TURNS['haul'], FRAMES, sign=sign)
        if side == 'Upper':
            upper.append(owner)
# Belt cleats ride the loop at line speed (seamless: 0.5 m per loop, 50 mm pitch)
for side, z in (('Lower', AX - PROFILE_R - PULLEY_R - .004), ('Upper', AX + PROFILE_R + PULLEY_R + .004)):
    r = PULLEY_R + .004
    inner = 1 if side == 'Lower' else -1       # the run that touches the profile
    loop = [Vector((HAUL[0] + (HAUL[1] - HAUL[0]) * i / 20, -.052, z + inner * r)) for i in range(21)]
    loop += [Vector((HAUL[1] + r * math.sin(a), -.052, z + inner * r * math.cos(a))) for a in [math.pi * i / 10 for i in range(1, 10)]]
    loop += [Vector((HAUL[1] - (HAUL[1] - HAUL[0]) * i / 20, -.052, z - inner * r)) for i in range(21)]
    loop += [Vector((HAUL[0] - r * math.sin(a), -.052, z - inner * r * math.cos(a))) for a in [math.pi * i / 10 for i in range(1, 11)]]
    # 50 mm cleat pitch divides the 0.5 m advanced per loop, so the loop is seamless; the < 50 mm remainder
    # of the belt length is the hidden gap of ride().
    kit.ride('BeltCleat' + side, loop, math.ceil(kit.path_length(loop) / .05), .05, CUT, M['warning'], .004, FRAMES, group='haul')
    if side == 'Upper':
        upper += [obj for obj in sc.objects if obj.name.startswith('BeltCleatUpper')]
# Upper belt carriage: frame bars on the pulley axles, a pressure beam and guide bushings carry the upper belt, its pulleys and cleats.
# Two pneumatic cylinders under the cover push the beam down; for threading the carriage stands 45 mm higher.
Z_UPPER = AX + PROFILE_R + PULLEY_R + .004
BEAM_Z = Z_UPPER + PULLEY_R + .018                  # pressure beam centre, 14 mm above the upper belt's top run
upper += [kit.box('Upper belt frame bar', ((HAUL[0] + HAUL[1]) / 2, y, Z_UPPER), (HAUL[1] - HAUL[0] + .04, .008, .028),
                  M['steel'], bevel=.002) for y in (-.062, .062)]
# The beam is bored where the guide columns pass through it inside the bushings (1 mm clearance on the column).
beam = kit.box('Upper belt pressure beam', ((HAUL[0] + HAUL[1]) / 2, .03, BEAM_Z), (HAUL[1] - HAUL[0] - .04, .19, .02), M['paint_accent'], bevel=.003)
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
for x in (HAUL[0] + .12, HAUL[1] - .12):
    kit.linked_cylinder('Belt pressure cylinder', (x, 0, AX + .285), (x, 0, AX + .19), (x, 0, BEAM_Z + .01), .02, .008, M, nip, inset=.03)
OPEN = .045
kit.actuate(nip, FRAMES, (0, 0, OPEN))

# Flying saw: the carriage clamps the profile, travels 200 mm with it while the blade plunges, then returns.
saw = kit.empty('SawCarriage', (SAW_X0, 0, AX), group='cutter')
# The blade disc lies in the cut plane (normal +X) beside the profile and plunges across it in -Y.
carriage = [kit.box('Saw carriage plate', (.03, .065, -.12), (.30, .34, .02), M['steel_dark']),
            kit.box('Clamp seat', (-.06, 0, (-.11-PROFILE_R)/2), (.055, .058, .11-PROFILE_R), M['cast']),
            kit.ring('Clamp guide', -.01, .01, .0095, .020, mat=M['brass'])]
carriage[-1].rotation_euler.y = math.pi / 2
carriage[-1].location = (-.06, 0, .097)
for side in (-1, 1):
    carriage.append(kit.box('Clamp bridge', (-.06, side*.043, .097), (.035, .046, .018), M['paint_accent']))
    carriage.append(kit.box('Bridge post', (-.06, side*.06, -.011), (.04, .018, .198), M['steel']))
    carriage.append(kit.box('Slide guide', (.096+side*.045, .11, -.098), (.02, .18, .024), M['steel']))
    carriage.append(kit.box('Rail block', (.03, .065+side*.11, -.14), (.18, .04, .02), M['cast']))
kit.join(carriage, 'SawCarriage_body').parent = saw
clamp = kit.empty('SawClamp', (-.06, 0, 0), saw)
kit.join([kit.box('Upper jaw', (0, 0, PROFILE_R+.01), (.05, .06, .02), M['steel'], bevel=.003),
          kit.cylinder('Clamp stem', (0, 0, .079), .009, .086, 'Z', M['chrome'])], 'SawClamp_body').parent = clamp
# Spindle, motor and hood share a cross slide. The cut plane is the carriage origin,
# not the front of the motor. Only the blade and spindle rotate.
slide = kit.empty('SawSlide', (0, .13, 0), saw)
hood = kit.ring('Saw hood', -.012, .02, .11, .12, mat=M['warning'], arc=(-.35, math.pi-.26))
kit.join([kit.box('Saw motor', (.098, 0, 0), (.136, .10, .10), M['paint_accent'], bevel=.008),
          kit.ring('Spindle bearing', .015, .030, .0195, .026, mat=M['steel_dark']),
          kit.box('Slide foot', (.096, 0, -.068), (.12, .09, .036), M['cast']),
          kit.box('Hood bracket', (.045, 0, .084), (.058, .024, .068), M['warning']), hood],
         'SawSlide_body').parent = slide
blade = kit.empty('SawBlade', (0, 0, 0), slide)
blade_parts = [kit.cylinder('Saw disc', (0, 0, 0), .10, .003, 'X', M['steel'], segments=48),
               kit.cylinder('Spindle', (.011, 0, 0), .019, .030, 'X', M['steel_dark']),
               kit.box('Blade index', (-.0017, 0, .064), (.0004, .010, .052), M['warning'], bevel=0)]
for k in range(24):
    tooth = kit.box('Saw tooth', (0, 0, .101), (.004, .004, .006), M['steel_dark'], bevel=0)
    tooth.rotation_euler.x = TAU * k / 24
    blade_parts.append(tooth)
kit.join(blade_parts, 'SawBlade_body').parent = blade
travel_frames = round(SAW_TRAVEL / (LINE_SPEED / 60) * FPS)          # 4 s with the profile
start = round(SAW_START * FRAMES)
for frame in range(FRAMES + 1):
    if frame < start:
        x = 0.0
        plunge = 0.0
    elif frame <= start + travel_frames:
        f = (frame - start) / travel_frames
        x = SAW_TRAVEL * f
        plunge = math.sin(math.pi * f)
    else:
        f = (frame - start - travel_frames) / (FRAMES - start - travel_frames)
        x = SAW_TRAVEL * (1 - (3 * f * f - 2 * f ** 3))
        plunge = 0.0
    saw.location = (SAW_X0 + x, 0, AX)
    saw.keyframe_insert('location', frame=frame)
    slide.location.y = .13 - .05 * plunge
    slide.keyframe_insert('location', frame=frame)
    # Release above the tube on the return, closing again at the start of the next cut.
    clamp.location.z = .028 * math.sin(math.pi * f)**2 if frame > start + travel_frames else 0
    clamp.keyframe_insert('location', frame=frame)
    blade.rotation_euler.x = -TAU * 20 * frame / FRAMES
    blade.keyframe_insert('rotation_euler', index=0, frame=frame)
saw['cut_frame'] = start + travel_frames // 2
saw_base = [kit.box('Saw rail', (SAW_X0 + .1, .065+side*.11, AX-.16), (.50, .028, .02), M['chrome'])
            for side in (-1, 1)]
saw_base += [kit.box('Saw table', (SAW_X0 + .1, .065, AX-.18), (.52, .36, .02), M['steel']),
             kit.box('Saw base', (SAW_X0 + .1, .065, (AX-.19)/2), (.40, .30, AX-.19), M['paint'], bevel=.008)]
kit.join(saw_base, 'SawBase')

# Profile: continuous from the die to the saw; cut pieces ride the run-out table and tip into the tray.
# The profile is built in 100 mm segments tagged with their distance from the die tip, so the start-up sequence can
# grow it out of the die; the last 500 mm (past the cut position) exist only until the first cut.
profile_end = SAW_X0 + SAW_TRAVEL / 2
X_TIP = DIE[1] + .02
S_CUT = profile_end - X_TIP
S_NIP = HAUL[0] + .10 - X_TIP                       # front 100 mm inside the belts, where they can grip it
S_END = S_CUT + CUT
kit.thread_tubes('Profile', [[(X_TIP, 0, AX), (X_TIP + S_NIP, 0, AX)]], PROFILE_R, M['polymer'], r_in=BORE_R, segments=32)
# During steady operation the uncut length grows from the nip to the next moving seam.
# On wrap a whole pitch becomes CutPiece00. The first-cut lesson holds the original segment lengths.
feed = kit.empty('ProfileFeed', (X_TIP + S_NIP, 0, AX), group='feed')
draw_length = S_CUT - S_NIP
for section in kit.thread_tubes('ProfileDrawn', [[(0, 0, 0), (draw_length, 0, 0)]], PROFILE_R, M['polymer'],
                                s_from=S_NIP, r_in=BORE_R, segments=32):
    section.parent = feed
for frame in (0, FRAMES):
    feed.scale.x = (SAW_X0 + CUT * frame / FRAMES - .002 - feed.location.x) / draw_length
    feed.keyframe_insert('scale', frame=frame)
extra = kit.thread_tubes('ProfileLead', [[(profile_end, 0, AX), (profile_end + CUT, 0, AX)]], PROFILE_R, M['polymer'],
                         s_from=S_CUT, extra_from=S_CUT, r_in=BORE_R, segments=32)
first_piece = kit.ring('FirstPiece', -CUT/2+.002, CUT/2-.002, BORE_R, PROFILE_R, mat=M['polymer'], segments=32)
first_piece.location = (profile_end + CUT / 2, 0, AX)
discharge = [(RUNOUT[1] - .25, 0, AX), (RUNOUT[1] - .25, -.14, AX), (RUNOUT[1] - .25, -.30, .62)]
FIRST_PATH = [(profile_end + CUT / 2, 0, AX), *discharge]
runout = [kit.box('Run-out table', ((RUNOUT[0] + RUNOUT[1]) / 2, 0, AX - PROFILE_R - .034), (RUNOUT[1] - RUNOUT[0], .20, .02), M['stainless']),
          kit.box('Run-out tray', (RUNOUT[1] - .4, -.32, .45), (.80, .30, .25), M['paint_dark'])]
for x in (RUNOUT[0] + .1, RUNOUT[1] - .1):
    for y in (-.08, .08):
        runout.append(kit.box('Run-out leg', (x, y, (AX - PROFILE_R - .044) / 2), (.04, .04, AX - PROFILE_R - .044), M['paint_dark']))
for i in range(5):
    runout.append(kit.cylinder('Run-out roller', (RUNOUT[0] + .15 + .3 * i, 0, AX - PROFILE_R - .012), .012, .16, 'Y', M['steel']))
kit.join(runout, 'RunOutTable')
# The profile moves at line speed; downstream of the cut position it is a chain of 0.5 m pieces. Each piece is
# placed so that a piece's rear end reaches the cut position exactly when the saw cuts (mid travel).
cut_fraction = SAW_START + .5 * travel_frames / FRAMES
start_x = profile_end + CUT / 2 - CUT * cut_fraction
piece_path = [Vector(p) for p in [(start_x, 0, AX), *discharge]]
length = kit.path_length(piece_path)
pieces = math.ceil(length / CUT)
for i in range(pieces):
    piece = kit.ring('CutPiece%02d' % i, -CUT/2+.002, CUT/2-.002, BORE_R, PROFILE_R, mat=M['polymer'], segments=32)
    piece['motion_group'] = 'flow'
    for frame in range(FRAMES + 1):
        s = i * CUT + CUT * frame / FRAMES
        piece.location = kit.point_at(piece_path, min(s, length))
        piece.scale = (1, 1, 1) if s <= length else (.001, .001, .001)
        piece.keyframe_insert('location', frame=frame)
        piece.keyframe_insert('scale', frame=frame)
# Flow markers: pellets into the throat, melt along the screw channel, surface marks on the profile
feed = kit.catmull([(ext['throat_x'], 0, AX + .75), (ext['throat_x'], 0, AX + .35), (ext['throat_x'], 0, AX + .06)], 6)
kit.ride('FeedPellet', feed, 8, kit.path_length(feed) / 8, 2 * kit.path_length(feed), M['pellet'], .005, FRAMES, 'pellet', group='resin')
melt = [Vector((ext['throat_x'], 0, AX + D * .42)), Vector((ADAPTER[0] - .01, 0, AX + D * .42))]
kit.ride('MeltMarker', melt, 12, kit.path_length(melt) / 12, 2 * kit.path_length(melt) / 12, M['polymer_marker'], .006, FRAMES,
         group='resin')
surface = [Vector((DIE[1] + .03, -PROFILE_R - .001, AX)), Vector((profile_end - .02, -PROFILE_R - .001, AX))]
count = math.ceil(kit.path_length(surface) / CUT)
kit.ride('ProfileMark', surface, count, CUT, CUT, M['polymer_marker'], .005, FRAMES)

# Operator station and cabinet
kit.cabinet('Control cabinet', (ext['x_rear'] - .2, .45, 0), (ext['x_rear'] + .6, .85, 1.90), M)
kit.stack_light('Stack light', (ext['x_rear'] + .2, .65, 1.90), M)
kit.hmi_pedestal('Operator panel', (ext['x_rear'] + .3, -.70, 0), (ext['x_rear'] + .3, -.70, 1.42), M)

kit.bake_linear()
sc.timeline_markers.new('Saw clamps and travels with the profile', frame=start)

centre = [(ext['x_rear'] + RUNOUT[1]) / 2, .95, 0]
# Start-up: screw and haul-off turns follow the steady line ratios (60 rpm at 3 m/min = 20 screw turns per metre).
SCREW_PER_M, HAUL_PER_M = RPM['screw'] / LINE_SPEED, 1000 / (math.pi * PULLEY_D)
STARTUP, CONTROLS = kit.startup(
    ['예열과 온도 안정화가 끝난 상태에서 시작하는 모형입니다. 슬라이더를 순서대로 움직여 튜브가 인취 벨트와 플라잉 톱을 지나는 과정을 살펴보세요.',
     'This model starts after warm-up and soaking. Move the sliders in order to follow the tube through the haul-off and flying saw.'],
    [kit.step('screw', ['압출 시작 · 스크류 회전', 'Start extruding · screw'],
              ['스크류 회전 슬라이더를 움직여 다이에서 나온 튜브가 교정조와 냉각 수조를 지나 인취 벨트에 도달하는지 확인하세요.',
               'Move the screw slider and follow the tube from the die through sizing and cooling to the haul-off belts.'],
              once=True, spin={'screw': [round(S_NIP * SCREW_PER_M, 4), 0]}, thread=[0, S_NIP]),
     kit.step('nip', ['인취 벨트 닫힘 · 가압 실린더', 'Close the belts · pressure cylinders'],
              ['압출물이 벨트 사이에 들어왔습니다. 가압 실린더로 상부 벨트를 내려 제품을 무세요.',
               'The extrudate is between the belts. Lower the upper belt with the pressure cylinders to grip it.'],
              needs=['screw'], move='nip'),
     kit.step('haul', ['인취 이송', 'Haul-off draw'],
              ['벨트가 제품을 물었습니다. 인취를 돌려 제품을 플라잉 톱 너머 배출대까지 보내세요. 인취가 시작되면 벨트를 열 수 없습니다.',
               'The belts grip the profile. Run the haul-off to draw it past the flying saw onto the run-out table; the belts '
               'stay closed once hauling starts.'],
              needs=['nip'], locks=['nip'], once=True, thread=[S_NIP, S_END],
              spin={'haul': [round((S_END - S_NIP) * HAUL_PER_M, 4), 0], 'screw': [round((S_END - S_NIP) * SCREW_PER_M, 4), 0]}),
     kit.step('cutter', ['첫 절단 · 플라잉 톱', 'First cut · flying saw'],
              ['제품이 배출대에 올라왔습니다. 플라잉 톱 한 사이클로 첫 절단을 하세요. 톱은 제품을 물고 같은 속도로 이동하며 자릅니다.',
               'The profile is on the run-out table. Run one flying-saw cycle for the first cut; the saw clamps the profile and '
               'travels with it while it cuts.'],
              needs=['haul'], once=True, move='cutter', spin={'haul': [TURNS['haul'], 0], 'screw': [TURNS['screw'], 0]},
              release={'node': 'FirstPiece', 'at': round(saw['cut_frame'] / FRAMES, 5), 'cut_s': round(S_CUT, 5),
                       'path': [kit.three(p) for p in FIRST_PATH]})],
    ['기동 완료 · "자동 공정으로 돌아가기"를 누른 뒤 "재생"을 누르면 정상 운전(3 m/min)을 재생합니다.',
     'Start-up complete. Choose "Return to cycle" then "Play" to see steady running at 3 m/min.'],
    LOOP)
STARTUP['held'] = {'feed': (profile_end + .002 - SAW_X0) / CUT}
META = {
    'id': 'extrusion', 'duration': LOOP, 'frames': [0, FRAMES],
    'poster': 'assets/equipment/extrusion-motion-poster.png', 'model': 'assets/equipment/extrusion-motion.glb',
    'center': centre, 'span': [RUNOUT[1] - ext['x_rear'] + .6, 2.4], 'zoom': [.7, 12],
    'controls': CONTROLS, 'startup': STARTUP,
    # Close-ups look down into the operator-side cutaway or along the downstream equipment (like the injection machine).
    'views': [{'key': 'all', 'label': ['전체 라인', 'Whole line'], 'center': centre, 'zoom': 1},
              kit.camera_view('screw', ['스크류·배럴 단면', 'Screw & barrel cutaway'], (-.7, 0, AX), (1.2, -6.0, 5.2), 3.4),
              kit.camera_view('die', ['다이·교정조', 'Die & calibration'], (.3, 0, AX), (1.5, -6.0, 3.0), 6),
              kit.camera_view('finish', ['인취·절단', 'Haul-off & saw'], (3.9, 0, AX - .05), (1.5, -6.0, 3.0), 4),
              kit.camera_view('saw', ['플라잉 톱·클램프', 'Flying saw & clamp'],
                              (profile_end, .06, AX - .025), (-4.2, -5.0, 2.6), 10)],
    'heat': {'input': 'process', 'reference': 'process',
             'title': ['배럴·다이 존 온도 (입력한 설정값)', 'Barrel and die zone temperatures (entered set points)'],
             'note': kit.PROCESS_HEAT_NOTE, 'scale_labels': {'melt': ['배럴·다이', 'Barrel & die'], 'tool': ['냉각', 'Cooling']},
             'zones': kit.extruder_heat(ext, ['zone1', 'zone2', 'zone3', 'zone4'])
             + [kit.heat_band('die', 'die', ['다이', 'Die'], DIE[0] + .01, DIE[1] - .01, .078, AX, full=True)]},
    'stages': [['공급·용융', 'Feed & melt'], ['다이·교정', 'Die & calibration'], ['냉각·인취', 'Cool & haul off'],
               ['절단·배출', 'Cut & discharge']],
    'turns': TURNS, 'cuts_per_cycle': 1,
    'study': {'rpm': RPM['screw'], 'speed': LINE_SPEED, 'diameter': PULLEY_D, 'pitch': CUT * 1000},
    'teaching': {'time_scale': 1, 'rpm': {key: round(value, 3) for key, value in RPM.items()}, 'line_speed_m_min': LINE_SPEED,
                 'cut_length_mm': CUT * 1000, 'saw_cycles_min': SAW_CYCLES_MIN, 'pulley_mm': PULLEY_D,
                 'loop_note': 'Real time: one cut per 10 s loop; the pulleys turn a whole number of times per loop (within 0.6 %).'},
    'spec': {'basis': 'Pack B grade C teaching values; brand-neutral; not an OEM drawing or PHA setting',
             'screw_d_mm': 45, 'l_d': 30, 'heating_zones': 4, 'shaft_height_mm': 1000, 'adapter_mm': 135,
             'profile': 'tube 32 mm OD', 'bath_m': 2.5, 'haul_off_contact_mm': 500, 'belt_width_mm': 100,
             'saw_travel_mm': SAW_TRAVEL * 1000, 'cut_length_mm': CUT * 1000, 'run_out_mm': 1500,
             'threading_lift_mm': OPEN * 1000, 'pressure_cylinders': 2,
             'sources': 'output/research/pha-equipment-realism-20261017/pack-b-answer-notes.md'},
}

floor = kit.floor('Floor', ext['x_rear'] - .3, RUNOUT[1] + .2, -.9, 1.0, M)
kit.studio_world(.8, 'studio.exr')
release = kit.hold_closed([nip], extra + [first_piece])     # the poster shows the running line
sc.frame_set(round(FRAMES * .5))
bpy.context.view_layer.update()
camera = kit.ortho_camera('Line camera', (centre[0] + 5, -10, 5.4), (centre[0], 0, .85), 8)
orientation = camera.rotation_euler.to_matrix()
right, up = orientation.col[0], orientation.col[1]
corners = [obj.matrix_world @ Vector(c) for obj in sc.objects if obj.type == 'MESH' and obj is not floor and not obj.hide_render for c in obj.bound_box]
xs, ys = [p.dot(right) for p in corners], [p.dot(up) for p in corners]
camera.location += right * ((min(xs) + max(xs)) / 2 - camera.location.dot(right)) + up * ((min(ys) + max(ys)) / 2 - camera.location.dot(up))
camera.data.ortho_scale = max(max(xs) - min(xs), (max(ys) - min(ys)) * 16 / 9) * 1.06
kit.area_light('Key light', (centre[0] - 2.5, -5, 6), (centre[0], 0, .8), 1500, 6)
kit.area_light('Rim light', (centre[0] + 2.5, 4, 5), (centre[0], 0, .8), 650, 5, (.9, .95, 1))
kit.render_still(OUT / 'extrusion-motion-poster.png', 1280, 720, samples=48)
release()
for obj in [floor, camera] + [o for o in sc.objects if o.type == 'LIGHT']:
    bpy.data.objects.remove(obj, do_unlink=True)
sc.frame_set(0)
sc['motion_scope'] = 'Teaching rig; Pack B teaching dimensions, no OEM drawing, process setpoint or calibration design.'
sc['motion_controls'] = json.dumps(META['controls'], ensure_ascii=False)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'extrusion-motion.blend'), compress=True)
kit.export_glb(OUT / 'extrusion-motion.glb')
META['blender'] = bpy.app.version_string
META['groups'] = sorted({obj.get('motion_group') for obj in sc.objects if obj.get('motion_group')})
(OUT / 'extrusion-motion.json').write_text(json.dumps(META, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
lines.write_manifest()
print('EXTRUSION_EXPORT_OK', flush=True)
