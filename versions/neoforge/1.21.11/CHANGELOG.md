# SignGuard 0.1.8 – NeoForge for Minecraft 1.21.11

- Reduced temporary allocations for sign lines made of multiple text components, including lines that contain invalid Unicode. Editing behavior and text limits are unchanged.
- Enabled compile-time Mixin checks and strengthened verification of the existing sign editor class target. No additional mods are required.
