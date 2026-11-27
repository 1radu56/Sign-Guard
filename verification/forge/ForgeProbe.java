import java.lang.instrument.ClassFileTransformer;
import java.lang.instrument.Instrumentation;
import java.security.ProtectionDomain;
import java.util.Arrays;

/** Test agent only. Stops the isolated Forge client immediately before Minecraft.main. */
public final class ForgeProbe {
    public static void premain(String arguments, Instrumentation instrumentation) {
        instrumentation.addTransformer(new ClassFileTransformer() {
            @Override
            public byte[] transform(ClassLoader loader, String name, Class<?> type,
                                    ProtectionDomain domain, byte[] bytes) {
                if (!"net/minecraft/client/main/Main".equals(name)) return null;
                int exit = 1;
                try {
                    Class<?> screen = Class.forName(
                        "net.minecraft.client.gui.screens.inventory.AbstractSignEditScreen", false, loader);
                    boolean applied = Arrays.stream(screen.getDeclaredMethods()).anyMatch(method ->
                        method.getName().contains("signguard") && method.getName().contains("safeEditableLine"));
                    if (!applied) throw new AssertionError("SignGuard redirect missing from editor");
                    System.out.println("SIGNGUARD_FORGE_HOOK_OK");
                    exit = 0;
                } catch (ReflectiveOperationException | LinkageError | AssertionError failure) {
                    failure.printStackTrace();
                } finally {
                    System.out.flush();
                    System.err.flush();
                    Runtime.getRuntime().halt(exit);
                }
                return null;
            }
        });
    }
}
