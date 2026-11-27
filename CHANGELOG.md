# Changelog

## 0.1.8

- Reduced temporary memory use when opening signs with text made of multiple components. The text shown in the editor stays the same, including when an emoji spans two components.
- Updated checks for the sign editor hook in each build. The mod keeps using the editor and class names appropriate for its Minecraft version and loader.

The root project is the Fabric build for Minecraft 1.21.11. It now references the public editor class directly and checks its target after remapping to the names Fabric uses at runtime. For the other builds, see the notes below or [open this index on GitHub](https://github.com/1radu56/Sign-Guard/blob/main/CHANGELOG.md).

| Minecraft | Fabric | Forge | NeoForge |
| --- | --- | --- | --- |
| 1.21.1 | [Notes](versions/fabric/1.21.1/CHANGELOG.md) | [Notes](versions/forge/1.21.1/CHANGELOG.md) | [Notes](versions/neoforge/1.21.1/CHANGELOG.md) |
| 1.21.11 | Root build (see above) | [Notes](versions/forge/1.21.11/CHANGELOG.md) | [Notes](versions/neoforge/1.21.11/CHANGELOG.md) |
| 26.2 | [Notes](versions/fabric/26.2/CHANGELOG.md) | [Notes](versions/forge/26.2/CHANGELOG.md) | [Notes](versions/neoforge/26.2/CHANGELOG.md) |
| 26.3 | [Notes](versions/fabric/26.3/CHANGELOG.md) | [Notes](versions/forge/26.3/CHANGELOG.md) | [Notes](versions/neoforge/26.3/CHANGELOG.md) |

## 0.1.7 — Minecraft 1.21.11 / Fabric

- Set the new release license to All Rights Reserved and include it in both deliverables.
- Replace the icon with the supplied PNG, unchanged.
- Preserve the original description; use the supplied website, Discord invite, GitHub source repository, and CurseForge and Modrinth profile links in Mod Menu.
- Fix a protocol-size mismatch: limit sign-editor output to 384 UTF-16 units, matching the 1.21.11 sign-update decoder instead of the previous 4096-unit cap.
- Retain surrogate-safe handling and traversal bounds; test round trips through the actual game packet codec.
- Isolate loader probes from previous test runs and exclude stale JARs from test/compile classpaths.
- Derive artifact names and manifest version from release metadata.
- Keep dependencies optional and reject deprecated/removal compiler warnings.
