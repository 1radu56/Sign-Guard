# 0.1.8 — Minecraft 1.21.1 / Fabric

- Reduce temporary allocations when opening signs with multiple text components, preserving the same editable text and Unicode handling.
- Reference the public sign editor class directly and verify its target after remapping to the production namespace.

# 0.1.7 — Minecraft 1.21.1 / Fabric

- Verify the compiled Minecraft 1.21.1 sign-editor method and redirect signature, including rejection of an incorrect handler parameter type.
- Set the new release license to All Rights Reserved and include it in both deliverables.
- Replace the icon with the supplied PNG, unchanged.
- Preserve the original description; use the supplied website, Discord invite, GitHub source repository, and CurseForge and Modrinth profile links in Mod Menu.
- Fix a protocol-size mismatch: limit sign-editor output to 384 UTF-16 units, matching the 1.21.1 sign-update decoder instead of the previous 4096-unit cap.
- Retain surrogate-safe handling and traversal bounds; test round trips through the actual game packet codec.
- Isolate loader probes from previous test runs and exclude stale JARs from test/compile classpaths.
- Derive artifact names and manifest version from release metadata.
- Keep dependencies optional and reject deprecated/removal compiler warnings.
