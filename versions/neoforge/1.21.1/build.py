#!/usr/bin/env python3
"""Build and verify SignGuard using this project's official NeoForge client profile."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'tools'))
from platform_inputs import prepare, fetch

def pack(target, files):
    with zipfile.ZipFile(target, 'w') as archive:
        for name, data in sorted(files.items()):
            item = zipfile.ZipInfo(name)
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            archive.writestr(item, data, compress_type=zipfile.ZIP_DEFLATED)

def main():
    lock = json.loads((ROOT / 'tests/platform.json').read_bytes())
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--java-home', required=True, type=Path)
    parser.add_argument('--loader', choices=list(lock['installers']), default=lock['defaultLoader'])
    args = parser.parse_args()
    game = lock['game']
    nf = args.loader
    jdk = args.java_home.resolve()
    exe = '.exe' if os.name == 'nt' else ''
    java, javac, javap = [str(jdk / 'bin' / (n + exe)) for n in ('java', 'javac', 'javap')]
    base = ROOT / 'build'
    cache = base / nf
    digest = lock['gameManifestSha1']
    meta = json.loads(fetch(f'https://piston-meta.mojang.com/v1/packages/{digest}/{game}.json', base / 'mojang.json', digest).read_bytes())
    if meta['id'] != game or meta['javaVersion']['majorVersion'] != 21: raise ValueError('Wrong Minecraft input')
    installer = fetch(f'https://maven.neoforged.net/releases/net/neoforged/neoforge/{nf}/neoforge-{nf}-installer.jar', cache / 'installer.jar', lock['installers'][nf], 'sha256')
    installed, patch, universal, runtime, profile = prepare(cache / 'instance', installer, meta, java)
    if installed != nf: raise ValueError('Wrong NeoForge input')
    gamejars = [patch]
    # The patched JAR overlays the official installer’s mapped client.
    gamejars.append(next((cache / 'instance/libraries/net/minecraft/client').rglob('*-srg.jar')))
    cp = os.pathsep.join(map(str, [*gamejars, universal, *runtime]))
    release = f'0.1.8+mc{game}-neoforge'
    name = 'signguard-' + release
    resources = ROOT / 'src/main/resources'
    with tempfile.TemporaryDirectory(dir=cache) as temp:
        temp = Path(temp)
        classes, tests = temp / 'classes', temp / 'tests'
        classes.mkdir(); tests.mkdir()
        flags = [javac, '--release', '21', '-encoding', 'UTF-8', '-Xlint:deprecation,removal', '-Werror']
        processors = 'org.spongepowered.tools.obfuscation.MixinObfuscationProcessorTargets,org.spongepowered.tools.obfuscation.MixinObfuscationProcessorInjection'
        subprocess.run([*flags, '-processor', processors, '--processor-path', os.pathsep.join(runtime), '-cp', cp, '-d', classes, *sorted((ROOT / 'src/main/java').rglob('*.java'))], check=True)
        tcp = str(classes) + os.pathsep + cp
        subprocess.run([*flags, '-proc:none', '-cp', tcp, '-d', tests, *sorted((ROOT / 'tests').glob('*.java'))], check=True)
        subprocess.run([sys.executable, ROOT / 'tests/verify_hook.py', javap, os.pathsep.join(map(str, gamejars)), classes], check=True)
        for test in ('SafeSignTextTest', 'GeneratedAudit', 'SignPacketRoundTripTest'):
            subprocess.run([java, '-XX:ActiveProcessorCount=2', '-Xmx320m','-cp', str(tests)+os.pathsep+tcp, test], cwd=temp, check=True)
        entries={p.relative_to(classes).as_posix(): p.read_bytes() for p in classes.rglob('*.class')}
        for path in ['META-INF/neoforge.mods.toml','assets/signguard/icon.png','signguard.mixins.json']:
            entries[path]=(resources/path).read_bytes()
        entries['LICENSE']=(ROOT/'LICENSE').read_bytes()
        entries['META-INF/MANIFEST.MF']=f'Manifest-Version: 1.0\r\nImplementation-Title: SignGuard\r\nImplementation-Version: {release}\r\n\r\n'.encode()
        jar=temp/(name+'.jar')
        pack(jar, entries)
        spec = importlib.util.spec_from_file_location('signguard_probe', ROOT/'tests/probe/run.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.launch(cache/'instance',jar,meta,profile,runtime,jdk,ROOT/'tests/probe/NativeProbe.java')
        (ROOT/jar.name).write_bytes(jar.read_bytes())
    files = {k:(ROOT/k).read_bytes() for k in ['README.md','CHANGELOG.md','LICENSE','build.py']}
    for dr in ('src','tests','tools'):
        for p in sorted((ROOT/dr).rglob('*')):
            if p.is_file() and p.suffix in {'.py','.java','.json','.png','.toml'}:
                files[p.relative_to(ROOT).as_posix()] = p.read_bytes()
    pack(ROOT/(name+'-sources.zip'),files)
    print('SHA256:',hashlib.sha256((ROOT/(name+'.jar')).read_bytes()).hexdigest())
if __name__=='__main__':
    main()
