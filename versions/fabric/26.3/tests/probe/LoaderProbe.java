import java.lang.reflect.Method;
import java.util.Arrays;
import java.util.Map;
import java.util.Set;
import net.fabricmc.loader.api.ModContainer;
import net.fabricmc.loader.api.FabricLoader;
import net.fabricmc.loader.api.entrypoint.PreLaunchEntrypoint;

/** Test-only prelaunch mod: verify the actual Mixin transformation without opening a window. */
public final class LoaderProbe implements PreLaunchEntrypoint {
    @Override
    public void onPreLaunch() {
        try {
            var loader = FabricLoader.getInstance();
            var metadata = loader.getModContainer("signguard").orElseThrow().getMetadata();
            if (!metadata.getVersion().getFriendlyString().equals(System.getProperty("signguard.test.version")))
                throw new AssertionError("Wrong mod version");
            if (loader.isModLoaded("modmenu") != Boolean.parseBoolean(System.getProperty("signguard.test.modmenu")))
                throw new AssertionError("Probe Mod Menu presence does not match requested test");
            if (!metadata.getContact().get("homepage").orElseThrow().equals(System.getProperty("signguard.test.homepage")))
                throw new AssertionError("Wrong website");
            if (!metadata.getContact().get("sources").orElseThrow().equals("https://github.com/1radu56/Sign-Guard"))
                throw new AssertionError("Wrong source repository");
            if (!metadata.getLicense().contains("All Rights Reserved"))
                throw new AssertionError("Wrong release license");
            Class<?> screen = Class.forName("net.minecraft.client.gui.screens.inventory.AbstractSignEditScreen", false,
                Thread.currentThread().getContextClassLoader());
            if (Arrays.stream(screen.getDeclaredMethods()).map(Method::getName)
                    .noneMatch(name -> name.contains("signguard$safeEditableLine")))
                throw new AssertionError("Sign editor was not transformed");
            if (!metadata.getIconPath(512).orElseThrow().equals("assets/signguard/icon.png"))
                throw new AssertionError("Missing original icon");
            if (!metadata.getDescription().equals("Client-side protection against sign-based translation and keybind probing."))
                throw new AssertionError("Changed original description");
            var links = metadata.getCustomValue("modmenu").getAsObject().get("links").getAsObject();
            if (!links.get("modmenu.discord").getAsString().equals("https://discord.gg/DdnCNUA3yF")
                    || !links.get("modmenu.modrinth").getAsString().equals("https://modrinth.com/user/1radu56")
                    || !links.get("modmenu.curseforge").getAsString().equals("https://www.curseforge.com/members/1radu56/projects"))
                throw new AssertionError("Wrong Mod Menu links");
            if (loader.isModLoaded("modmenu")) {
                Class<?> model = Class.forName("com.terraformersmc.modmenu.util.mod.fabric.FabricMod");
                Object item = model.getConstructor(ModContainer.class, Set.class)
                    .newInstance(loader.getModContainer("signguard").orElseThrow(), Set.of());
                var expected = Map.of("modmenu.discord", "https://discord.gg/DdnCNUA3yF",
                    "modmenu.modrinth", "https://modrinth.com/user/1radu56",
                    "modmenu.curseforge", "https://www.curseforge.com/members/1radu56/projects");
                if (!model.getMethod("getWebsite").invoke(item).equals("https://1radu56.github.io/social-links/")
                        || !model.getMethod("getSource").invoke(item).equals("https://github.com/1radu56/Sign-Guard")
                        || !expected.equals(model.getMethod("getLinks").invoke(item)))
                    throw new AssertionError("Mod Menu did not expose the five links");
            }
            if (metadata.getDependencies().stream().anyMatch(d -> d.getModId().equals("modmenu") || d.getModId().equals("fabric-api")))
                throw new AssertionError("Unexpected mandatory dependency");
            System.out.println("SIGNGUARD_LOADER_PROBE_OK " + loader.getModContainer("fabricloader").orElseThrow().getMetadata().getVersion());
            System.exit(0);
        } catch (Throwable error) {
            error.printStackTrace();
            System.exit(2);
        }
    }
}
