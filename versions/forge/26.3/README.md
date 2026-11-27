# SignGuard 0.1.7 · Forge · Minecraft 26.3

Client-side protection against sign-based translation and keybind probing.

Install `signguard-0.1.7+mc26.3-forge.jar` on a Minecraft Java 26.3 client running Forge 66.0.13 or newer within the 66.x series, with Java 25. No other mod or server installation is required. The native Forge Mods screen reads the icon, description, website and credits from Forge metadata. Mod Menu is a Fabric mod and is not required here.

When a sign editor opens, literal text is preserved; translated text uses the supplied fallback or identifier and keybinds use their identifiers. This release limits each editable line to 384 UTF-16 units, preserves intact Unicode pairs and prevents local translation or key resolution. The behavior is confined to sign editing: saving a rich-text sign can replace its original formatting or dynamic content.

[Website](https://1radu56.github.io/social-links/) · [Discord](https://discord.gg/DdnCNUA3yF) · [Modrinth](https://modrinth.com/user/1radu56) · [Curse Forge](https://www.curseforge.com/members/1radu56/projects)

[Source code on GitHub](https://github.com/1radu56/Sign-Guard)

## Build and test

Run `python3 build.py --java-home /path/to/jdk25` with Python 3.11+ and JDK 25. After the first build, use `--offline` to verify using the cached dependencies. The build checks the sanitizer, game packet codec, pack metadata and exact game hook. It rejects deprecated/removal API warnings. The runtime classes target Java 21 bytecode for Forge’s bundled Mixin 0.8.7; Minecraft 26.3 and Forge still require **Java 25** to launch.

The [shared Forge verification tool](https://github.com/1radu56/Sign-Guard/tree/main/verification/forge) checks an installed official Forge client and exits after confirming the transformed sign editor, before opening a graphical window.

All Rights Reserved. See [LICENSE](LICENSE).
