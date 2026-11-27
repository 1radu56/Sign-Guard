#!/usr/bin/env python3
"""Build and test SignGuard directly against the official, unobfuscated 26.2 client."""
import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / 'build'
RESOURCES = ROOT / 'src/main/resources'
GAME = '26.2'
VERSION_HASH = '09165f570b16394790c4e37c93b0918729615d17'
META = json.loads((RESOURCES / 'fabric.mod.json').read_bytes())
NAME = 'signguard-' + META['version']
LOCK = json.loads((ROOT / 'tests/loader-lock.json').read_bytes())


def fetch(url, target, algorithm, digest, offline):
    def matches(data):
        return hashlib.new(algorithm, data).hexdigest() == digest

    if target.is_file() and matches(target.read_bytes()):
        return target
    if offline:
        raise RuntimeError('Missing or invalid cached file: ' + str(target))
    with urllib.request.urlopen(url, timeout=90) as response:
        data = response.read()
    if not matches(data):
        raise ValueError('Checksum mismatch: ' + str(target))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return target


def dependencies(loader_version, offline):
    version_url = f'https://piston-meta.mojang.com/v1/packages/{VERSION_HASH}/{GAME}.json'
    version = json.loads(fetch(version_url, CACHE / 'version.json', 'sha1', VERSION_HASH, offline).read_bytes())
    if version['id'] != GAME or version['javaVersion']['majorVersion'] != 25:
        raise ValueError('Wrong Minecraft client metadata')
    client = version['downloads']['client']
    game = fetch(client['url'], CACHE / 'client.jar', 'sha1', client['sha1'], offline)
    downloads = []
    for library in version['libraries']:
        artifact = library.get('downloads', {}).get('artifact')
        if artifact and 'natives-' not in library['name']:
            downloads.append((artifact['url'], CACHE / 'libs' / Path(artifact['path']).name,
                              'sha1', artifact['sha1'], offline))
    loader = []
    for coordinate, digest in LOCK[loader_version].items():
        group, artifact, ver = coordinate.split(':')
        url = f"https://maven.fabricmc.net/{group.replace('.', '/')}/{artifact}/{ver}/{artifact}-{ver}.jar"
        path = CACHE / 'loaders' / loader_version / (artifact + '.jar')
        downloads.append((url, path, 'sha256', digest, offline))
        loader.append(path)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        jars = list(executor.map(lambda args: fetch(*args), downloads))
    return game, jars[:-len(loader)], loader


