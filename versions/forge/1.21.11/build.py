#!/usr/bin/env python3
"""Build the dedicated Forge release using verified Mojang, Forge and build-tool inputs."""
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
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / 'build'
RES = ROOT / 'src/main/resources'
LOCK = json.loads((ROOT / 'build-lock.json').read_bytes())
REMAP_URL = 'https://maven.fabricmc.net/net/fabricmc/tiny-remapper/0.10.4/tiny-remapper-0.10.4-fat.jar'
REMAP_SHA256 = 'aff82c3e052d031be8cba33f97a5e4d1b0098f6a9e942f4457706f751b4032b2'


def fetch(url, path, checksum, algorithm, offline):
    if path.is_file() and hashlib.new(algorithm, path.read_bytes()).hexdigest() == checksum:
        return path
    if offline:
        raise RuntimeError(f'Missing or invalid offline dependency: {path.name}')
    request = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (SignGuard build)'})
    with urllib.request.urlopen(request, timeout=120) as response:
        data = response.read()
    if hashlib.new(algorithm, data).hexdigest() != checksum:
        raise ValueError('Checksum mismatch: ' + path.name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def archive(target, entries):
    with ZipFile(target, 'w') as output:
        for name, data in sorted(entries.items()):
            item = ZipInfo(name)
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            output.writestr(item, data, compress_type=ZIP_DEFLATED)


def cp(*paths):
    return os.pathsep.join(map(str, paths))


def main():
    opt = argparse.ArgumentParser()
    opt.add_argument('--java-home', required=True, type=Path)
    opt.add_argument('--offline', action='store_true')
    args = opt.parse_args()
    def obtain(source, target):
        return fetch(source['url'], target, source['sha1'], 'sha1', args.offline)
    game = LOCK['minecraft']
    forge = LOCK['forge']
    mod = tomllib.loads((RES/'META-INF/mods.toml').read_text(encoding='utf-8'))
    release = mod['mods'][0]['version']
    assert mod['clientSideOnly'] and release.endswith(f'+mc{game}-forge')
    assert mod['dependencies']['signguard'][0]['versionRange'] == f"[{forge},{int(forge.split('.')[0]) + 1})"
    name = 'signguard-' + release
    metadata = json.loads(obtain(LOCK['version'], CACHE / 'game.json').read_bytes())
    assert metadata['id'] == game and metadata['javaVersion']['majorVersion'] == LOCK['java'] == 21
    downloads = metadata['downloads']
    client = obtain(downloads['client'], CACHE / 'client.jar')
    mappings = obtain(downloads['client_mappings'], CACHE / 'client-mappings.txt')
    remapper = fetch(REMAP_URL, CACHE / 'tiny-remapper.jar', REMAP_SHA256, 'sha256', args.offline)
    artifacts = [lib['downloads']['artifact'] for lib in metadata['libraries']
                 if 'artifact' in lib.get('downloads', {}) and 'natives-' not in lib['name']]
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        libs = list(pool.map(lambda x: obtain(x, CACHE / 'vanilla-libs' / Path(x['path']).name), artifacts))
        loader = list(pool.map(lambda x: obtain(x, CACHE / 'loader-libs' / Path(x['path']).name), LOCK['loader']))
    bin_dir = args.java_home.resolve()/'bin'
    java, javac, javap = [str(bin_dir / (key + ('.exe' if os.name == 'nt' else ''))) for key in ('java','javac','javap')]
    flags = [javac, '--release','21','-encoding','UTF-8','-Xlint:deprecation,removal','-Werror']
    with tempfile.TemporaryDirectory(dir=CACHE) as temp_dir:
        work = Path(temp_dir)
        tools, classes, tests = (work / x for x in ['tools', 'classes', 'tests'])
        for d in (tools, classes, tests):
            d.mkdir()
        subprocess.run([*flags, '-proc:none', '-cp', remapper, '-d', tools, *sorted((ROOT/'tools').glob('*.java'))], check=True)
        toolcp = cp(tools, remapper)
        tiny = work/'mappings.tiny'
        named = work/'client-mojmap.jar'
        subprocess.run([java, '-Xmx768m', '-cp', toolcp, 'ConvertMappings', mappings, tiny], check=True)
        with (CACHE/'remap.log').open('w') as log:
            subprocess.run([java, '-XX:ActiveProcessorCount=4', '-Xmx1200m', '-cp', toolcp, 'Remap', client, named, tiny,
                            'target', 'source'], stdout=log, stderr=subprocess.STDOUT, check=True)
        compile_cp = cp(named,*loader,*libs)
        # Use the pinned Forge Mixin, the game's Gson/Guava, and ASM from the build-time remapper.
        processors = ('org.spongepowered.tools.obfuscation.MixinObfuscationProcessorTargets,'
                      'org.spongepowered.tools.obfuscation.MixinObfuscationProcessorInjection')
        subprocess.run([*flags,'-proc:full','--processor-path',cp(*loader,*libs,remapper),'-processor',processors,
                        '-cp',compile_cp,'-d',classes,*sorted((ROOT/'src/main/java').rglob('*.java'))],check=True)
        test_cp = cp(classes,named,*libs,client)
        subprocess.run([*flags,'-proc:none','-cp',test_cp,'-d',tests,*sorted((ROOT/'tests').glob('*.java'))],check=True)
        for test in ('SafeSignTextTest','GeneratedAudit','SignPacketRoundTripTest'):
            subprocess.run([java,'-Xmx512m','-cp',cp(tests,test_cp),test],cwd=work,check=True)
        subprocess.run([sys.executable,ROOT/'tests/verify_hook.py',javap,named,classes],check=True)
        subprocess.run([java,'-Xmx512m','-cp',cp(tests,test_cp),'ResourcePackTest',RES],cwd=work,check=True)
        subprocess.run([sys.executable,ROOT/'tests/verify_hook_negative.py',javac,javap,named,cp(classes,compile_cp)],check=True)
        # Forge's own mod list must use the same namespace as the compiled redirect.
        forge_ui = subprocess.check_output([javap,'-c','-p','-classpath',cp(*loader),
                                            'net.minecraftforge.client.gui.ModListScreen'],text=True)
        if 'net/minecraft/network/chat/Component.translatable:' not in forge_ui:
            raise RuntimeError('Forge runtime does not use the expected official namespace')
        output = {f.relative_to(classes).as_posix():f.read_bytes() for f in classes.rglob('*.class')}
        for key in ['assets/signguard/icon.png','META-INF/mods.toml','signguard.mixins.json','pack.mcmeta']:
            output[key] = (RES/key).read_bytes()
        output['LICENSE'] = (ROOT/'LICENSE').read_bytes()
        output['META-INF/MANIFEST.MF'] = (f'Manifest-Version: 1.0\r\nImplementation-Title: SignGuard\r\n'
              f'Implementation-Version: {release}\r\nMixinConfigs: signguard.mixins.json\r\n\r\n').encode()
        archive(ROOT/(name+'.jar'), output)
    files = {key:(ROOT/key).read_bytes() for key in ['LICENSE','README.md','CHANGELOG.md','build.py','build-lock.json']}
    for sub in ['src','tools','tests']:
        for f in (ROOT/sub).rglob('*'):
            if f.is_file() and f.suffix in {'.java','.py','.json','.png','.toml','.mcmeta'}:
                files[f.relative_to(ROOT).as_posix()] = f.read_bytes()
    archive(ROOT/(name+'-sources.zip'), files)
    print('Built',name, 'using Mojang mappings and Forge', forge)


if __name__ == '__main__':
    main()
