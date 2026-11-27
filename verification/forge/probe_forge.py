"""Probe an installed official Forge client profile in a temporary game directory."""
import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path


def allowed(library):
    rules = library.get('rules')
    if rules is None:
        return True
    os_name = {'Linux': 'linux', 'Darwin': 'osx', 'Windows': 'windows'}.get(platform.system())
    result = False
    for rule in rules:
        target = rule.get('os', {})
        if ('name' in target and target['name'] != os_name
                or 'arch' in target and not re.fullmatch(target['arch'], platform.machine())
                or 'version' in target and not re.search(target['version'], platform.version())):
            continue
        if rule.get('features'):
            continue
        result = rule['action'] == 'allow'
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--minecraft-dir', type=Path, required=True, help='Launcher installation containing versions/ and libraries/')
    parser.add_argument('--profile', required=True, help='Installed client profile ID, e.g. 1.21.1-forge-52.1.20')
    parser.add_argument('--java-home', type=Path, required=True)
    parser.add_argument('--mod', type=Path, required=True)
    args = parser.parse_args()
    install, jdk, mod = (p.resolve() for p in (args.minecraft_dir, args.java_home, args.mod))
    def version(id_):
        return json.loads((install / 'versions' / id_ / (id_ + '.json')).read_bytes())
    forge = version(args.profile)
    game_id = forge['inheritsFrom']
    game = version(game_id)
    if forge['mainClass'] != 'net.minecraftforge.bootstrap.ForgeBootstrap':
        raise ValueError('Expected an official ForgeBootstrap client profile')
    lib_dir = install / 'libraries'
    seen = set()
    libs = []
    for lib in forge['libraries'] + game['libraries']:
        if not allowed(lib):
            continue
        coordinate = lib['name'].split(':')
        key = tuple(coordinate[:2] + coordinate[3:])
        artifact = lib.get('downloads', {}).get('artifact')
        if key not in seen and artifact:
            libs.append(lib_dir / artifact['path'])
            seen.add(key)
    libs.append(install / 'versions' / game_id / (game_id + '.jar'))
    for jar in libs + [mod]:
        if not jar.is_file():
            raise FileNotFoundError(jar)
    exe = '.exe' if os.name == 'nt' else ''
    with tempfile.TemporaryDirectory(prefix='signguard-forge-') as td:
        work = Path(td)
        classes = work / 'classes'
        classes.mkdir()
        subprocess.run([jdk/'bin'/('javac'+exe), '-proc:none', '-Xlint:deprecation,removal', '-Werror', '-d', classes,
                        Path(__file__).with_name('ForgeProbe.java')], check=True)
        agent = work / 'probe-agent.jar'
        with zipfile.ZipFile(agent, 'w') as z:
            z.writestr('META-INF/MANIFEST.MF', b'Manifest-Version: 1.0\r\nPremain-Class: ForgeProbe\r\n\r\n')
            for f in classes.glob('*.class'):
                z.write(f, f.name)
        run = work / 'instance'
        for d in ('mods', 'config', 'assets'):
            (run / d).mkdir(parents=True, exist_ok=True)
        shutil.copyfile(mod, run/'mods'/mod.name)
        (run/'config/fml.toml').write_text('earlyWindowControl = false\nversionCheck = false\n', encoding='utf-8')
        command = [jdk/'bin'/('java'+exe), '-XX:ActiveProcessorCount=3', '-Xmx1G',
                   '-javaagent:'+str(agent), '-Djava.awt.headless=true', '-DignoreList=probe-agent.jar',
                   '-DlibraryDirectory='+str(lib_dir), '-cp', os.pathsep.join(map(str, libs)), forge['mainClass'],
                   '--launchTarget', 'forge_client', '--version', args.profile, '--gameDir', str(run),
                   '--assetsDir', str(run/'assets'), '--assetIndex', game['assetIndex']['id'],
                   '--accessToken', '0', '--username', 'Test', '--versionType', 'release']
        result = subprocess.run(command, cwd=run, capture_output=True, text=True, timeout=120)
        log = result.stdout + result.stderr
        if result.returncode or 'SIGNGUARD_FORGE_HOOK_OK' not in log:
            raise RuntimeError(log[-12000:])
    print(f'PASS {args.profile}: Forge applied the SignGuard redirect in the sign editor')


if __name__ == '__main__':
    main()