def archive(path, entries):
    # Use stable timestamps and include only the files explicitly selected below.
    with ZipFile(path, 'w') as output:
        for name, data in sorted(entries.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            output.writestr(info, data, compress_type=ZIP_DEFLATED)


def classpath(paths):
    return os.pathsep.join(str(p) for p in paths)


def source_files():
    paths = [ROOT / p for p in ['LICENSE', 'README.md', 'CHANGELOG.md', 'build.py', 'tests/loader-lock.json']]
    paths.extend(sorted((ROOT / 'tests').rglob('*.java')))
    paths.extend(sorted((ROOT / 'tests').glob('*.py')))
    paths.extend(sorted((ROOT / 'src/main/java').rglob('*.java')))
    paths.extend(RESOURCES / p for p in ['fabric.mod.json', 'signguard.mixins.json', META['icon']])
    return {p.relative_to(ROOT).as_posix(): p.read_bytes() for p in paths}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--java-home', type=Path, required=True, help='JDK 25 directory')
    parser.add_argument('--loader', choices=tuple(LOCK), default='0.19.5')
    parser.add_argument('--offline', action='store_true')
    parser.add_argument('--mod-menu', type=Path, help='Optional Mod Menu JAR to include in the prelaunch test')
    parser.add_argument('--test-dependency', action='append', type=Path, default=[], help='Optional dependency of Mod Menu')
    args = parser.parse_args()
    if META['depends'] != {'fabricloader': '>=0.19.5', 'minecraft': GAME, 'java': '>=25'}:
        raise ValueError('Release dependencies do not match this dedicated build')
    if args.test_dependency and not args.mod_menu:
        parser.error('--test-dependency is only used with --mod-menu')
    java_bin = args.java_home.resolve() / 'bin'
    exe = '.exe' if os.name == 'nt' else ''
    java, javac = (str(java_bin / (name + exe)) for name in ('java', 'javac'))
    game, libs, loader = dependencies(args.loader, args.offline)
    compile_flags = [javac, '--release', '25', '-encoding', 'UTF-8', '-Xlint:deprecation,removal', '-Werror']
    compile_cp = classpath([game, *libs, *loader])
    with tempfile.TemporaryDirectory(dir=CACHE) as temporary:
        work = Path(temporary)
        mod_classes, test_classes, probe_classes = (work / p for p in ('classes', 'tests', 'probe'))
        for d in (mod_classes, test_classes, probe_classes):
            d.mkdir()
        processors = 'org.spongepowered.tools.obfuscation.MixinObfuscationProcessorTargets,' \
                     'org.spongepowered.tools.obfuscation.MixinObfuscationProcessorInjection'
        subprocess.run([*compile_flags, '-proc:full', '--processor-path', classpath(loader), '-processor', processors,
                        '-cp', compile_cp, '-d', str(mod_classes),
                        *sorted((ROOT / 'src/main/java').rglob('*.java'))], check=True)
        javap = str(java_bin / ('javap' + exe))
        subprocess.run([sys.executable, ROOT / 'tests/verify_hook.py', javap, game, mod_classes], check=True)
        subprocess.run([sys.executable, ROOT / 'tests/verify_hook_negative.py', javac, javap, game,
                        classpath([mod_classes, compile_cp])], check=True)
        test_cp = classpath([mod_classes, game, *libs])
        subprocess.run([*compile_flags, '-proc:none', '-cp', test_cp, '-d', str(test_classes),
                        *sorted((ROOT / 'tests').glob('*.java'))], check=True)
        for test in ('SafeSignTextTest', 'GeneratedAudit', 'SignPacketRoundTripTest'):
            subprocess.run([java, '-cp', classpath([test_classes, test_cp]), test], cwd=work, check=True)
        jar = work / (NAME + '.jar')
        files = {p.relative_to(mod_classes).as_posix(): p.read_bytes() for p in mod_classes.rglob('*.class')}
        for r in ('fabric.mod.json', 'signguard.mixins.json', META['icon']):
            files[r] = (RESOURCES / r).read_bytes()
        files['LICENSE'] = (ROOT / 'LICENSE').read_bytes()
        files['META-INF/MANIFEST.MF'] = f"Manifest-Version: 1.0\r\nImplementation-Version: {META['version']}\r\n\r\n".encode()
        archive(jar, files)

        run = work / 'run'
        mods = run / 'mods'
        mods.mkdir(parents=True)
        subprocess.run([*compile_flags, '-proc:none', '-cp', classpath(loader), '-d', str(probe_classes),
                        ROOT / 'tests/probe/LoaderProbe.java'], check=True)
        probe_meta = {'schemaVersion': 1, 'id': 'signguard_loader_probe', 'version': '1.0',
                      'environment': 'client', 'entrypoints': {'preLaunch': ['LoaderProbe']}}
        archive(mods / 'probe.jar', {'fabric.mod.json': json.dumps(probe_meta).encode(),
                                     'LoaderProbe.class': (probe_classes / 'LoaderProbe.class').read_bytes()})
        shutil.copyfile(jar, mods / jar.name)
        for mod in [args.mod_menu, *args.test_dependency]:
            if mod:
                shutil.copyfile(mod, mods / mod.name)
        command = [java, '-Dfabric.gameJarPath=' + str(game), '-Dfabric.gameVersion=' + GAME,
                   '-Dsignguard.test.version=' + META['version'],
                   '-Dsignguard.test.modmenu=' + str(bool(args.mod_menu)).lower(), '-cp',
                   classpath([*loader, *libs, game]), 'net.fabricmc.loader.impl.launch.knot.KnotClient',
                   '--gameDir', str(run), '--version', GAME]
        result = subprocess.run(command, cwd=run, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                timeout=120, text=True)
        if result.returncode or 'SIGNGUARD_LOADER_PROBE_OK ' + args.loader not in result.stdout:
            raise RuntimeError(result.stdout[-12000:])
        print('PASS Fabric/Mixin prelaunch:', args.loader, 'with Mod Menu' if args.mod_menu else 'without Mod Menu')
        shutil.copyfile(jar, ROOT / jar.name)
        archive(ROOT / (NAME + '-sources.zip'), source_files())


if __name__ == '__main__':
    main()
