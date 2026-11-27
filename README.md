<h1><img src="src/main/resources/assets/signguard/icon.png" alt="" width="40" height="40"> SignGuard</h1>

SignGuard is a client-side Minecraft mod that keeps your local translations and keybind names private when you edit signs. It works automatically, with no settings to change or extra mods to install.

[Website](https://1radu56.github.io/social-links/) · [Discord](https://discord.gg/DdnCNUA3yF) · [Modrinth](https://modrinth.com/mod/sign-guard) · [Curse Forge](https://www.curseforge.com/minecraft/mc-mods/sign-guard)

## Why use it?

A server can send a sign containing a translation key from a particular mod and open the sign editor. If your client sends back the translated name, the server can infer that you have that mod installed.

## How it works

SignGuard changes what the editor sends back. For translations, it uses the fallback text supplied by the sign, or the original key if there is no fallback. For keybinds, it keeps the key itself. For example, if you jump with **Space**, the sign can still show **Space** in the world, but the editor uses `key.jump`.

This only affects sign editing. Saving a sign with formatting or dynamic text can turn it into plain text.

See the [changelog](CHANGELOG.md) for updates by Minecraft version and loader.

**License:** [All Rights Reserved](LICENSE).
