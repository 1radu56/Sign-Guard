#!/usr/bin/env python3
"""Build the dedicated Fabric 1.21.11 mod with Python 3 and JDK 21+."""
import argparse
import concurrent.futures
import hashlib
import functools
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / 'build'
LIBS = BUILD / 'libs'
MOD_METADATA = json.loads((ROOT / 'src/main/resources/fabric.mod.json').read_text())
RELEASE = MOD_METADATA['version']
GAME = '1.21.11'
if MOD_METADATA['depends']['minecraft'] != GAME or not RELEASE.endswith(f'+mc{GAME}-fabric'):
    raise RuntimeError('Release metadata must target Minecraft 1.21.11 Fabric.')
PINNED = {
    'intermediary': ('https://maven.fabricmc.net/net/fabricmc/intermediary/1.21.11/intermediary-1.21.11-v2.jar', 'f45b9530d0becae596fd48743e3ee1733cc2cdc69128cdb7d8d3571de163ab87'),
    'yarn': ('https://maven.fabricmc.net/net/fabricmc/yarn/1.21.11+build.6/yarn-1.21.11+build.6-v2.jar', 'e8112359716235dc4fd7f0bd4a6162fd728e0d1067d9fa02f289edaaccd37718'),
    'tiny-remapper': ('https://maven.fabricmc.net/net/fabricmc/tiny-remapper/0.10.4/tiny-remapper-0.10.4-fat.jar', 'aff82c3e052d031be8cba33f97a5e4d1b0098f6a9e942f4457706f751b4032b2'),
    'mixin': ('https://maven.fabricmc.net/net/fabricmc/sponge-mixin/0.16.5+mixin.0.8.7/sponge-mixin-0.16.5+mixin.0.8.7.jar', 'bf65996f6edd93ba4061a175e2c814205c1ba694357a1e5a336c7ba5078ca376'),
}

