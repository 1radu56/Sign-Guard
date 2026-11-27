package ro.radu.signguard.mixin;

import net.minecraft.client.gui.screens.inventory.AbstractSignEditScreen;
import net.minecraft.network.chat.Component;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;
import ro.radu.signguard.SafeSignText;

/** Minecraft 26.3 resolves editable sign lines directly in the four-argument constructor. */
@Mixin(value = AbstractSignEditScreen.class, remap = false)
public abstract class SignEditScreenMixin {
    @Redirect(
        method = "<init>(Lnet/minecraft/world/level/block/entity/SignBlockEntity;Lnet/minecraft/world/level/block/entity/SignTextSlot;ZLnet/minecraft/network/chat/Component;)V",
        at = @At(value = "INVOKE", target = "Lnet/minecraft/network/chat/Component;getString()Ljava/lang/String;"),
        require = 1, expect = 1, allow = 1,
        remap = false
    )
    private static String signguard$safeEditableLine(Component component) {
        return SafeSignText.flatten(component);
    }
}
