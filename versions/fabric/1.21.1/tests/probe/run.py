"""Launch a test-only prelaunch mod through real Fabric Loader and Mixin, without a window.

Run build.py first. Optional --mod-menu and --fabric-api paths test their presence.
Neither dependency is required by SignGuard; Fabric API is required by Mod Menu.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[2]
METADATA = json.loads((ROOT / 'src/main/resources/fabric.mod.json').read_text(encoding='utf-8'))
RELEASE = METADATA['version']
GAME = METADATA['depends']['minecraft']

def download(url, path, digest=None):
    if path.exists() and (not digest or hashlib.sha256(path.read_bytes()).hexdigest() == digest):
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={'User-Agent': 'SignGuardBuild/' + RELEASE})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read()
    if digest and hashlib.sha256(data).hexdigest() != digest:
        raise RuntimeError('Checksum mismatch: ' + path.name)
    path.write_bytes(data)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--java-home', type=Path, required=True)
    parser.add_argument('--loaders', nargs='+', default=['0.16.0', '0.19.5', '0.20.1'])
    parser.add_argument('--loader-cache', type=Path, default=ROOT / 'build/loader-tests')
    parser.add_argument('--mod-menu', type=Path)
    parser.add_argument('--fabric-api', type=Path)
    args = parser.parse_args()
    cache = args.loader_cache.resolve()
    suffix = '.exe' if os.name == 'nt' else ''
    java = str(args.java_home.resolve() / 'bin' / ('java' + suffix))
    javac = str(args.java_home.resolve() / 'bin' / ('javac' + suffix))
    game_metadata = json.loads((ROOT / 'build/version.json').read_text(encoding='utf-8'))
    if game_metadata['id'] != GAME:
        raise RuntimeError('Run build.py for Minecraft ' + GAME + ' before probing')
    game_libraries = [ROOT / 'build/libs' / Path(item['downloads']['artifact']['path']).name
        for item in game_metadata['libraries']
        if 'artifact' in item.get('downloads', {}) and 'natives-' not in item['name']]
    mod = ROOT / ('signguard-' + RELEASE + '.jar')
    for path in [mod, ROOT / 'build/client.jar', *game_libraries]:
        if not path.is_file():
            raise RuntimeError('Missing build artifact: ' + str(path))
    for version in args.loaders:
        folder = cache / version
        folder.mkdir(parents=True, exist_ok=True)
        profile = folder / 'profile.json'
        download(f'https://meta.fabricmc.net/v2/versions/loader/{GAME}/{version}/profile/json', profile)
        loader_libraries = []
        for library in json.loads(profile.read_text(encoding='utf-8'))['libraries']:
            group, name, revision = library['name'].split(':')
            url = library['url'] + group.replace('.', '/') + f'/{name}/{revision}/{name}-{revision}.jar'
            path = folder / (name + '.jar')
            if path in loader_libraries:
                raise RuntimeError('Duplicate loader library basename: ' + name)
            download(url, path, library.get('sha256'))
            loader_libraries.append(path)
        log = folder / ('probe-with-modmenu.log' if args.mod_menu else 'probe.log')
        # Keep download caches and the diagnostic log, but isolate every run's mods,
        # compiled probe and generated game state, including after a failed run.
        with tempfile.TemporaryDirectory(prefix='signguard-probe-', dir=folder) as temporary:
            temporary = Path(temporary)
            classes = temporary / 'classes'
            classes.mkdir()
            subprocess.run([javac, '-Xlint:deprecation,removal', '-Werror', '--release', '21',
                            '-cp', str(folder / 'fabric-loader.jar'), '-d', str(classes),
                            str(Path(__file__).with_name('LoaderProbe.java'))], check=True)
            probe = temporary / 'probe.jar'
            with zipfile.ZipFile(probe, 'w') as archive:
                for path in classes.rglob('*.class'):
                    archive.write(path, path.relative_to(classes))
                archive.writestr('fabric.mod.json', json.dumps({
                    'schemaVersion': 1, 'id': 'signguard_loader_probe', 'version': '1.0',
                    'environment': 'client', 'entrypoints': {'preLaunch': ['LoaderProbe']}}))
            run = temporary / 'run'
            mods = run / 'mods'
            mods.mkdir(parents=True)
            files = [probe, mod]
            files += [path.resolve() for path in [args.mod_menu, args.fabric_api] if path]
            for path in files:
                shutil.copy2(path, mods / path.name)
            classpath = os.pathsep.join(map(str, [*loader_libraries, *game_libraries,
                                                ROOT / 'build/client.jar']))
            command = [java, '-Dfabric.gameJarPath=' + str(ROOT / 'build/client.jar'),
                       '-Dfabric.gameVersion=' + GAME, '-Dsignguard.test.version=' + RELEASE,
                       '-Dsignguard.test.modmenu=' + str(bool(args.mod_menu)).lower(),
                       '-Dsignguard.test.homepage=' + METADATA['contact']['homepage'],
                       '-cp', classpath, 'net.fabricmc.loader.impl.launch.knot.KnotClient',
                       '--gameDir', str(run), '--version', GAME]
            with log.open('w', encoding='utf-8') as output:
                result = subprocess.run(command, cwd=run, stdout=output,
                                        stderr=subprocess.STDOUT, timeout=90)
        text = log.read_text(encoding='utf-8', errors='replace')
        if result.returncode or 'SIGNGUARD_LOADER_PROBE_OK ' + version not in text:
            raise RuntimeError(text[-6000:])
        print('PASS: actual Fabric/Mixin transformation and metadata:', version,
              '(with Mod Menu)' if args.mod_menu else '(without Mod Menu)', flush=True)

if __name__ == '__main__':
    main()
