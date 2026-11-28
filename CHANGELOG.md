# Changelog

## 0.1.8

- Opening a sign whose text is made of several parts now uses less temporary memory. The editor shows the same text as before, even when an emoji is split between two parts.
- Each build now verifies that SignGuard hooks into the correct sign editor for its Minecraft version and loader.

### Fabric 1.21.11

This build now references the editor class directly. The build also checks the editor hook after remapping, using the class and method names Fabric sees at runtime.

## 0.1.7

*Fabric for Minecraft 1.21.11*

- Fixed the editable line limit: it now matches Minecraft’s sign update packet (384 UTF-16 units instead of 4,096). Unicode characters stay intact across text components, and the existing traversal limits remain in place.
- Updated the icon and Mod Menu links while keeping the original description. The JAR and source archive both include the All Rights Reserved license.
- Added round-trip tests for Minecraft’s sign update packet. Loader tests run in isolation so stale JARs cannot affect the results.
- The build takes the file name and manifest version from the mod metadata and rejects warnings about deprecated APIs or APIs marked for removal. No additional mods are required.

---

## Changelogs by loader

Choose your loader, then select a Minecraft version to read its release notes.

| Loader | Minecraft version |
| --- | --- |
| Fabric | [26.3](https://github.com/1radu56/Sign-Guard/blob/main/versions/fabric/26.3/CHANGELOG.md) · [26.2](https://github.com/1radu56/Sign-Guard/blob/main/versions/fabric/26.2/CHANGELOG.md) · [1.21.11](#fabric-12111) · [1.21.1](https://github.com/1radu56/Sign-Guard/blob/main/versions/fabric/1.21.1/CHANGELOG.md) |
| Forge | [26.3](https://github.com/1radu56/Sign-Guard/blob/main/versions/forge/26.3/CHANGELOG.md) · [26.2](https://github.com/1radu56/Sign-Guard/blob/main/versions/forge/26.2/CHANGELOG.md) · [1.21.11](https://github.com/1radu56/Sign-Guard/blob/main/versions/forge/1.21.11/CHANGELOG.md) · [1.21.1](https://github.com/1radu56/Sign-Guard/blob/main/versions/forge/1.21.1/CHANGELOG.md) |
| NeoForge | [26.3](https://github.com/1radu56/Sign-Guard/blob/main/versions/neoforge/26.3/CHANGELOG.md) · [26.2](https://github.com/1radu56/Sign-Guard/blob/main/versions/neoforge/26.2/CHANGELOG.md) · [1.21.11](https://github.com/1radu56/Sign-Guard/blob/main/versions/neoforge/1.21.11/CHANGELOG.md) · [1.21.1](https://github.com/1radu56/Sign-Guard/blob/main/versions/neoforge/1.21.1/CHANGELOG.md) |
