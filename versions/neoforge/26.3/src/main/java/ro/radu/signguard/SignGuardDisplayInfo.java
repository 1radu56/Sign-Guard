package ro.radu.signguard;

import java.net.URI;
import net.minecraft.network.chat.ClickEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.neoforged.fml.ModContainer;
import net.neoforged.neoforge.client.gui.modlist.DefaultModDisplayInfo;

/** Clickable project links in NeoForge 26.3's native Mods screen. */
final class SignGuardDisplayInfo extends DefaultModDisplayInfo {
    SignGuardDisplayInfo(ModContainer container) {
        super(container);
    }

    private static MutableComponent link(String label, String url) {
        return Component.literal(label).withStyle(style -> style
            .withUnderlined(true).withClickEvent(new ClickEvent.OpenUrl(URI.create(url))));
    }

    @Override
    public Component credits() {
        return Component.empty().append(link("Discord", "https://discord.gg/DdnCNUA3yF"))
            .append(" | ").append(link("Modrinth", "https://modrinth.com/user/1radu56"))
            .append(" | ").append(link("Curse Forge", "https://www.curseforge.com/members/1radu56/projects"))
            .append(" | ").append(link("Sources", "https://github.com/1radu56/Sign-Guard"));
    }
}
