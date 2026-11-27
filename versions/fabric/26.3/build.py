#!/usr/bin/env python3
"""Build and test SignGuard against the official Minecraft 26.3 client. Python 3.9+, JDK 25."""
import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
RES = ROOT / "src/main/resources"
GAME = "26.3"
META_SHA1 = "daeed026145a189ff7234dcd8ed5b916dc18fa9b"
MIXIN_URL = "https://maven.fabricmc.net/net/fabricmc/sponge-mixin/0.17.4+mixin.0.8.7/sponge-mixin-0.17.4+mixin.0.8.7.jar"
MIXIN_SHA256 = "1f0ae44db7295f8626f33b1dc0ad7f043d8954a8d6847247875fcc5dfcecc934"
# Build-only dependencies of the Mixin processors; share the cached Fabric 0.19.5 artifacts.
ASM_VERSION = "9.10.1"
PROCESSOR_ASM = {
    "asm": "ed825d10ab1399c8c0cb669e688cf0c8c82629b4c8399b58352b68e92ca10fcb",
    "asm-tree": "3dfb0d5b6a106cd40b5b250e39935fbf2f927f4477546a5369a3ac609cf0506b",
}
MIXIN_PROCESSORS = ("org.spongepowered.tools.obfuscation.MixinObfuscationProcessorTargets",
                    "org.spongepowered.tools.obfuscation.MixinObfuscationProcessorInjection")


def get(url, path, algorithm, digest, offline):
    if path.is_file() and hashlib.new(algorithm, path.read_bytes()).hexdigest() == digest:
        return path
    if offline:
        raise RuntimeError(f"Missing or invalid cached artifact: {path}")
    with urllib.request.urlopen(url, timeout=120) as response:
        raw = response.read()
    if hashlib.new(algorithm, raw).hexdigest() != digest:
        raise RuntimeError(f"Checksum mismatch: {path.name}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return path


def game_libraries(metadata):
    return [entry["downloads"]["artifact"] for entry in metadata["libraries"]
            if "artifact" in entry.get("downloads", {}) and "natives-" not in entry["name"]]


def pack(target, files):
    with zipfile.ZipFile(target, "w") as archive:
        for name, data in sorted(files.items()):
            entry = zipfile.ZipInfo(name)
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--java-home", required=True, type=Path)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    exe = ".exe" if os.name == "nt" else ""
    java, javac = [str(args.java_home.resolve() / "bin" / (name + exe)) for name in ("java", "javac")]
    meta = json.loads(get(f"https://piston-meta.mojang.com/v1/packages/{META_SHA1}/{GAME}.json",
                          BUILD / "version.json", "sha1", META_SHA1, args.offline).read_bytes())
    if meta["id"] != GAME or meta["javaVersion"]["majorVersion"] != 25:
        raise RuntimeError("Unexpected Minecraft version or Java requirement")
    client = meta["downloads"]["client"]
    jar = get(client["url"], BUILD / "client.jar", "sha1", client["sha1"], args.offline)
    mixin = get(MIXIN_URL, BUILD / "mixin.jar", "sha256", MIXIN_SHA256, args.offline)
    processor_jars = [
        get(f"https://maven.fabricmc.net/org/ow2/asm/{name}/{ASM_VERSION}/{name}-{ASM_VERSION}.jar",
            BUILD / "loader-tests" / "0.19.5" / f"{name}.jar", "sha256", digest, args.offline)
        for name, digest in PROCESSOR_ASM.items()
    ]
    processor_path = os.pathsep.join(map(str, (mixin, *processor_jars)))

    def library(item):
        return get(item["url"], BUILD / "libs" / Path(item["path"]).name, "sha1", item["sha1"], args.offline)
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        libs = list(pool.map(library, game_libraries(meta)))
    cp = os.pathsep.join(map(str, (jar, mixin, *libs)))
    metadata = json.loads((RES / "fabric.mod.json").read_bytes())
    release = metadata["version"]
    if not release.endswith("+mc26.3-fabric") or metadata["depends"]["minecraft"] != GAME:
        raise RuntimeError("Release metadata does not target Minecraft 26.3 Fabric")
    name = f"signguard-{release}"

    with tempfile.TemporaryDirectory(dir=BUILD) as temp:
        classes, tests = [Path(temp) / item for item in ("classes", "tests")]
        classes.mkdir()
        tests.mkdir()
        flags = [javac, "--release", "25", "-encoding", "UTF-8", "-Xlint:deprecation,removal", "-Werror"]
        subprocess.run([*flags, "-proc:full", "--processor-path", processor_path, "-processor", ",".join(MIXIN_PROCESSORS),
                        "-cp", cp, "-d", str(classes), *sorted((ROOT / "src/main/java").rglob("*.java"))], check=True, cwd=temp)
        test_cp = os.pathsep.join([str(classes), cp])
        subprocess.run([*flags, "-proc:none", "-cp", test_cp, "-d", str(tests), *sorted((ROOT / "tests").glob("*.java"))], check=True)
        javap = str(args.java_home.resolve() / "bin" / ("javap" + exe))
        subprocess.run([sys.executable, str(ROOT / "tests/verify_hook.py"), javap, str(jar), str(classes)], check=True)
        subprocess.run([sys.executable, str(ROOT / "tests/verify_hook_negative.py"), javac, javap, str(jar), test_cp], check=True)
        for test in ("SafeSignTextTest", "GeneratedAudit", "SignPacketRoundTripTest"):
            subprocess.run([java, "-Xmx512m", "-cp", os.pathsep.join([str(tests), test_cp]), test], cwd=temp, check=True)
        files = {entry.relative_to(classes).as_posix(): entry.read_bytes() for entry in classes.rglob("*.class")}
        for key in ("fabric.mod.json", "signguard.mixins.json", metadata["icon"]):
            files[key] = (RES / key).read_bytes()
        files["LICENSE"] = (ROOT / "LICENSE").read_bytes()
        files["META-INF/MANIFEST.MF"] = f"Manifest-Version: 1.0\r\nImplementation-Title: SignGuard\r\nImplementation-Version: {release}\r\n\r\n".encode()
        pack(ROOT / (name + ".jar"), files)

    files = {key: (ROOT / key).read_bytes() for key in ("README.md", "CHANGELOG.md", "build.py", "LICENSE")}
    for subdir in ("src", "tests"):
        for path in (ROOT / subdir).rglob("*"):
            if path.is_file() and path.suffix in (".java", ".py", ".json", ".png"):
                files[path.relative_to(ROOT).as_posix()] = path.read_bytes()
    pack(ROOT / (name + "-sources.zip"), files)
    print(name + ".jar", hashlib.sha256((ROOT / (name + ".jar")).read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
