# SignGuard 0.1.8 · NeoForge · Minecraft 26.2

Client-side protection against sign-based translation and keybind probing.

[Website](https://1radu56.github.io/social-links/) · [Discord](https://discord.gg/DdnCNUA3yF) · [Modrinth](https://modrinth.com/user/1radu56) · [Curse Forge](https://www.curseforge.com/members/1radu56/projects)

[Source code on GitHub](https://github.com/1radu56/Sign-Guard)

## Install

Use Java 25, Minecraft 26.2, and NeoForge 26.2.0.93 or later within the 26.2 series. Put `signguard-0.1.8+mc26.2-neoforge.jar` in the client’s `mods` folder. SignGuard uses NeoForge’s native Mods screen for the icon, description and links. No extra mod or server installation is required.

## What it protects

When editing signs, literal text stays literal. Translations use the supplied fallback or original identifier; keybinds use their identifier. Other displays keep their usual translations. Saving a rich-text sign can flatten its original components. Each line is capped at 384 UTF-16 units to match the game packet; traversal is bounded and unpaired surrogates are discarded.

## Build and verify

Run `python3 build.py --java-home /path/to/jdk-25` (Python 3.9+). Use `--offline` after the initial build. The build uses official hash-checked Minecraft and NeoForge artifacts, runs the loader’s Mixin annotation processors, applies the official installer’s client patches, and verifies the sign handler on the patched client. Tests cover text and Unicode limits and real sign-update packets. A separate test harness starts NeoForge headlessly, discovers the exported JAR, constructs its client entry point, loads the transformed editor and checks its native Mods-screen model without opening the game window. Test code and third-party dependencies are not shipped in the mod.

All Rights Reserved. See [LICENSE](LICENSE).
