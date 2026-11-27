"""Compile incompatible annotations/handlers and confirm that build checks reject them."""
from pathlib import Path
import subprocess
import sys
import tempfile


def main(javac, javap, game, classpath):
    root = Path(__file__).resolve().parent.parent
    original = (root / 'src/main/java/ro/radu/signguard/mixin/SignEditScreenMixin.java').read_text()
    changes = [
        ('redirect remap', '        remap = false', '        remap = true'),
        ('class remap', 'remap = false)', 'remap = true)'),
        ('required count', 'require = 1', 'require = 0'),
        ('lambda selector', 'lambda$new$0(ZI)', 'lambda$new$0Invalid(ZI)'),
        ('invocation', ';getMessage(IZ)', ';getMessageInvalid(IZ)'),
        ('instance handler', 'private Component signguard', 'private static Component signguard'),
    ]
    with tempfile.TemporaryDirectory(prefix='signguard-hook-test-') as temp:
        base = Path(temp)
        for index, (label, before, after) in enumerate(changes):
            if before not in original: raise RuntimeError('Mutation no longer applies: ' + label)
            folder = base / str(index)
            source = folder / 'src/ro/radu/signguard/mixin/SignEditScreenMixin.java'
            source.parent.mkdir(parents=True)
            source.write_text(original.replace(before, after, 1))
            classes = folder / 'classes'
            subprocess.run([javac, '-Xlint:deprecation,removal', '-Werror', '-proc:none', '--release', '25', '-cp', classpath,
                            '-d', str(classes), str(source)], check=True, capture_output=True, text=True)
            result = subprocess.run([sys.executable, str(root / 'tests/verify_hook.py'), javap,
                                     game, str(classes)], capture_output=True, text=True)
            if result.returncode == 0: raise AssertionError('Verifier accepted incorrect ' + label)
            if 'RuntimeError:' not in result.stderr:
                raise RuntimeError('Verifier failed unexpectedly for ' + label + ': ' + result.stderr)
    print('PASS: rejected all 6 compiled incompatible annotation/handler mutations')

if __name__ == '__main__':
    if len(sys.argv) != 5: raise SystemExit('Usage: verify_hook_negative.py JAVAC JAVAP GAME_JAR CLASSPATH')
    main(*sys.argv[1:])
