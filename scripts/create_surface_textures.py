"""Tileable surface detail, factory floor and label atlas for the equipment models.

Everything is drawn here from filtered noise and vector shapes, so the project ships no third-party texture.
Outputs (assets/equipment/studio/):
  surface-<class>.webp   R = height (0.5 neutral), G/B = tangent-space normal x/y (0.5 neutral), 512 px, tileable
  surface-grime.webp     R = large stains, G = fine dust speckle, B = streaks, 512 px, tileable
  floor-color.webp / floor-detail.webp   4 x 4 m epoxy-coated slab with a saw-cut joint on its border, 1024 px
  decals.webp / decals.json              label atlas (safety signs, name plates, dials) with pixel rectangles

Run: python scripts/create_surface_textures.py
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).resolve().parents[1] / 'assets' / 'equipment' / 'studio'
SIZE = 512


def spectrum(size, seed, fx=1.0, fy=1.0, low=2.0, high=200.0, slope=1.0):
    """Tileable noise: white noise shaped in the frequency domain (cycles per tile), unit variance."""
    rng = np.random.default_rng(seed)
    noise = np.fft.fft2(rng.standard_normal((size, size)))
    v = np.fft.fftfreq(size)[:, None] * size * fy
    u = np.fft.fftfreq(size)[None, :] * size * fx
    f = np.hypot(u, v)
    gain = np.where((f >= low) & (f <= high), 1.0 / np.maximum(f, 1e-6) ** slope, 0.0)
    field = np.real(np.fft.ifft2(noise * gain))
    return (field - field.mean()) / (field.std() + 1e-9)


def scratches(size, seed, count, length, width=1, angle=None):
    """Tileable hairline scratches (0..1), drawn on a 3 x 3 repeat and cropped to the middle tile."""
    rng = np.random.default_rng(seed)
    image = Image.new('L', (size * 3, size * 3), 0)
    draw = ImageDraw.Draw(image)
    for _ in range(count):
        x, y = rng.uniform(0, size, 2)
        a = rng.uniform(0, math.pi) if angle is None else rng.normal(angle, .06)
        half = rng.uniform(.3, 1.0) * length / 2
        tone = int(rng.uniform(60, 255))
        for ox in range(3):
            for oy in range(3):
                cx, cy = x + ox * size, y + oy * size
                draw.line((cx - math.cos(a) * half, cy - math.sin(a) * half, cx + math.cos(a) * half, cy + math.sin(a) * half),
                          fill=tone, width=width)
    return np.asarray(image.crop((size, size, size * 2, size * 2)), float) / 255


def normal_xy(height, strength):
    """Central-difference tangent normal of a wrapped height field."""
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    norm = np.sqrt(dx * dx + dy * dy + 1)
    return -dx / norm, -dy / norm


def save_detail(name, height, strength, tone=.16):
    nx, ny = normal_xy(height, strength)
    packed = np.stack([np.clip(.5 + height * tone, 0, 1), nx * .5 + .5, ny * .5 + .5], -1)
    path = OUT / ('surface-%s.webp' % name)
    Image.fromarray((packed * 255 + .5).astype(np.uint8)).save(path, quality=90, method=6)
    return path


def details():
    paths = []
    # Powder coat: rounded orange peel plus a few handling scratches.
    paint = spectrum(SIZE, 11, low=18, high=70, slope=.4) * .75 + spectrum(SIZE, 12, low=70, high=200, slope=.2) * .18
    paths.append(save_detail('paint', paint - scratches(SIZE, 13, 26, 90) * 1.6, .10, .10))
    # Turned or ground steel: lines along V, so a roll whose axis is X shows circumferential grinding.
    ground = spectrum(SIZE, 21, fx=1, fy=26, low=10, high=256, slope=.25) + spectrum(SIZE, 22, fx=1, fy=60, low=3, high=40, slope=.4) * .5
    paths.append(save_detail('ground', ground, .13, .13))
    # Brushed stainless: longer, finer grain with crossing handling marks.
    brushed = spectrum(SIZE, 31, fx=1, fy=70, low=20, high=256, slope=.1) - scratches(SIZE, 32, 34, 150) * 1.1
    paths.append(save_detail('brushed', brushed, .10, .11))
    # Sand casting under paint: coarse grains with pits.
    cast = spectrum(SIZE, 41, low=14, high=120, slope=.55)
    cast = cast - np.clip(spectrum(SIZE, 42, low=8, high=40, slope=.3) - 1.5, 0, None) * 1.4
    paths.append(save_detail('cast', cast, .30, .16))
    # Rubber and cable jacket: fine matte grain.
    paths.append(save_detail('rubber', spectrum(SIZE, 51, low=40, high=256, slope=.1), .16, .12))
    # Shared dirt masks: clouded stains, speckle, vertical runs.
    stain = 1 / (1 + np.exp(-2.2 * (spectrum(SIZE, 61, low=1, high=24, slope=1.35) - .35)))
    speck = np.clip(spectrum(SIZE, 62, low=30, high=220, slope=.3) - 1.1, 0, 1.6) / 1.6
    streak = np.clip(spectrum(SIZE, 63, fx=1, fy=14, low=6, high=120, slope=.8) - .2, 0, 2.2) / 2.2
    path = OUT / 'surface-grime.webp'
    Image.fromarray((np.stack([stain, speck, streak], -1).clip(0, 1) * 255 + .5).astype(np.uint8)).save(path, quality=88, method=6)
    return paths + [path]


def floor():
    """Epoxy-coated concrete slab, 4 m per tile: cloudy tone, forklift marks, scuffs and a sealed joint."""
    n = 1024
    cloud = spectrum(n, 71, low=1, high=14, slope=1.5)
    mottle = spectrum(n, 72, low=14, high=160, slope=.9)
    grain = spectrum(n, 73, low=160, high=512, slope=.1)
    scuff = scratches(n, 74, 150, 130) * .7 + scratches(n, 75, 40, 380) * .5
    rng = np.random.default_rng(76)
    marks = Image.new('L', (n * 3, n * 3), 0)
    draw = ImageDraw.Draw(marks)
    for _ in range(7):                                   # tyre marks: pairs of soft arcs
        cx, cy, r = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(260, 900)
        a0, width = rng.uniform(0, 360), int(rng.uniform(16, 26))
        for ox in range(3):
            for oy in range(3):
                x, y = cx + ox * n, cy + oy * n
                draw.arc((x - r, y - r, x + r, y + r), a0, a0 + rng.uniform(18, 40), fill=int(rng.uniform(70, 150)), width=width)
    marks = np.asarray(marks.filter(ImageFilter.GaussianBlur(5)).crop((n, n, n * 2, n * 2)), float) / 255
    edge = np.minimum(np.arange(n), n - 1 - np.arange(n))
    dist = np.minimum(edge[:, None], edge[None, :])
    joint = np.clip(1 - dist / 1.6, 0, 1)                # 6 mm sealed saw cut
    soil = np.exp(-dist / 22.0) * .5                     # dirt gathers along the joint
    tone = .47 + cloud * .018 + mottle * .010 + grain * .006 - marks * .10 * (1 + mottle * .3) + scuff * .035 - soil * .05
    tone = tone * (1 - joint * .55)
    rgb = np.stack([tone * 1.00, tone * 1.005, tone * .975], -1)
    Image.fromarray((rgb.clip(0, 1) * 255 + .5).astype(np.uint8)).save(OUT / 'floor-color.webp', quality=86, method=6)
    height = mottle * .25 + grain * .12 - joint * 9 - scuff * .5
    nx, ny = normal_xy(height, .055)
    rough = (.34 + cloud * .045 + mottle * .02 + marks * .30 + scuff * .16 + joint * .4 + soil * .25).clip(.12, 1)
    packed = np.stack([rough, nx * .5 + .5, ny * .5 + .5], -1)
    Image.fromarray((packed * 255 + .5).astype(np.uint8)).save(OUT / 'floor-detail.webp', quality=88, method=6)


# ----------------------------------------------------------------------------------------------- labels
SS = 4                                                   # supersampling of the vector shapes
YELLOW, BLACK, BLUE, RED, WHITE, SILVER = '#F6C400', '#151515', '#0F5BA8', '#C6201B', '#F7F7F4', '#C9CBC8'


def font(size, bold=True):
    for name in (('malgunbd.ttf', 'arialbd.ttf') if bold else ('malgun.ttf', 'arial.ttf')):
        try:
            return ImageFont.truetype(name, int(size * SS))
        except OSError:
            continue
    raise RuntimeError('A Korean-capable Windows font (Malgun Gothic) is required to draw the labels')


def canvas(w, h, fill=(0, 0, 0, 0)):
    image = Image.new('RGBA', (w * SS, h * SS), fill)
    return image, ImageDraw.Draw(image)


def pts(*values):
    return [(x * SS, y * SS) for x, y in values]


def text(draw, xy, value, size, fill=BLACK, anchor='mm', bold=True):
    draw.text((xy[0] * SS, xy[1] * SS), value, font=font(size, bold), fill=fill, anchor=anchor)


def triangle(symbol):
    """ISO 7010 style warning triangle, 112 x 100."""
    image, d = canvas(112, 100)
    d.polygon(pts((56, 2), (110, 97), (2, 97)), fill=BLACK)
    d.polygon(pts((56, 12), (101, 92), (11, 92)), fill=YELLOW)
    s = SS
    if symbol == 'electric':
        d.polygon(pts((61, 28), (44, 60), (55, 60), (47, 86), (70, 52), (58, 52), (68, 30)), fill=BLACK)
    elif symbol == 'hot':
        for x in (40, 56, 72):
            line = [(x + 4 * math.sin(k / 3.0), 42 + k * 1.7) for k in range(19)]
            d.line(pts(*line), fill=BLACK, width=5 * s, joint='curve')
        d.rectangle([32 * s, 79 * s, 80 * s, 85 * s], fill=BLACK)
    elif symbol == 'crush':
        d.rectangle([34 * s, 40 * s, 78 * s, 49 * s], fill=BLACK)
        d.rectangle([27 * s, 78 * s, 86 * s, 86 * s], fill=BLACK)
        d.polygon(pts((56, 72), (49, 58), (54, 58), (54, 50), (59, 50), (59, 58), (64, 58)), fill=BLACK)
        d.rounded_rectangle([34 * s, 70 * s, 80 * s, 76 * s], 3 * s, fill=BLACK)
    elif symbol == 'rollers':
        for y in (47, 74):
            d.ellipse([(43) * s, (y - 13) * s, (69) * s, (y + 13) * s], fill=BLACK)
            d.ellipse([(53) * s, (y - 3) * s, (59) * s, (y + 3) * s], fill=YELLOW)
        d.polygon(pts((24, 57), (46, 57), (46, 53), (55, 60.5), (46, 68), (46, 64), (24, 64)), fill=BLACK)
    else:
        d.polygon(pts((50, 34), (62, 34), (59, 66), (53, 66)), fill=BLACK)
        d.ellipse([50 * s, 71 * s, 62 * s, 83 * s], fill=BLACK)
    return image


def sign(symbol, ko, en):
    image, d = canvas(248, 112, WHITE)
    d.rounded_rectangle([0, 0, 248 * SS - 1, 112 * SS - 1], 6 * SS, fill=YELLOW, outline=BLACK, width=2 * SS)
    mark = triangle(symbol).resize((98 * SS, 88 * SS), Image.LANCZOS)
    image.alpha_composite(mark, (6 * SS, 12 * SS))
    text(d, (176, 42), ko, 25)
    text(d, (176, 80), en, 15)
    return image


def mandatory():
    image, d = canvas(112, 112)
    d.ellipse([2 * SS, 2 * SS, 110 * SS, 110 * SS], fill=BLUE)
    d.rounded_rectangle([36 * SS, 46 * SS, 76 * SS, 92 * SS], 10 * SS, fill=WHITE)
    for k, h in enumerate((20, 14, 16, 22)):
        d.rounded_rectangle([(36 + k * 10.4) * SS, h * SS, (44 + k * 10.4) * SS, 60 * SS], 4 * SS, fill=WHITE)
    d.polygon(pts((76, 66), (90, 48), (96, 54), (76, 84)), fill=WHITE)
    return image


def plate(title, rows):
    """Engraved aluminium rating plate. It says what it is: a teaching model, not a real machine's data."""
    image, d = canvas(248, 150, SILVER)
    d.rounded_rectangle([2 * SS, 2 * SS, 246 * SS, 148 * SS], 5 * SS, outline='#6E716F', width=SS)
    for x, y in ((10, 10), (238, 10), (10, 140), (238, 140)):
        d.ellipse([(x - 4) * SS, (y - 4) * SS, (x + 4) * SS, (y + 4) * SS], fill='#8B8E8C', outline='#5E615F', width=SS)
    d.rectangle([20 * SS, 18 * SS, 228 * SS, 42 * SS], fill='#22302B')
    text(d, (124, 30), title, 15, WHITE)
    for k, (key, value) in enumerate(rows):
        y = 58 + k * 21
        d.line(pts((20, y + 11), (228, y + 11)), fill='#8B8E8C', width=SS)
        text(d, (24, y), key, 11, '#33383A', 'lm', False)
        text(d, (224, y), value, 11, '#1B1F20', 'rm')
    return image


