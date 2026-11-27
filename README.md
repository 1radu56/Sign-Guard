# SignGuard

<img src="src/main/resources/assets/signguard/icon.png" width="64" height="64" align="right" alt="SignGuard icon">

Client-side protection against sign-based translation and keybind probing.

[Website](https://1radu56.github.io/social-links/) · [Discord](https://discord.gg/DdnCNUA3yF) · [Modrinth](https://modrinth.com/mod/sign-guard) · [Curse Forge](https://www.curseforge.com/minecraft/mc-mods/sign-guard)

## What happens when you edit a sign?

Minecraft can display a translation or the name of a locally assigned key on a sign. When the editor opens, it normally converts that content to plain text. If the client sends the resolved text back, it can reveal information about its language, key bindings or installed mods.

SignGuard changes how the **editor** prepares its lines. For example, a sign containing `key.jump` still displays your usual key name in the world, but the editor receives the literal text `key.jump`. For a translation, the editor uses the fallback supplied with the sign, or the translation identifier if no fallback was supplied. Ordinary sign text stays readable.

This protection is specific to sign editing. Other ways a server or another mod can obtain client information are outside its scope. Saving a rich-text sign can replace its formatting or dynamic content with plain text.

## Install a published build

Choose a JAR for **both** your Minecraft version and your loader from the download pages above. Put it in your instance’s `mods` folder, remove any older SignGuard JAR from that folder, and restart Minecraft. SignGuard runs on the client with no configuration or server installation. On Fabric, Mod Menu can display the icon and links and is optional; Forge and NeoForge have their own Mods screen. No additional mod is required by SignGuard.

## Version 0.1.7 source

Choose your exact Minecraft version and loader. Each link opens the corresponding source project. The loader numbers are the versions used to build and check these ports; see the project for its declared compatibility range. A GitHub source update does not replace a published JAR on CurseForge or Modrinth.

| Minecraft | Java | Fabric Loader | Forge | NeoForge |
| --- | --- | --- | --- | --- |
| 26.3 | 25 | [0.19.5](versions/fabric/26.3/) | [66.0.13](versions/forge/26.3/) | [26.3.0.88](versions/neoforge/26.3/) |
| 26.2 | 25 | [0.19.5](versions/fabric/26.2/) | [65.1.5](versions/forge/26.2/) | [26.2.0.93](versions/neoforge/26.2/) |
| 1.21.11 | 21 | [0.18.1](src/main/) | [61.2.4](versions/forge/1.21.11/) | [21.11.42](versions/neoforge/1.21.11/) |
| 1.21.1 | 21 | [0.16.0](versions/fabric/1.21.1/) | [52.1.20](versions/forge/1.21.1/) | [21.1.262](versions/neoforge/1.21.1/) |

**What changed in 0.1.7:** the sign filter keeps the existing translation and keybind behavior. It now limits each editable line to **384 UTF-16 units** to match the game's sign-update packet. The old filter could return up to 4096. For example, on Fabric 26.3 a 385-character ASCII line could not be sent by 0.1.5; 0.1.7 trims it to 384. Unicode pairs are kept intact when trimming.

## Build and verify

From the project directory for your Minecraft version (the repository root for 1.21.11), run:

```sh
python3 build.py --java-home /path/to/jdk
```

Use the JDK in the table. Each project documents its checks against that version of the game and loader, including sign text handling and the sign-update packet. See its build instructions for any optional loader checks. For an installed Forge profile, the [Forge client check](verification/forge/) tests the actual sign-editor transformation. A manual in-game check should include opening, editing and saving a sign.

## License

SignGuard is **All Rights Reserved**. The project [LICENSE](LICENSE) covers its source code, artwork and binaries across all supported Minecraft versions.
