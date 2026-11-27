package ro.radu.signguard.mixin;

import net.minecraft.client.gui.screens.inventory.AbstractSignEditScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.level.block.entity.SignText;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;
import ro.radu.signguard.SafeSignText;

/** Minecraft 1.21.11 official runtime selectors, as used by Forge in production. */
@Mixin(value = AbstractSignEditScreen.class, remap = false)
public abstract class SignEditScreenMixin {
    @Redirect(
        method = "lambda$new$0(ZI)Lnet/minecraft/network/chat/Component;",
        at = @At(value = "INVOKE", target = "Lnet/minecraft/world/level/block/entity/SignText;getMessage(IZ)Lnet/minecraft/network/chat/Component;"),
        require = 1, expect = 1, allow = 1,
        remap = false
    )
    private Component signguard$safeEditableLine(SignText text, int line, boolean filtered) {
        return Component.literal(SafeSignText.flatten(text.getMessage(line, filtered)));
    }
}