def gauge(unit):
    image, d = canvas(112, 112)
    d.ellipse([1 * SS, 1 * SS, 111 * SS, 111 * SS], fill='#2A2D2E')
    d.ellipse([7 * SS, 7 * SS, 105 * SS, 105 * SS], fill='#F4F4EF')
    for k in range(31):
        a = math.radians(225 - 270 * k / 30)
        inner = 34 if k % 5 == 0 else 39
        d.line(pts((56 + inner * math.cos(a), 56 - inner * math.sin(a)), (56 + 45 * math.cos(a), 56 - 45 * math.sin(a))),
               fill=RED if k > 25 else BLACK, width=(2 if k % 5 == 0 else 1) * SS)
    text(d, (56, 80), unit, 11)
    a = math.radians(225 - 270 * .52)
    d.line(pts((56 - 10 * math.cos(a), 56 + 10 * math.sin(a)), (56 + 38 * math.cos(a), 56 - 38 * math.sin(a))), fill=RED, width=3 * SS)
    d.ellipse([51 * SS, 51 * SS, 61 * SS, 61 * SS], fill=BLACK)
    return image


def strip(label, color, ink=WHITE):
    image, d = canvas(248, 40, color)
    text(d, (110, 20), label, 18, ink)
    d.polygon(pts((206, 12), (222, 12), (222, 6), (240, 20), (222, 34), (222, 28), (206, 28)), fill=ink)
    return image


