import java.lang.reflect.Method;
import java.util.Arrays;
import java.util.List;
import java.util.Optional;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.ModList;
import net.neoforged.fml.loading.moddiscovery.ModFileInfo;
import net.neoforged.fml.startup.Entrypoint;

/** Test-only: launch real FML discovery and its transformation layer without a game window. */
public final class NativeProbe extends Entrypoint {
    private static final String EXPECTED_DESCRIPTION = "Client-side protection against sign-based translation and keybind probing.";
    private static final String WEBSITE = "https://1radu56.github.io/social-links/";
    public static void main(String[] args) throws Exception {
        try (var start = startup(args, true, Dist.CLIENT, true)) {
            var loader = start.loader();
            var list = loader.getLoadingModList();
            if (list.hasErrors()) throw new AssertionError(list.getModLoadingIssues());
            for (var mod : list.getModFiles()) mod.getFile().getScanResult();
            ModList.of(list.getModFiles().stream().map(ModFileInfo::getFile).toList(), list.getMods());
            var own = list.getModFileById("signguard");
            var info = own.getMods().getFirst();
            if (!info.getVersion().toString().equals(System.getProperty("signguard.probe.version")))
                throw new AssertionError("Wrong release: " + info.getVersion());
            var container = info.getLoader().loadMod(info, own.getFile().getScanResult(), loader.getGameLayer());
            // Exercise JavaFML's actual annotation-selected client entry point.
            Method construct = ModContainer.class.getDeclaredMethod("constructMod");
            construct.setAccessible(true);
            construct.invoke(container);
            var cl = loader.getCurrentClassLoader();
            Class<?> screen = Class.forName("net.minecraft.client.gui.screens.inventory.AbstractSignEditScreen", false, cl);
            if (Arrays.stream(screen.getDeclaredMethods()).noneMatch(m -> m.getName().contains("signguard$safeEditableLine")))
                throw new AssertionError("Registered mod did not transform the sign screen");
            var type = Class.forName("net.neoforged.neoforge.client.gui.modlist.ModDisplayInfo", false, cl);
            var extension = ((Optional<?>) ModContainer.class.getMethod("getCustomExtension", Class.class)
                    .invoke(container, type)).orElseThrow();
            var component = Class.forName("net.minecraft.network.chat.Component", false, cl);
            var style = Class.forName("net.minecraft.network.chat.Style", false, cl);
            if (!EXPECTED_DESCRIPTION.equals(component.getMethod("getString").invoke(type.getMethod("description").invoke(extension))))
                throw new AssertionError("Wrong Mods screen description");
            if (!WEBSITE.equals(type.getMethod("displayUrl").invoke(extension).toString())
                    || type.getMethod("icon").invoke(extension) == null || !Boolean.FALSE.equals(type.getMethod("iconBlur").invoke(extension)))
                throw new AssertionError("Wrong Mods screen website or icon");
            Object credits = type.getMethod("credits").invoke(extension);
            var click = style.getMethod("getClickEvent");
            var getStyle = component.getMethod("getStyle");
            if (click.invoke(getStyle.invoke(credits)) != null) throw new AssertionError("Credits root must not be clickable");
            var children = (List<?>) component.getMethod("getSiblings").invoke(credits);
            var urls = List.of("https://discord.gg/DdnCNUA3yF", "https://modrinth.com/user/1radu56",
                    "https://www.curseforge.com/members/1radu56/projects", "https://github.com/1radu56/Sign-Guard");
            var labels = List.of("Discord", "Modrinth", "Curse Forge", "Sources");
            if (children.size() != 7) throw new AssertionError("Unexpected number of link components");
            for (int i = 0; i < children.size(); i++) {
                Object part = children.get(i);
                Object event = click.invoke(getStyle.invoke(part));
                if (i % 2 == 1) {
                    if (event != null) throw new AssertionError("Link separator is clickable");
                } else if (event == null || !urls.get(i / 2).equals(event.getClass().getMethod("uri").invoke(event).toString())
                        || !labels.get(i / 2).equals(component.getMethod("getString").invoke(part))) {
                    throw new AssertionError("Wrong link at " + i);
                }
            }
            System.out.println("PASS: real NeoForge client discovery, entry point, Mixin and native Mods screen model");
        }
    }
}
