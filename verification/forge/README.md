# Forge client check

Use an installed Forge client profile and the matching SignGuard JAR. This command starts Forge in a temporary game directory with only SignGuard installed. Before Minecraft opens a window, the probe asks Forge's class loader for the sign editor and checks that the SignGuard redirect was applied.

```sh
python3 probe_forge.py --minecraft-dir /path/to/.minecraft --profile 26.3-forge-66.0.13 --java-home /path/to/jdk25 --mod /path/to/signguard-0.1.7+mc26.3-forge.jar
```

Use the profile ID and JDK for the port you are testing. The command reads the launcher installation and never writes mods or configuration to it. The probe is test code and is not part of any SignGuard runtime JAR.
