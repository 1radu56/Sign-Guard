# SignGuard

Client-side protection against sign-based translation and keybind probing.

## Fabric builds

Each folder contains the source, build script and tests for one exact Minecraft version. Download the JAR matching your game version. Mod Menu is optional.

| Minecraft | Source | Java |
| --- | --- | --- |
| 26.3 | [Fabric 26.3](versions/fabric/26.3/) | 25 |
| 26.2 | [Fabric 26.2](versions/fabric/26.2/) | 25 |
| 1.21.11 | [Fabric 1.21.11](src/main/) (built from the repository root) | 21 |
| 1.21.1 | [Fabric 1.21.1](versions/fabric/1.21.1/) | 21 |

## Minecraft 1.21.11 (repository root)

### Requirements

Minecraft Java 1.21.11; Fabric Loader 0.18.1+; Java 21.
No Fabric API, Mod Menu, Freecam, or server-side installation is required.
Mod Menu is optional. The supplied icon, original description, website, source repository and profile links are read from Fabric metadata. Mod Menu itself may require Fabric API modules; SignGuard does not.

Install `signguard-0.1.7+mc1.21.11-fabric.jar` in your instance's `mods` folder, replacing the older SignGuard JAR.

### Protection and limits

This dedicated build intercepts Minecraft 1.21.11's sign-editor line preparation.
It uses only supplied literal text, translation fallback text or original identifiers, and keybind identifiers. It never resolves local translations or keys.
Translation arguments stay literal; unsupported dynamic content is omitted.
Output is limited to 384 UTF-16 units per line to match this game's sign-update packet decoder. Valid surrogate pairs across text components are preserved; isolated surrogate halves are discarded. Traversal is limited to depth 32 and 1024 visited components.

SignGuard targets sign-based information disclosure. It does not conceal the client brand, information sent by other mods, or behavioral detection. Saving rich-text signs can replace their original components with literal text. The unresolved mcpvp.club report is not claimed fixed by this release.

### Links

Website: https://1radu56.github.io/social-links/
Sources: https://github.com/1radu56/Sign-Guard
Discord: https://discord.gg/DdnCNUA3yF
CurseForge: https://www.curseforge.com/members/1radu56/projects
Modrinth: https://modrinth.com/user/1radu56

### Build and verification

Python 3 and JDK 21:
`python3 build.py --java-home /path/to/jdk`
Use `--offline` after dependencies are cached; pinned dependency checksums are still verified.

The build verifies Unicode handling, bounded traversal, real sign-packet codec round trips, production Intermediary smoke cases, and the exact compiled Mixin hook against Minecraft 1.21.11. It also rejects deliberately incompatible hook variants. Java compilation rejects deprecation/removal warnings.

After building, run actual loader/Mixin prelaunch probes:
`python3 tests/probe/run.py --java-home /path/to/jdk`
Optional Mod Menu presence tests add `--mod-menu /path/to/modmenu.jar --fabric-api /path/to/fabric-api.jar`.
These probes verify discovery, metadata and transformation, then stop before opening a window. They do not verify graphical UI rendering or server-specific detector behavior.

For an in-game test, use Creative with commands enabled. Place support with `/setblock ~1 ~-1 ~ minecraft:stone`, then without moving:

```mcfunction
/setblock ~1 ~ ~ minecraft:oak_sign{front_text:{messages:[{text:"",extra:[{translate:"block.minecraft.stone"}]},{text:"",extra:[{keybind:"key.jump"}]},{text:"SignGuard test"},{text:""}]}}
```

Open the front with an empty hand. Expected editor lines: `block.minecraft.stone`, `key.jump`, `SignGuard test`. The world-rendered sign remains normally translated. Recreate the sign between comparisons, since saving can flatten its contents.

### License

Copyright (c) 2026 1radu56. All Rights Reserved. See LICENSE.
The source archive and runtime JAR carry the same release license. No third-party dependencies or game code are included in the runtime JAR. The changelog and tests are source-only; no changelog or log files are packaged in the runtime JAR.
