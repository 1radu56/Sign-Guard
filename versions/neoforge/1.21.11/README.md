# SignGuard 0.1.8 · NeoForge · Minecraft 1.21.11

Client-side protection against sign-based translation and keybind probing.

Install `signguard-0.1.8+mc1.21.11-neoforge.jar` on a Minecraft Java 1.21.11 client with NeoForge 21.11.42 or newer in the same 21.11.x line, and Java 21. No server installation or additional mods are required. Use NeoForge's Mods screen for the icon, website and contact links.

The sign editor uses literal text, supplied translation fallbacks, and original translation or keybind identifiers. Rich content may be flattened on saving. The line limit of 384 UTF-16 units matches this game's packet decoder; traversal depth, node count and Unicode handling are bounded.

## Build and verify

Run `python3 build.py --java-home /path/to/jdk21` (Python 3.9+). It downloads hash-checked Mojang and NeoForge inputs, runs the official NeoForge installer processors for this game version, runs Mixin annotation processing with warnings treated as errors, and runs sanitizer, real sign packet, bytecode and native client checks. The test-only client probe exits before creating a game window. Use `--loader 21.11.48` to run the second pinned loader. Game binaries, build tools and test classes are never packaged into the mod.

[Website](https://1radu56.github.io/social-links/) · [Discord](https://discord.gg/DdnCNUA3yF) · [Modrinth](https://modrinth.com/user/1radu56) · [Curse Forge](https://www.curseforge.com/members/1radu56/projects)

[Source code on GitHub](https://github.com/1radu56/Sign-Guard) · All Rights Reserved. See [LICENSE](LICENSE).