def tag(label):
    image, d = canvas(72, 40, '#F1F1EC')
    d.rectangle([SS, SS, 71 * SS, 39 * SS], outline='#2B2F30', width=SS)
    text(d, (36, 20), label, 21)
    return image


def hazard():
    image, d = canvas(248, 32, YELLOW)
    for k in range(-1, 10):
        d.polygon(pts((k * 31, 32), (k * 31 + 16, 32), (k * 31 + 48, 0), (k * 31 + 32, 0)), fill=BLACK)
    return image


def switch():
    """Main isolator face: yellow square with a red rotary handle position marking."""
    image, d = canvas(112, 112, YELLOW)
    text(d, (56, 14), 'I  ON', 13)
    text(d, (56, 99), 'O  OFF', 13)
    d.ellipse([26 * SS, 26 * SS, 86 * SS, 86 * SS], fill=RED)
    d.rounded_rectangle([49 * SS, 22 * SS, 63 * SS, 90 * SS], 5 * SS, fill='#8E1512')
    return image


def labels():
    model = ('MODEL', 'TEACHING UNIT')
    items = {
        'hot': sign('hot', '고온 주의', 'HOT SURFACE'), 'electric': sign('electric', '감전 주의', 'HIGH VOLTAGE'),
        'crush': sign('crush', '끼임 주의', 'CRUSH HAZARD'), 'rollers': sign('rollers', '말림 주의', 'NIP POINT'),
        'general': sign('general', '접근 주의', 'KEEP CLEAR'),
        'plate_extruder': plate('PLASTICISING UNIT', (model, ('SCREW', 'SINGLE'), ('DRIVE', 'AC VECTOR'), ('USE', 'NOT FOR PRODUCTION'))),
        'plate_twin': plate('TWIN-SCREW UNIT', (model, ('SCREW', 'CO-ROTATING'), ('DRIVE', 'AC VECTOR'), ('USE', 'NOT FOR PRODUCTION'))),
        'plate_press': plate('INJECTION PRESS', (model, ('CLAMP', 'TOGGLE'), ('DRIVE', 'HYDRAULIC'), ('USE', 'NOT FOR PRODUCTION'))),
        'plate_line': plate('DOWNSTREAM UNIT', (model, ('TYPE', 'LINE MODULE'), ('DRIVE', 'SERVO'), ('USE', 'NOT FOR PRODUCTION'))),
        'plate_motor': plate('3~ MOTOR', (model, ('DUTY', 'S1'), ('ENCL.', 'IP55'), ('USE', 'NOT FOR PRODUCTION'))),
        'glove': mandatory(), 'gauge_bar': gauge('bar'), 'gauge_c': gauge('°C'), 'switch': switch(),
        'supply': strip('냉각수 공급', BLUE), 'return': strip('냉각수 환수', RED), 'air': strip('압축공기', '#3E8FC4'), 'hazard': hazard(),
        **{'z%d' % k: tag('Z%d' % k) for k in range(1, 9)},
    }
    width, x, y, row, pad, rects = 1024, 4, 4, 0, 6, {}
    atlas = Image.new('RGBA', (width, 1024), (0, 0, 0, 0))
    for key, image in sorted(items.items(), key=lambda kv: (-kv[1].height, kv[0])):
        w, h = image.width // SS, image.height // SS
        if x + w + pad > width:
            x, y, row = 4, y + row + pad, 0
        atlas.paste(image.resize((w, h), Image.LANCZOS), (x, y))
        rects[key] = [x, y, w, h]
        x, row = x + w + pad, max(row, h)
    if y + row > 1024:
        raise RuntimeError('Label atlas overflow: %d px' % (y + row))
    atlas.save(OUT / 'decals.webp', quality=92, method=6)
    (OUT / 'decals.json').write_text(json.dumps({'size': [1024, 1024], 'rects': rects}, indent=1) + '\n', encoding='utf-8', newline='\n')


