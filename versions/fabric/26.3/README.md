# SignGuard 0.1.8 · Minecraft 26.3 / Fabric

Client-side protection against sign-based translation and keybind probing.

Install `signguard-0.1.8+mc26.3-fabric.jar` in the client's `mods` folder. Requires Minecraft Java 26.3, Fabric Loader 0.19.5 or newer, and Java 25. No additional mods or server-side installation are required. Mod Menu can display the icon, description and links from Fabric metadata.

When the sign editor opens, this build reads only the literal text, translation fallback or identifier, and keybind identifier supplied by the sign. It targets the single conversion to a string in the four-argument sign editor constructor for Minecraft 26.3. The selected front/back slot and the game's text filtering are preserved. Other displays retain their normal translations.

The four-line sign update packet allows 384 UTF-16 units per line. Text is bounded accordingly, preserving valid Unicode pairs across components and dropping isolated surrogates. Depth and work are also bounded. Unsupported dynamic content is omitted, and fallback placeholders remain literal. Saving rich signs can replace their original components with literal text. This protection applies to sign-editor disclosure only.

[Website](https://1radu56.github.io/social-links/) · [Discord](https://discord.gg/DdnCNUA3yF) · [Modrinth](https://modrinth.com/user/1radu56) · [Curse Forge](https://www.curseforge.com/members/1radu56/projects)

[Source code on GitHub](https://github.com/1radu56/Sign-Guard)

## Build and test

Run `python3 build.py --java-home /path/to/jdk25`. The build verifies dependency checksums and runs the Mixin annotation processors when compiling the mod. Warnings, including deprecated API usage, fail the build. After the first build, `--offline` uses the same cached inputs. No downloaded game or library classes are packaged in the mod. The build also checks the compiled hook against the actual 26.3 editor, tests Unicode handling, and round-trips the game's sign update packet.

Run `python3 tests/probe/run.py --java-home /path/to/jdk25` to check the Mixin on real Fabric Loader versions before opening a window. For the optional integration, pass `--mod-menu /path/to/modmenu.jar --fabric-api /path/to/fabric-api.jar` using releases for 26.3. With Mod Menu installed, the probe also verifies the website, source and three profile/invite links via Mod Menu’s own metadata model. The headless checks do not open the graphical UI.

Copyright (c) 2026 1radu56. All Rights Reserved. See [LICENSE](LICENSE).
