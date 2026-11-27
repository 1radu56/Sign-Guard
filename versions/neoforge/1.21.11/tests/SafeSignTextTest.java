import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentContents;
import ro.radu.signguard.SafeSignText;
import java.lang.reflect.Proxy;
import java.util.List;

public class SafeSignTextTest {
    private static int checks;
    private static void check(boolean value, String message) {
        checks++;
        if (!value) throw new AssertionError(message);
    }
    private static void eq(String expected, Component input) {
        String actual = SafeSignText.flatten(input);
        check(expected.equals(actual), expected + " != " + actual);
    }
    private static Component guarded(ComponentContents contents, List<Component> siblings) {
        return (Component) Proxy.newProxyInstance(Component.class.getClassLoader(), new Class<?>[]{Component.class}, (proxy, method, args) -> {
            return switch (method.getName()) {
                case "getContents" -> contents;
                case "getSiblings" -> siblings;
                default -> throw new AssertionError("Unexpected local resolution: " + method.getName());
            };
        });
    }
    public static void main(String[] args) {
        eq("Hello", Component.literal("Hello"));
        eq("Salut șțâ 日本語 😀", Component.literal("Salut șțâ 日本語 😀"));
        eq("fallback", Component.translatableWithFallback("key.freecam.toggle", "fallback"));
        eq("key.freecam.toggle", Component.translatable("key.freecam.toggle"));
        eq("key.freecam.toggle", Component.keybind("key.freecam.toggle"));
        eq("", Component.translatableWithFallback("key.freecam.toggle", ""));
        eq("prefix fallback suffix", Component.literal("prefix ").append(Component.translatableWithFallback("key.freecam.toggle", "fallback")).append(" suffix"));
        eq("%s", Component.translatableWithFallback("example", "%s", Component.keybind("key.freecam.toggle")));
        eq("", Component.literal(""));
        eq("x".repeat(384), Component.literal("x".repeat(6000)));
        eq("x".repeat(384), Component.literal("x".repeat(378)).append("x".repeat(100)));
        Component deep=Component.literal("deep");
        for(int i=0;i<100;i++) deep=Component.literal("").append(deep);
        eq("", deep);
        Component cycle=Component.literal("c");cycle.getSiblings().add(cycle);
        eq("c".repeat(33), cycle);
        Component wide=Component.empty();
        for(int i=0;i<1500;i++) wide.getSiblings().add(Component.empty());
        wide.getSiblings().add(Component.literal("not visited"));
        eq("",wide);
        Component boundary=Component.empty();
        for(int i=0;i<1022;i++) boundary.getSiblings().add(Component.empty());
        boundary.getSiblings().add(Component.literal("a"));
        boundary.getSiblings().add(Component.literal("not visited"));
        eq("a",boundary);
        String existing=new String("already plain");
        check(SafeSignText.flatten(Component.literal(existing))==existing,"Single literal should reuse its string");
        eq("key.freecam.toggle",guarded(Component.keybind("key.freecam.toggle").getContents(),List.of()));
        eq("fallback",guarded(Component.translatableWithFallback("key.freecam.toggle","fallback").getContents(),List.of()));
        eq("key.freecam.toggle tail",guarded(Component.keybind("key.freecam.toggle").getContents(),List.of(Component.literal(" tail"))));
        ComponentContents unknown=(ComponentContents) Proxy.newProxyInstance(ComponentContents.class.getClassLoader(),new Class<?>[]{ComponentContents.class},(proxy,method,arguments)->{throw new AssertionError("Unknown contents must not resolve");});
        eq("",guarded(unknown,List.of()));
        eq("retained",guarded(unknown,List.of(Component.literal("retained"))));
        eq("x".repeat(383), Component.literal("x".repeat(383)+"😀"));
        eq("x".repeat(383), Component.literal("x".repeat(383)).append("😀"));
        eq("x".repeat(382)+"😀", Component.literal("x".repeat(382)+"😀tail"));
        eq("x".repeat(382)+"😀", Component.literal("x".repeat(382)).append("😀tail"));
        eq("x".repeat(383), Component.literal("x".repeat(383)+"\uD83D").append("\uDE00"));
        eq("x".repeat(382)+"😀", Component.literal("x".repeat(382)+"\uD83D").append("\uDE00"));
        eq("😀", Component.literal("\uD83D").append("\uDE00"));
        eq("x".repeat(383), Component.translatableWithFallback("probe", "x".repeat(383)+"😀"));
        eq("x".repeat(383), Component.keybind("x".repeat(383)+"😀"));
        Component depthCut=Component.literal("\uD83D").append("\uDE00");
        for(int n=0;n<32;n++) depthCut=Component.empty().append(depthCut);
        eq("",depthCut);
        Component budgetCut=Component.empty();
        for(int n=0;n<1022;n++) budgetCut.getSiblings().add(Component.empty());
        budgetCut.getSiblings().add(Component.literal("\uD83D"));
        budgetCut.getSiblings().add(Component.literal("\uDE00"));
        eq("",budgetCut);
        Component skippedHigh=Component.literal("\uD83D");
        for(int n=0;n<34;n++) skippedHigh=Component.empty().append(skippedHigh);
        eq(" tail",Component.empty().append(skippedHigh).append("\uDE00 tail"));
        Component isolatedHighAtLimit = Component.literal("\uD83D");
        for(int n=0;n<33;n++) isolatedHighAtLimit=Component.empty().append(isolatedHighAtLimit);
        eq("", Component.empty().append(isolatedHighAtLimit).append("\uDE00"));
        eq("ab",Component.literal("a\uD83Db"));
        eq("ab",Component.literal("a\uDE00b"));
        eq("😀",Component.literal("\uDE00\uD83D😀\uDE00\uD83D"));
        eq("😀",Component.literal("\uD83D").append(Component.empty()).append("\uDE00"));
        eq("ab",Component.translatableWithFallback("probe", "a\uD83Db"));
        eq("ab",Component.keybind("a\uDE00b"));
        eq("a😀b", Component.literal("a\uDE00\uD83D").append("\uDE00b\uD83D"));
        String originalUnicode=new String("Salut 😀 日本語");
        check(SafeSignText.flatten(Component.literal(originalUnicode))==originalUnicode,"Valid Unicode literal should reuse its string");
        System.out.println("PASS: " + checks + " sanitizer checks on actual Minecraft 1.21.11 classes");
    }
}
