package ro.radu.signguard;

import net.neoforged.api.distmarker.Dist;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.client.gui.modlist.ModDisplayInfo;

/** Native, client-only NeoForge 26.2 entry point. */
@Mod(value = "signguard", dist = Dist.CLIENT)
public final class SignGuard {
    public SignGuard(ModContainer container) {
        container.registerExtensionPoint(ModDisplayInfo.class, new SignGuardDisplayInfo(container));
    }
}
