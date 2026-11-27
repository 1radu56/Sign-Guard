# SignGuard 0.1.8 – Forge for Minecraft 1.21.11

- Reduced temporary allocations when opening signs with multi-part text. Plain text, valid emoji across components, and the handling of malformed Unicode retain the same behavior.
- Referenced the public sign editor class directly and enabled Mixin's compile-time checks. The build also checks the edit hook against the Minecraft 1.21.11 bytecode.
