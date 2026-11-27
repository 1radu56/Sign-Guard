# SignGuard · Forge 1.21.11

Client-side protection against sign-based translation and keybind probing.

Install `signguard-0.1.8+mc1.21.11-forge.jar` in the client’s `mods` folder. This build targets Minecraft 1.21.11, Forge 61.2.4 or later in the 61.x series, and Java 21. No additional mods or server installation are required. The native Forge mods screen reads the icon, description and links; Fabric Mod Menu is not a Forge dependency.

The sign editor uses literal text, translation fallback text or the original translation/keybind identifiers. No other renderer changes. Each line is limited to the game packet’s 384 UTF-16 units. Saving a rich-text sign can replace formatting and dynamic content with plain text.

[Website](https://1radu56.github.io/social-links/) · [Discord](https://discord.gg/DdnCNUA3yF) · [Modrinth](https://modrinth.com/user/1radu56) · [Curse Forge](https://www.curseforge.com/members/1radu56/projects)

[Source code on GitHub](https://github.com/1radu56/Sign-Guard)

## Build and tests

Run `python3 build.py --java-home /path/to/jdk21` with Python 3.11 or later. Use `--offline` after caching the checked dependencies. The build runs the Mixin annotation processors with warnings treated as errors. It checks sanitizer/Unicode boundaries, seeded generated trees, the actual game's sign packet codec and the compiled hook against the sign editor method. It does not simulate a graphical play session.

**All Rights Reserved.** See [LICENSE](LICENSE).
