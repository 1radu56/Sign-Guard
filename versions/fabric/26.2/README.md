# SignGuard 0.1.7 · Fabric · Minecraft 26.2

Client-side protection against sign-based translation and keybind probing.

Install `signguard-0.1.7+mc26.2-fabric.jar` on a Minecraft Java 26.2 client with Fabric Loader 0.19.5 or later and Java 25. No server installation or additional mod is required. Mod Menu reads the icon, description and links from Fabric metadata.

This version uses the official 26.2 class and method names. In the sign editor, literal text is preserved, translations use fallback text or their identifiers, and keybinds use their identifiers. Translation arguments are not substituted; other dynamic components are omitted. Saving a rich-text sign may replace its formatting or dynamic values. Only sign editing is affected.

The filter limits traversal to depth 32 and 1024 components, discards unpaired UTF-16 surrogates, and caps each editable line at 384 UTF-16 units, matching Minecraft 26.2's sign-update packet decoder.

## Build and verify

Run `python3 build.py --java-home /path/to/jdk-25`. The build downloads hash-checked official game and loader dependencies, compiles with deprecation/removal warnings treated as errors, and tests the sanitizer and the game’s packet codec. A test-only Fabric prelaunch probe checks the real Mixin transformation and metadata in an isolated temporary directory. No game binaries, test code, logs or changelog are shipped in the runtime JAR.

Use `--offline` after the initial build. The minimum tested loader is selected by default; use `--loader 0.20.1` for the other tested version. To test with Mod Menu, pass `--mod-menu /path/to/modmenu.jar` and a separate `--test-dependency /path/to/dependency.jar` for each of its own dependencies. These tests stop before opening a graphical window.

[Website](https://1radu56.github.io/social-links/) · [Discord](https://discord.gg/DdnCNUA3yF) · [Modrinth](https://modrinth.com/user/1radu56) · [Curse Forge](https://www.curseforge.com/members/1radu56/projects)

[Source code on GitHub](https://github.com/1radu56/Sign-Guard)

All Rights Reserved. See [LICENSE](LICENSE).
