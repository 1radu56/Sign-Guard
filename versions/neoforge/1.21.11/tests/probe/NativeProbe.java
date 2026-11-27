package testonly.sgprobe;

import java.util.Arrays;
import net.neoforged.fml.loading.FMLLoader;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(targets = "net.minecraft.client.main.Main", remap = false)
public abstract class NativeProbe {
    @Inject(method = "main([Ljava/lang/String;)V", at = @At("HEAD"), require = 1, remap = false)
    private static void signguardTest$verify(String[] args, CallbackInfo ci) throws Exception {
        Class<?> target = Class.forName("net.minecraft.client.gui.screens.inventory.AbstractSignEditScreen",
            false, Thread.currentThread().getContextClassLoader());
        boolean transformed = Arrays.stream(target.getDeclaredMethods()).anyMatch(m -> m.getName().contains("signguard$safeEditableLine"));
        if (!transformed) throw new AssertionError("SignGuard did not transform the real sign editor");
        var mod = FMLLoader.getCurrent().getLoadingModList().getModFileById("signguard").getMods().getFirst();
        if (!mod.getModId().equals("signguard") || !mod.getVersion().toString().equals("0.1.8+mc1.21.11-neoforge")
                || !mod.getDisplayName().equals("SignGuard")
                || !mod.getDescription().equals("Client-side protection against sign-based translation and keybind probing.")
                || !mod.getLogoFile().orElseThrow().equals("assets/signguard/icon.png"))
            throw new AssertionError("Wrong discovered SignGuard metadata");
        var config = mod.getConfig();
        if (!config.<String>getConfigElement("displayURL").orElseThrow().equals("https://1radu56.github.io/social-links/"))
            throw new AssertionError("Missing website");
        var credits = config.<String>getConfigElement("credits").orElseThrow();
        for (String url : new String[]{"https://discord.gg/DdnCNUA3yF", "https://modrinth.com/user/1radu56",
                "https://www.curseforge.com/members/1radu56/projects", "https://github.com/1radu56/Sign-Guard"})
            if (!credits.contains(url)) throw new AssertionError("Missing native contact URL: " + url);
        System.out.println("SIGNGUARD_NEOFORGE_PROBE_OK");
        System.exit(0);
    }
}
