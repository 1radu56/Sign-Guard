#!/usr/bin/env python3
"""Build against the locked, official Forge and Minecraft APIs; Python 3.11+, JDK 25."""
import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import urllib.request
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / 'build'
RES = ROOT / 'src/main/resources'
LOCK = json.loads((ROOT / 'build-lock.json').read_bytes())


def fetch(url, path, sha1, offline):
    if path.is_file() and hashlib.sha1(path.read_bytes()).hexdigest() == sha1:
        return path
    if offline:
        raise ValueError('Missing or invalid cached dependency: ' + str(path))
    request = urllib.request.Request(url, headers={'User-Agent': 'SignGuard-build'})
    with urllib.request.urlopen(request, timeout=120) as response:
        data = response.read()
    if hashlib.sha1(data).hexdigest() != sha1:
        raise ValueError('Checksum mismatch: ' + path.name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def pack(path, entries):
    with ZipFile(path, 'w') as out:
        for name, data in sorted(entries.items()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            out.writestr(entry, data, compress_type=ZIP_DEFLATED)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--java-home', type=Path, required=True)
    parser.add_argument('--offline', action='store_true')
    args = parser.parse_args()
    game, forge = LOCK['game'], LOCK['forge']
    major = int(forge.split('.')[0])
    meta = tomllib.loads((RES / 'META-INF/mods.toml').read_text(encoding='utf-8'))
    version = meta['mods'][0]['version']
    requires = {dep['modId']: dep['versionRange'] for dep in meta['dependencies']['signguard']}
    if meta.get('clientSideOnly') is not True or not version.endswith(f'+mc{game}-forge') or requires != {'forge':f'[{forge},{major+1})', 'minecraft':f'[{game}]'}:
        raise ValueError('Build lock and native mod metadata disagree')
    name = 'signguard-' + version
    java_bin = args.java_home.resolve() / 'bin'
    ext = '.exe' if os.name == 'nt' else ''
    java, javac, javap = (str(java_bin / (tool + ext)) for tool in ('java','javac','javap'))
    sha = LOCK['game_metadata_sha1']
    info = json.loads(fetch(f'https://piston-meta.mojang.com/v1/packages/{sha}/{game}.json',
                            CACHE / 'version.json', sha, args.offline).read_bytes())
    if info['id'] != game or info['javaVersion']['majorVersion'] != 25:
        raise ValueError('Unexpected game or Java version')
    client = info['downloads']['client']
    gamejar = fetch(client['url'], CACHE / 'client.jar', client['sha1'], args.offline)
    deps = [(lib['downloads']['artifact'], 'libs') for lib in info['libraries']
            if 'artifact' in lib.get('downloads', {}) and 'natives-' not in lib['name']]
    deps += [(lib, 'forge') for lib in LOCK['compile_libraries']]

    def library(item):
        data, subdir = item
        return fetch(data['url'], CACHE / subdir / Path(data['path']).name, data['sha1'], args.offline)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        libs = list(pool.map(library, deps))
    mixin = next(p for p in libs if p.parent.name == 'forge' and p.name.startswith('mixin-'))
    processor_deps = [library((data, 'processor')) for data in LOCK['processor_libraries']]
    # Mixin's annotation processors load ASM and the game's Guava/Gson at compile time.
    processor_support = [p for p in libs if p.name.startswith(('gson-', 'guava-'))]
    processor_path = os.pathsep.join(map(str, [mixin, *processor_deps, *processor_support]))
    processors = ('org.spongepowered.tools.obfuscation.MixinObfuscationProcessorTargets,'
                  'org.spongepowered.tools.obfuscation.MixinObfuscationProcessorInjection')
    cp = os.pathsep.join(map(str,[gamejar,*libs]))
    flags = [javac,'--release','21','-encoding','UTF-8','-Xlint:deprecation,removal','-Werror']
    with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
        wd = Path(tmp)
        classes, tests = wd / 'classes', wd / 'tests'
        classes.mkdir(); tests.mkdir()
        subprocess.run([*flags,'-proc:full','--processor-path',processor_path,'-processor',processors,'-cp',cp,'-d',str(classes),*sorted((ROOT/'src/main/java').rglob('*.java'))],check=True)
        testcp = os.pathsep.join([str(classes),cp])
        subprocess.run([*flags,'-proc:none','-cp',testcp,'-d',str(tests),*sorted((ROOT/'tests').glob('*.java'))],check=True)
        runtimecp = os.pathsep.join([str(tests),testcp])
        for test in ['SafeSignTextTest','GeneratedAudit','SignPacketRoundTripTest']:
            subprocess.run([java,'-Xmx512m','-cp',runtimecp,test],cwd=wd,check=True)
        subprocess.run([java,'-Xmx768m','-cp',runtimecp,'ResourcePackTest',str(RES/'pack.mcmeta')],cwd=wd,check=True)
        for script, params in [('verify_hook', [javap, gamejar, classes]),
                               ('verify_hook_negative', [javac, javap, gamejar, testcp]),
                               ('verify_mixin', [javap, mixin, classes, RES/'signguard.mixins.json'])]:
            subprocess.run([sys.executable, str(ROOT/'tests'/(script+'.py')), *map(str,params)],cwd=wd,check=True)
        entries = {p.relative_to(classes).as_posix(): p.read_bytes() for p in classes.rglob('*.class')}
        for r in ('META-INF/mods.toml', 'assets/signguard/icon.png', 'signguard.mixins.json', 'pack.mcmeta'):
            entries[r] = (RES / r).read_bytes()
        entries['LICENSE'] = (ROOT/'LICENSE').read_bytes()
        entries['META-INF/MANIFEST.MF'] = (
            f'Manifest-Version: 1.0\r\nImplementation-Title: SignGuard\r\nImplementation-Version: {version}\r\n'
            'MixinConfigs: signguard.mixins.json\r\n\r\n').encode()
        pack(ROOT/(name+'.jar'),entries)
    sources = {f:(ROOT/f).read_bytes() for f in ['build.py','build-lock.json','README.md','CHANGELOG.md','LICENSE']}
    for directory in ('src','tests'):
        for p in (ROOT/directory).rglob('*'):
            if p.is_file() and p.suffix in {'.java','.py','.json','.toml','.png','.mcmeta'}:
                sources[p.relative_to(ROOT).as_posix()] = p.read_bytes()
    pack(ROOT/(name+'-sources.zip'),sources)
    print(name + '.jar:', hashlib.sha256((ROOT/(name+'.jar')).read_bytes()).hexdigest())


if __name__ == '__main__':
    main()
