#!/usr/bin/env python3
"""Build a dedicated SignGuard NeoForge client mod and verify it in the native loader."""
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
import zipfile

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
GAME, NEO = "26.2", "26.2.0.93"
MC_META = "09165f570b16394790c4e37c93b0918729615d17"
INSTALLER_SHA256 = "7618883b9d87186281da2bd2a5e9a11af042ed15112bb63ccfc62bb0230ca699"
VERSION = f"0.1.8+mc{GAME}-neoforge"
NAME = "signguard-" + VERSION


def fetch(url, path, algo, expected, offline):
    def good(data):
        return hashlib.new(algo, data).hexdigest() == expected
    if path.is_file() and good(path.read_bytes()):
        return path
    if offline:
        raise RuntimeError(f"Missing or invalid offline dependency: {path}")
    with urllib.request.urlopen(url, timeout=90) as res:
        data = res.read()
    if not good(data):
        raise ValueError(f"Checksum mismatch: {path.name}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def pack(path, entries):
    with zipfile.ZipFile(path, "w") as jar:
        for name, contents in sorted(entries.items()):
            info = zipfile.ZipInfo(name)
            info.external_attr = 0o100644 << 16
            jar.writestr(info, contents, compress_type=zipfile.ZIP_DEFLATED)


def cp(paths):
    return os.pathsep.join(map(str, paths))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--java-home", required=True, type=Path)
    cli.add_argument("--offline", action="store_true")
    opts = cli.parse_args()
    bins = opts.java_home.resolve() / "bin"
    ext = ".exe" if os.name == "nt" else ""
    java, javac, javap = [bins / (x + ext) for x in ("java", "javac", "javap")]
    BUILD.mkdir(exist_ok=True)
    libs = BUILD / "libraries"

    def get(url, path, algo, digest):
        return fetch(url, path, algo, digest, opts.offline)

    version_path = get(f"https://piston-meta.mojang.com/v1/packages/{MC_META}/{GAME}.json",
                       BUILD / "game.json", "sha1", MC_META)
    game = json.loads(version_path.read_bytes())
    if game["id"] != GAME or game["javaVersion"]["majorVersion"] != 25:
        raise ValueError("Mismatched game metadata")
    art = game["downloads"]["client"]
    vanilla = get(art["url"], BUILD / "client.jar", "sha1", art["sha1"])
    installer_name = f"neoforge-{NEO}-installer.jar"
    installer = get(f"https://maven.neoforged.net/releases/net/neoforged/neoforge/{NEO}/{installer_name}",
                    BUILD / installer_name, "sha256", INSTALLER_SHA256)
    with zipfile.ZipFile(installer) as z:
        profile = json.loads(z.read("install_profile.json"))
        launch = json.loads(z.read("version.json"))
        patch = z.read(profile["data"]["BINPATCH"]["client"].lstrip("/"))
    if profile["version"] != "neoforge-" + NEO or launch["inheritsFrom"] != GAME:
        raise ValueError("Mismatched native loader metadata")

    # No window is opened, so the platform-specific native classifiers are unnecessary.
    game_libs = [l for l in game["libraries"] if l.get("downloads", {}).get("artifact") and "natives-" not in l["name"]]
    loc = lambda l: libs / l["downloads"]["artifact"]["path"]
    artifacts = {loc(l): l["downloads"]["artifact"] for l in game_libs + profile["libraries"] + launch["libraries"]}
    def download(pair):
        path, item = pair
        return get(item["url"], path, "sha1", item["sha1"])
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(download, artifacts.items()))
    installer_tool = next(loc(l) for l in profile["libraries"] if l["name"].startswith("net.neoforged.installertools:installertools:"))
    universal = next(loc(l) for l in profile["libraries"] if l["name"] == f"net.neoforged:neoforge:{NEO}:universal")
    # Reproduce the launcher's classpath: loader-selected coordinates take precedence over game libraries.
    bootstrap, seen = [], set()
    for l in launch["libraries"] + game_libs:
        group, name, _, *cls = l["name"].split(":")
        key = (group, name, *cls)
        if key not in seen:
            seen.add(key)
            bootstrap.append(loc(l))
    patched = libs / "net/neoforged/minecraft-client-patched" / NEO / f"minecraft-client-patched-{NEO}.jar"
    patched.parent.mkdir(parents=True, exist_ok=True)
    flags = [javac, "--release", "25", "-encoding", "UTF-8", "-Xlint:deprecation,removal", "-Werror"]
    test_flags = [*flags, "-proc:none"]
    # Use only the Mixin processor and ASM versions pinned by this native loader.
    processor_libs = {":".join(l["name"].split(":")[:2]): loc(l) for l in launch["libraries"]}
    processor_cp = cp(processor_libs[k] for k in ("net.fabricmc:sponge-mixin", "org.ow2.asm:asm", "org.ow2.asm:asm-tree"))
    processors = ",".join("org.spongepowered.tools.obfuscation.MixinObfuscationProcessor" + kind for kind in ("Targets", "Injection"))
    with tempfile.TemporaryDirectory(dir=BUILD) as temp:
        work = Path(temp)
        binpatch = work / "client.lzma"
        binpatch.write_bytes(patch)
        patched.unlink(missing_ok=True)
        run = lambda argv: subprocess.run(argv, cwd=work, check=True)
        run([java, "-Xmx512m", "-jar", installer_tool, "--task", "PROCESS_MINECRAFT_JAR",
             "--no-mod-manifest", "--input", vanilla, "--output", patched, "--extract-libraries-to", libs,
             "--apply-patches", binpatch])
        classes, tests, probe = [work / n for n in ("mod", "tests", "probe")]
        for d in (classes, tests, probe): d.mkdir()
        build_cp = cp([patched, universal, *bootstrap])
        run([*flags, "-proc:full", "--processor-path", processor_cp, "-processor", processors,
             "-cp", build_cp, "-d", classes, *sorted((ROOT / "src/main/java").rglob("*.java"))])
        run([sys.executable, ROOT / "tests/verify_hook.py", javap, patched, classes])
        run([sys.executable, ROOT / "tests/verify_hook_negative.py", javac, javap, patched, cp([classes, build_cp])])
        direct = cp([classes, vanilla, *(loc(l) for l in game_libs)])
        run([*test_flags, "-cp", direct, "-d", tests, *sorted((ROOT / "tests").glob("*.java"))])
        for t in ("SafeSignTextTest", "GeneratedAudit", "SignPacketRoundTripTest"):
            run([java, "-Xmx384m", "-cp", cp([tests, direct]), t])
        res = ROOT / "src/main/resources"
        files = {f.relative_to(classes).as_posix(): f.read_bytes() for f in classes.rglob("*.class")}
        for name in ("signguard.mixins.json", "META-INF/neoforge.mods.toml", "assets/signguard/icon.png"):
            files[name] = (res / name).read_bytes()
        files["LICENSE"] = (ROOT / "LICENSE").read_bytes()
        files["META-INF/MANIFEST.MF"] = f"Manifest-Version: 1.0\r\nImplementation-Title: SignGuard\r\nImplementation-Version: {VERSION}\r\n\r\n".encode()
        mods = work / "run/mods"
        mods.mkdir(parents=True)
        jar = mods / (NAME + ".jar")
        pack(jar, files)
        run([*test_flags, "-cp", cp(bootstrap), "-d", probe, ROOT / "tests/probe/NativeProbe.java"])
        run([java, "-Xmx640m", "-XX:ActiveProcessorCount=2", "-DlibraryDirectory=" + str(libs),
             "-Dsignguard.probe.version=" + VERSION, "--add-opens", "java.base/java.lang.invoke=ALL-UNNAMED",
             "--add-exports", "jdk.naming.dns/com.sun.jndi.dns=java.naming", "-cp", cp([probe, *bootstrap]),
             "NativeProbe", "--gameDir", mods.parent, *launch["arguments"]["game"]])
        shutil.copyfile(jar, ROOT / jar.name)
    sources = {n: (ROOT / n).read_bytes() for n in ("build.py","README.md","CHANGELOG.md","LICENSE")}
    for folder in ("src", "tests"):
        for f in (ROOT / folder).rglob("*"):
            if f.is_file() and f.suffix in (".java",".py",".png",".toml",".json"):
                sources[f.relative_to(ROOT).as_posix()] = f.read_bytes()
    pack(ROOT / (NAME + "-sources.zip"), sources)
    print("Built:", NAME + ".jar")


if __name__ == "__main__":
    main()
