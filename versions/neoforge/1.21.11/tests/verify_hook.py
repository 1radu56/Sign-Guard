"""Validate this dedicated compiled redirect against Minecraft 1.21.11 bytecode."""
import re
import subprocess
import sys
from pathlib import Path

OWNER = 'net.minecraft.client.gui.screens.inventory.AbstractSignEditScreen'
HANDLER = 'signguard$safeEditableLine'
SIGNATURE = '(Lnet/minecraft/world/level/block/entity/SignText;IZ)Lnet/minecraft/network/chat/Component;'

def exact_setting(body, name, expected):
    found = re.findall(r'(?m)^\s*' + re.escape(name) + r'=(\S+)\s*$', body)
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
    owners = re.findall(r'value=\[class L([^;]+);\]', annotations[0])
    if owners != [OWNER.replace('.', '/')] or re.search(r'(?m)^\s*targets=', annotations[0]):
        raise RuntimeError('Expected only the public sign editor class literal')
    members = re.split(r'(?m)^  (?=(?:public|private|protected|static)\b)', mixin)
    handlers = [b for b in members if HANDLER + '(' in b.split('\n', 1)[0]]
    if len(handlers) != 1: raise RuntimeError('Expected one redirect handler')
    handler = handlers[0]
    if 'ACC_STATIC' in handler.split('Code:', 1)[0]: raise RuntimeError('Minecraft 1.21.11 redirect handler must be an instance method')
    if 'descriptor: ' + SIGNATURE + '\n' not in handler: raise RuntimeError('Unexpected handler signature')
    if 'org.spongepowered.asm.mixin.injection.Redirect(' not in handler: raise RuntimeError('Redirect attached to wrong handler')
    selectors = re.findall(r'method=\["([^"\n]+)"\]', redirect)
    targets = re.findall(r'target="([^"\n]+)"', redirect)
    if len(selectors) != 1 or len(targets) != 1: raise RuntimeError('Expected one method and invocation target')
    if re.findall(r'value="([^"\n]+)"', redirect) != ['INVOKE']: raise RuntimeError('Expected INVOKE injection point')
    expected_selector = 'lambda$new$0(ZI)Lnet/minecraft/network/chat/Component;'
    if selectors[0] != expected_selector: raise RuntimeError('Unexpected Minecraft 1.21.11 lambda selector')
    descriptor = '(ZI)Lnet/minecraft/network/chat/Component;'
    game = inspect(game_jar, OWNER, '-s', '-c')
    blocks = re.split(r'(?m)^  (?=(?:public|private|protected|static)\b)', game)
    matches = [b for b in blocks if 'lambda$new$0(' in b.split('\n', 1)[0]
               and 'descriptor: ' + descriptor + '\n' in b]
    if len(matches) != 1: raise RuntimeError('Lambda descriptor did not match exactly once')
    if targets[0] != 'Lnet/minecraft/world/level/block/entity/SignText;getMessage(IZ)Lnet/minecraft/network/chat/Component;':
        raise RuntimeError('Unexpected invocation target')
    needle = 'net/minecraft/world/level/block/entity/SignText.getMessage:(IZ)Lnet/minecraft/network/chat/Component;'
    calls = [line for line in matches[0].splitlines()
             if re.search(r'\b(?:invokeinterface|invokevirtual|invokestatic|invokespecial)\b', line)
             and ('// InterfaceMethod ' + needle in line or '// Method ' + needle in line)]
    if len(calls) != 1: raise RuntimeError('Expected one target invocation, found ' + str(len(calls)))
    print('PASS: redirect/class annotation constraints, instance handler, 1.21.11 lambda and unique invocation')

if __name__ == '__main__':
    if len(sys.argv) != 4: raise SystemExit('Usage: verify_hook.py JAVAP GAME_JAR COMPILED_CLASSES')
    verify(*(Path(arg) for arg in sys.argv[1:]))
