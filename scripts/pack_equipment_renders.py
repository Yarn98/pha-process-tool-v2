"""Record which Blender model each rendered still was taken from (assets/equipment/render/manifest.json).

    python scripts/pack_equipment_renders.py

The rig scripts render a still right after they save the .blend; a still older than its model is refused, so the
detail pages cannot show a machine that the 3D view no longer has. tests/equipment-kinematics.test.cjs checks the hashes.
"""
import hashlib
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
KINDS = ('injection', 'extrusion', 'sheet', 'castfilm', 'blownfilm', 'blowmolding', 'compounding', 'straw')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


rows = []
for kind in KINDS:
    source, still = (ROOT / 'assets/equipment' / name for name in (f'{kind}-motion.blend', f'render/{kind}.webp'))
    if still.stat().st_mtime < source.stat().st_mtime:
        raise SystemExit(f'{still.name} is older than {source.name}: run scripts/create_{kind}_motion.py without --model-only')
    with Image.open(still) as image:
        width, height = image.size
    rows.append({'kind': kind, 'source': source.relative_to(ROOT).as_posix(), 'source_sha256': sha(source),
                 'webp': still.relative_to(ROOT).as_posix(), 'webp_sha256': sha(still), 'width': width, 'height': height})
(ROOT / 'assets/equipment/render/manifest.json').write_text(json.dumps(rows, indent=1) + '\n', encoding='utf-8', newline='\n')
print('RENDER_MANIFEST', len(rows))
