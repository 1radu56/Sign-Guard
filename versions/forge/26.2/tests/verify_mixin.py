"""Prevent unsupported compatibility levels in the actual Forge Mixin version."""
import json
from pathlib import Path
import struct
import subprocess
import sys

javap, mixin, classes, config = sys.argv[1:]
level = json.loads(Path(config).read_text())['compatibilityLevel']
output = subprocess.check_output([javap, '-classpath', mixin,
    'org.spongepowered.asm.mixin.MixinEnvironment$CompatibilityLevel'], text=True)
assert ' ' + level + ';' in output, 'Unsupported Forge Mixin level: ' + level
major = 44 + int(level.removeprefix('JAVA_'))
for path in Path(classes).rglob('*.class'):
    assert struct.unpack('>H', path.read_bytes()[6:8])[0] <= major, path
print('PASS: Forge Mixin recognizes compatibility level; all mod bytecode fits it')
