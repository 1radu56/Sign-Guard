package ro.radu.signguard.mixin;

import net.minecraft.block.entity.SignText;
import net.minecraft.client.gui.screen.ingame.AbstractSignEditScreen;
import net.minecraft.text.Text;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;
import ro.radu.signguard.SafeSignText;

/** Dedicated Fabric 1.21.11 hook; selectors explicitly use the production Intermediary namespace. */
@Mixin(value = AbstractSignEditScreen.class, remap = false)
public abstract class SignEditScreenMixin {
    @Redirect(
        method = "method_49914(ZI)Lnet/minecraft/class_2561;",
        at = @At(value = "INVOKE", target = "Lnet/minecraft/class_8242;method_49859(IZ)Lnet/minecraft/class_2561;"),
        require = 1, expect = 1, allow = 1,
        remap = false
    )
    private Text signguard$safeEditableLine(SignText text, int line, boolean filtered) {
        return Text.literal(SafeSignText.flatten(text.getMessage(line, filtered)));
    }
}
