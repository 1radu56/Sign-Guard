# SignGuard

<img src="src/main/resources/assets/signguard/icon.png" width="64" height="64" align="right" alt="SignGuard icon">

Client-side protection against sign-based translation and keybind probing.

[CurseForge downloads](https://www.curseforge.com/minecraft/mc-mods/sign-guard) · [Modrinth](https://modrinth.com/mod/sign-guard) · [Discord](https://discord.gg/DdnCNUA3yF) · [Website](https://1radu56.github.io/social-links/)

## What happens when you edit a sign?

Minecraft can display a translation or the name of a locally assigned key on a sign. When the editor opens, it normally converts that content to plain text. If the client sends the resolved text back, it can reveal information about its language, key bindings or installed mods.

SignGuard changes how the **editor** prepares its lines. For example, a sign containing `key.jump` still displays your usual key name in the world, but the editor receives the literal text `key.jump`. For a translation, the editor uses the fallback supplied with the sign, or the translation identifier if no fallback was supplied. Ordinary sign text stays readable.

This protection is specific to sign editing. Other ways a server or another mod can obtain client information are outside its scope. Saving a rich-text sign can replace its formatting or dynamic content with plain text.

## Install a published build

Choose a JAR for **both** your Minecraft version and your loader from the download pages above. Put it in your instance’s `mods` folder, remove any older SignGuard JAR from that folder, and restart Minecraft. SignGuard runs on the client with no configuration or server installation. Its Fabric builds do not require Fabric API or Mod Menu; installing Mod Menu adds an optional way to view the icon and links.

## Fabric 0.1.7 source

Each row links to the code for that exact game version. CurseForge also hosts releases for other loaders; the table describes the Fabric source in this repository. A source update on GitHub does not replace a published JAR on CurseForge or Modrinth.

| Minecraft | Minimum Fabric Loader tested | Java used for testing | Source |
| --- | --- | --- | --- |
| 26.3 | 0.19.5 | 25 | [26.3 project](versions/fabric/26.3/) |
| 26.2 | 0.19.5 | 25 | [26.2 project](versions/fabric/26.2/) |
| 1.21.11 | 0.18.1 | 21 | [Source](src/main/) · [Build script](build.py) at the repository root |
| 1.21.1 | 0.16.0 | 21 | [1.21.1 project](versions/fabric/1.21.1/) |

**What changed in 0.1.7:** the sign filter keeps the existing translation and keybind behavior. It now limits each editable line to **384 UTF-16 units** to match the game's sign-update packet. The old filter could return up to 4096. For example, on Fabric 26.3 a 385-character ASCII line could not be sent by 0.1.5; 0.1.7 trims it to 384. Unicode pairs are kept intact when trimming.

## Build and verify

From the project directory for your Minecraft version (the repository root for 1.21.11), run:

```sh
python3 build.py --java-home /path/to/jdk
```

Use the JDK in the table. The tests exercise the text filter, Unicode boundaries and the game's sign-update packet. Headless Fabric checks verify that the mod loads and its edit-screen hook applies, with and without Mod Menu. They do not replace a manual test of opening, editing and saving a sign in game.

## License

The 0.1.7 source, artwork and binaries in this series are **All Rights Reserved**. See [LICENSE](LICENSE). For an older release, refer to the license shipped with that release.
