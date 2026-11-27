# SignGuard 0.1.8 – Fabric for Minecraft 26.3

- Reduced temporary memory use when opening signs with text made of multiple components. The text shown in the editor is unchanged, including lines with emoji split across components.
- Updated the Mixin to reference the sign editor class directly. The build now checks that reference and rejects the old string-based form.