def fetch(url, path, digest=None, algorithm='sha1', *, offline=False):
    if path.exists() and digest and hashlib.new(algorithm, path.read_bytes()).hexdigest() == digest:
        return path
    if offline:
        if path.exists() and digest is None:
            return path
        raise RuntimeError('Missing or invalid offline dependency: ' + str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=120) as response:
        data = response.read()
    if digest and hashlib.new(algorithm, data).hexdigest() != digest:
        raise RuntimeError('Checksum mismatch: ' + path.name)
    path.write_bytes(data)
    return path

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--java-home', type=Path)
    parser.add_argument('--offline', action='store_true', help='Use checksum-verified cached dependencies only.')
    args = parser.parse_args()
    download = functools.partial(fetch, offline=args.offline)
    suffix = '.exe' if os.name == 'nt' else ''
    def executable(name):
        path = str(args.java_home / 'bin' / (name + suffix)) if args.java_home else shutil.which(name)
        if not path:
            raise RuntimeError('JDK 21 or newer is required; use --java-home PATH.')
        return path
    javac, java, javap = executable('javac'), executable('java'), executable('javap')
    print(subprocess.check_output([javac, '-version'], stderr=subprocess.STDOUT, text=True).strip())
    BUILD.mkdir(exist_ok=True)
    manifest = json.loads(download('https://piston-meta.mojang.com/mc/game/version_manifest_v2.json', BUILD / 'manifest.json').read_text())
    entry = next(item for item in manifest['versions'] if item['id'] == GAME)
    metadata = json.loads(download(entry['url'], BUILD / 'version.json', entry['sha1']).read_text())
    client = metadata['downloads']['client']
    download(client['url'], BUILD / 'client.jar', client['sha1'])
    for name, (url, digest) in PINNED.items():
        download(url, BUILD / (name + '.jar'), digest, 'sha256')
    for name in ['intermediary', 'yarn']:
        with zipfile.ZipFile(BUILD / (name + '.jar')) as archive:
            (BUILD / (name + '.tiny')).write_bytes(archive.read('mappings/mappings.tiny'))
    artifacts = [item['downloads']['artifact'] for item in metadata['libraries']
                 if 'artifact' in item.get('downloads', {}) and 'natives-' not in item['name']]
    def library(item):
        return download(item['url'], LIBS / Path(item['path']).name, item['sha1'])
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        game_libraries = list(executor.map(library, artifacts))
    directories = {name: BUILD / name for name in ['classes', 'tests', 'test-intermediary', 'tools']}
    for directory in directories.values():
        if directory.exists(): shutil.rmtree(directory)
        directory.mkdir()
    remapper = BUILD / 'tiny-remapper.jar'
    subprocess.run([javac, '-Xlint:deprecation,removal', '-Werror', '--release', '21', '-cp', str(remapper), '-d', str(directories['tools']), str(ROOT / 'tools/Remap.java')], check=True)
    toolcp = os.pathsep.join([str(directories['tools']), str(remapper)])
    def remap_client(input_name, output_name, mappings, source, target):
        with (BUILD / (output_name + '.log')).open('w') as log:
            subprocess.run([java, '-cp', toolcp, 'Remap', str(BUILD / input_name), str(BUILD / output_name), str(BUILD / mappings), source, target], stdout=log, stderr=subprocess.STDOUT, check=True)
    remap_client('client.jar', 'client-intermediary.jar', 'intermediary.tiny', 'official', 'intermediary')
    remap_client('client-intermediary.jar', 'client-named.jar', 'yarn.tiny', 'intermediary', 'named')
    cp = os.pathsep.join([str(BUILD / 'client-named.jar'), str(BUILD / 'mixin.jar'), *map(str, game_libraries)])
    sources = sorted((ROOT / 'src/main/java').rglob('*.java'))
    # The class is verified in Yarn's named namespace; explicit Intermediary selectors are
    # independently checked against the mapped game and final mod below.
    processor_path = os.pathsep.join([str(BUILD / 'mixin.jar'), str(remapper)])
    subprocess.run([javac, '-Xlint:deprecation,removal', '-Werror', '-processorpath', processor_path,
                    '-processor', 'org.spongepowered.tools.obfuscation.MixinObfuscationProcessorTargets',
                    '--release', '21', '-cp', cp, '-d', str(directories['classes']), *map(str, sources)], check=True)
    testcp = os.pathsep.join([str(directories['classes']), cp])
    subprocess.run([javac, '-Xlint:deprecation,removal', '-Werror', '-proc:none', '--release', '21', '-cp', testcp, '-d', str(directories['tests']), *map(str, sorted(path for path in (ROOT / 'tests').glob('*.java') if path.name != 'IntermediarySmokeTest.java'))], check=True)
    for test in ['SafeSignTextTest', 'GeneratedAudit', 'SignPacketRoundTripTest']:
        subprocess.run([java, '-cp', os.pathsep.join([str(directories['tests']), testcp]), test], check=True)
    raw = BUILD / 'mod-named.jar'
    with zipfile.ZipFile(raw, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(directories['classes'].rglob('*.class')):
            archive.write(path, path.relative_to(directories['classes']))
    mapped = BUILD / 'mod-intermediary.jar'
    mapped.unlink(missing_ok=True)
    subprocess.run([java, '-jar', str(remapper), str(raw), str(mapped), str(BUILD / 'yarn.tiny'), 'named', 'intermediary', str(BUILD / 'client-named.jar')], check=True)
    subprocess.run([sys.executable, str(ROOT / 'tests/verify_hook.py'), javap, str(BUILD / 'client-intermediary.jar'), str(mapped)], check=True)
    subprocess.run([sys.executable, str(ROOT / 'tests/verify_hook_negative.py'), javac, javap, str(BUILD / 'client-intermediary.jar'), testcp, str(remapper), str(BUILD / 'yarn.tiny'), str(BUILD / 'client-named.jar')], check=True)
    smoke_cp = os.pathsep.join([str(mapped), str(BUILD / 'client-intermediary.jar'), *map(str, game_libraries)])
    subprocess.run([javac, '-Xlint:deprecation,removal', '-Werror', '-proc:none', '--release', '21', '-cp', smoke_cp, '-d', str(directories['test-intermediary']), str(ROOT / 'tests/IntermediarySmokeTest.java')], check=True)
    subprocess.run([java, '-cp', os.pathsep.join([str(directories['test-intermediary']), smoke_cp]), 'IntermediarySmokeTest'], check=True)
    output = ROOT / f'signguard-{RELEASE}.jar'
    with zipfile.ZipFile(mapped) as mapped_jar, zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name in mapped_jar.namelist():
            if name.endswith('.class'): archive.writestr(name, mapped_jar.read(name))
        for path in sorted((ROOT / 'src/main/resources').rglob('*')):
            if path.is_file(): archive.write(path, path.relative_to(ROOT / 'src/main/resources'))
        archive.write(ROOT / 'LICENSE', 'LICENSE')
        archive.writestr('META-INF/MANIFEST.MF', f'Manifest-Version: 1.0\nImplementation-Title: SignGuard\nImplementation-Version: {RELEASE}\n\n')
    source_output = ROOT / f'signguard-{RELEASE}-sources.zip'
    with zipfile.ZipFile(source_output, 'w', zipfile.ZIP_DEFLATED) as archive:
        for folder in ['src', 'tests', 'tools']:
            for path in sorted((ROOT / folder).rglob('*')):
                if path.is_file() and '__pycache__' not in path.parts: archive.write(path, path.relative_to(ROOT))
        for name in ['README.md', 'CHANGELOG.md', 'build.py', 'LICENSE']:
            archive.write(ROOT / name, name)
    print(output)
    print(source_output)
    print('SHA-256:', hashlib.sha256(output.read_bytes()).hexdigest())

if __name__ == '__main__':
    main()
