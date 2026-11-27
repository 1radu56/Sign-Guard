"""Reject incompatible compiled hooks after real Fabric Intermediary remapping."""
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile


def main(javac, javap, game, classpath, remapper, mappings, named_game):
    root = Path(__file__).resolve().parent.parent
    original = (root / 'src/main/java/ro/radu/signguard/mixin/SignEditScreenMixin.java').read_text()
    java = str(Path(javac).with_name('java.exe' if str(javac).endswith('.exe') else 'java'))
    literal_target = 'value = AbstractSignEditScreen.class'
    string_target = 'targets = "net.minecraft.class_7743"'
    changes = [
        ('public target as string', literal_target, string_target),
        ('extra string target', literal_target, literal_target + ', ' + string_target),
        ('extra class target', literal_target, 'value = {AbstractSignEditScreen.class, Object.class}'),
        ('redirect remap', '        remap = false', '        remap = true'),
        ('class remap', 'remap = false)', 'remap = true)'),
        ('required count', 'require = 1', 'require = 0'),
        ('lambda selector', 'method_49914(ZI)', 'method_49914Invalid(ZI)'),
        ('invocation', ';method_49859(IZ)', ';method_49859Invalid(IZ)'),
        ('handler signature', 'int line, boolean filtered)', 'int line, Boolean filtered)'),
    ]
    with tempfile.TemporaryDirectory(prefix='signguard-fabric-hook-') as temp:
        base = Path(temp)
        for index, (label, before, after) in enumerate(changes):
            if before not in original: raise RuntimeError('Mutation no longer applies: ' + label)
            folder = base / str(index)
            source = folder / 'src/ro/radu/signguard/mixin/SignEditScreenMixin.java'
            source.parent.mkdir(parents=True)
            source.write_text(original.replace(before, after, 1))
            classes = folder / 'classes'
            subprocess.run([javac, '-Xlint:deprecation,removal', '-Werror', '-proc:none', '--release', '21', '-cp', classpath,
                            '-d', str(classes), str(source)], check=True, capture_output=True, text=True)
            raw, runtime = folder / 'named.jar', folder / 'intermediary.jar'
            with zipfile.ZipFile(raw, 'w') as archive:
                for path in classes.rglob('*.class'): archive.write(path, path.relative_to(classes))
            subprocess.run([java, '-jar', remapper, str(raw), str(runtime), mappings,
                            'named', 'intermediary', named_game], check=True, capture_output=True, text=True)
            result = subprocess.run([sys.executable, str(root / 'tests/verify_hook.py'), javap,
                                     game, str(runtime)], capture_output=True, text=True)
            if result.returncode == 0: raise AssertionError('Verifier accepted incorrect ' + label)
            if 'RuntimeError:' not in result.stderr:
                raise RuntimeError('Verifier failed unexpectedly for ' + label + ': ' + result.stderr)
    print(f'PASS: rejected all {len(changes)} incompatible hooks after production Intermediary remapping')

if __name__ == '__main__':
    if len(sys.argv) != 8: raise SystemExit('Usage: verify_hook_negative.py JAVAC JAVAP GAME_JAR CLASSPATH REMAPPER MAPPINGS NAMED_GAME')
    main(*sys.argv[1:])