def hmi_still():
    """Operator display for Blender pictures; the web players draw their own live version (machine-surfaces.js)."""
    w, h, green = 640, 400, '#3FA36B'
    image = Image.new('RGB', (w, h), '#0E1A1E')
    d = ImageDraw.Draw(image)
    d.rectangle([0, 0, w, 54], fill='#16282E')
    d.text((18, 28), '라인 운전', font=font(24 / SS), fill='#E8F0EE', anchor='lm')
    d.rectangle([430, 11, 626, 44], fill=green)
    d.text((528, 28), 'RUN', font=font(20 / SS), fill='#0E1A1E', anchor='mm')
    for i, name in enumerate(('존 1', '존 2', '존 3', '존 4', '다이')):
        y = 70 + i * 45
        d.rectangle([14, y, 314, y + 39], fill='#13232A' if i % 2 else '#182C33')
        d.text((24, y + 20), name, font=font(18 / SS, False), fill='#A9BFC0', anchor='lm')
        d.rectangle([150, y + 13, 300, y + 26], fill='#29424A')
        d.rectangle([150, y + 13, 262, y + 26], fill=green)
    d.rectangle([330, 70, 626, 294], outline='#29424A')
    for i in range(1, 5):
        d.line([330, 70 + i * 45, 626, 70 + i * 45], fill='#29424A')
    d.line([(334 + i * 4.8, 172 + 7 * math.sin(i * .5) + 4 * math.sin(i * 1.7)) for i in range(61)], fill=green, width=4)
    for i, name in enumerate(('MAIN', 'TEMP', 'TREND', 'ALARM', 'SET')):
        x = 14 + i * 123
        d.rectangle([x, 318, x + 115, 378], fill=green if i == 2 else '#1D343C')
        d.text((x + 57, 349), name, font=font(17 / SS), fill='#0E1A1E' if i == 2 else '#BBD0CF', anchor='mm')
    image.save(OUT / 'hmi-still.webp', quality=92, method=6)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    hmi_still()
    details()
    floor()
    labels()
    for item in sorted(OUT.iterdir()):
        print(item.name, item.stat().st_size)
