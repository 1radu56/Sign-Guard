"""Validate this dedicated compiled redirect against Minecraft 1.21.1 bytecode."""
import re
import subprocess
import sys
from pathlib import Path

OWNER = 'net.minecraft.class_7743'
HANDLER = 'signguard$safeEditableLine'
SIGNATURE = '(Lnet/minecraft/class_8242;IZ)Lnet/minecraft/class_2561;'

def exact_setting(body, name, expected):
    found = re.findall(r'(?m)^[ \t]*' + re.escape(name) + r'=([^\n]+)$', body)
    if found != [expected]:
        raise RuntimeError('Incorrect annotation setting ' + name + ': ' + repr(found))

def verify(javap, game_jar, classes):
    def inspect(cp, name, *flags):
        return subprocess.check_output([str(javap), '-p', *flags, '-classpath', str(cp), name], text=True)
    mixin = inspect(classes, 'ro.radu.signguard.mixin.SignEditScreenMixin', '-v')
    bodies = re.findall(r'(?ms)^\s+org\.spongepowered\.asm\.mixin\.injection\.Redirect\(\n(.*?)^        \)', mixin)
    if len(bodies) != 1: raise RuntimeError('Expected exactly one redirect annotation')
    redirect = bodies[0]
    for name in ['require', 'expect', 'allow']: exact_setting(redirect, name, '1')
    exact_setting(redirect, 'remap', 'false')
    annotations = re.findall(r'(?ms)^    org\.spongepowered\.asm\.mixin\.Mixin\(\n(.*?)^    \)', mixin)
    if len(annotations) != 1: raise RuntimeError('Expected exactly one class Mixin annotation')
    exact_setting(annotations[0], 'remap', 'false')
    exact_setting(annotations[0], 'value', '[class L' + OWNER.replace('.', '/') + ';]')
    if re.search(r'(?m)^[ \t]*targets=', annotations[0]):
        raise RuntimeError('Public editor target must use only the class literal')
    members = re.split(r'(?m)^  (?=(?:public|private|protected|static)\b)', mixin)
    handlers = [b for b in members if HANDLER + '(' in b.split('\n', 1)[0]]
    if len(handlers) != 1: raise RuntimeError('Expected one redirect handler')
    handler = handlers[0]
    if 'descriptor: ' + SIGNATURE + '\n' not in handler: raise RuntimeError('Unexpected handler signature')
    if 'org.spongepowered.asm.mixin.injection.Redirect(' not in handler: raise RuntimeError('Redirect attached to wrong handler')
    selectors = re.findall(r'method=\["([^"\n]+)"\]', redirect)
    targets = re.findall(r'target="([^"\n]+)"', redirect)
    if len(selectors) != 1 or len(targets) != 1: raise RuntimeError('Expected one method and invocation target')
    if re.findall(r'value="([^"\n]+)"', redirect) != ['INVOKE']: raise RuntimeError('Expected INVOKE injection point')
    expected_selector = 'method_49914(ZI)Lnet/minecraft/class_2561;'
    if selectors[0] != expected_selector: raise RuntimeError('Unexpected Minecraft 1.21.1 lambda selector')
    descriptor = '(ZI)Lnet/minecraft/class_2561;'
    game = inspect(game_jar, OWNER, '-s', '-c')
    blocks = re.split(r'(?m)^  (?=(?:public|private|protected|static)\b)', game)
    matches = [b for b in blocks if 'method_49914(' in b.split('\n', 1)[0]
               and 'descriptor: ' + descriptor + '\n' in b]
    if len(matches) != 1: raise RuntimeError('Lambda descriptor did not match exactly once')
    if 'static' in matches[0].split('\n', 1)[0].split():
        raise RuntimeError('Expected a non-static Minecraft 1.21.1 sign editor method')
    if targets[0] != 'Lnet/minecraft/class_8242;method_49859(IZ)Lnet/minecraft/class_2561;':
        raise RuntimeError('Unexpected invocation target')
    needle = 'net/minecraft/class_8242.method_49859:(IZ)Lnet/minecraft/class_2561;'
    calls = [line for line in matches[0].splitlines()
             if re.search(r'\b(?:invokeinterface|invokevirtual|invokestatic|invokespecial)\b', line)
             and ('// InterfaceMethod ' + needle in line or '// Method ' + needle in line)]
    if len(calls) != 1: raise RuntimeError('Expected one target invocation, found ' + str(len(calls)))
    print('PASS: redirect/class annotation constraints, handler signature, production 1.21.1 lambda and unique invocation')

if __name__ == '__main__':
    if len(sys.argv) != 4: raise SystemExit('Usage: verify_hook.py JAVAP GAME_JAR COMPILED_CLASSES')
    verify(*(Path(arg) for arg in sys.argv[1:]))
