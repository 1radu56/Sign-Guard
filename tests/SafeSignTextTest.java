import net.minecraft.text.Text;
import net.minecraft.text.TextContent;
import ro.radu.signguard.SafeSignText;
import java.lang.reflect.Proxy;
import java.util.List;

public class SafeSignTextTest {
    private static int checks;
    private static void check(boolean value, String message) {
        checks++;
        if (!value) throw new AssertionError(message);
    }
    private static void eq(String expected, Text input) {
        String actual = SafeSignText.flatten(input);
        check(expected.equals(actual), expected + " != " + actual);
    }
    private static Text wrapInEmptyParents(Text child, int levels) {
        for (int i = 0; i < levels; i++) child = Text.empty().append(child);
        return child;
    }
    private static Text guarded(TextContent contents, List<Text> siblings) {
        return (Text) Proxy.newProxyInstance(Text.class.getClassLoader(), new Class<?>[]{Text.class}, (proxy, method, args) -> {
            return switch (method.getName()) {
                case "getContent" -> contents;
                case "getSiblings" -> siblings;
                default -> throw new AssertionError("Unexpected local resolution: " + method.getName());
            };
        });
    }
    public static void main(String[] args) {
        eq("Hello", Text.literal("Hello"));
        eq("Salut șțâ 日本語 😀", Text.literal("Salut șțâ 日本語 😀"));
        eq("fallback", Text.translatableWithFallback("key.freecam.toggle", "fallback"));
        eq("key.freecam.toggle", Text.translatable("key.freecam.toggle"));
        eq("key.freecam.toggle", Text.keybind("key.freecam.toggle"));
        eq("", Text.translatableWithFallback("key.freecam.toggle", ""));
        eq("prefix fallback suffix", Text.literal("prefix ").append(Text.translatableWithFallback("key.freecam.toggle", "fallback")).append(" suffix"));
        eq("%s", Text.translatableWithFallback("example", "%s", Text.keybind("key.freecam.toggle")));
        eq("", Text.literal(""));
        eq("x".repeat(384), Text.literal("x".repeat(6000)));
        eq("x".repeat(384), Text.literal("x".repeat(378)).append("x".repeat(100)));
        Text deep=Text.literal("deep");
        for(int i=0;i<100;i++) deep=Text.literal("").append(deep);
        eq("", deep);
        Text cycle=Text.literal("c");cycle.getSiblings().add(cycle);
        eq("c".repeat(33), cycle);
        Text wide=Text.empty();
        for(int i=0;i<1500;i++) wide.getSiblings().add(Text.empty());
        wide.getSiblings().add(Text.literal("not visited"));
        eq("",wide);
        Text boundary=Text.empty();
        for(int i=0;i<1022;i++) boundary.getSiblings().add(Text.empty());
        boundary.getSiblings().add(Text.literal("a"));
        boundary.getSiblings().add(Text.literal("not visited"));
        eq("a",boundary);
        String existing=new String("already plain");
        check(SafeSignText.flatten(Text.literal(existing))==existing,"Single literal should reuse its string");
        eq("key.freecam.toggle",guarded(Text.keybind("key.freecam.toggle").getContent(),List.of()));
        eq("fallback",guarded(Text.translatableWithFallback("key.freecam.toggle","fallback").getContent(),List.of()));
        eq("key.freecam.toggle tail",guarded(Text.keybind("key.freecam.toggle").getContent(),List.of(Text.literal(" tail"))));
        TextContent unknown=(TextContent) Proxy.newProxyInstance(TextContent.class.getClassLoader(),new Class<?>[]{TextContent.class},(proxy,method,arguments)->{throw new AssertionError("Unknown contents must not resolve");});
        eq("",guarded(unknown,List.of()));
        eq("retained",guarded(unknown,List.of(Text.literal("retained"))));
        eq("x".repeat(383), Text.literal("x".repeat(383)+"😀"));
        eq("x".repeat(383), Text.literal("x".repeat(383)).append("😀"));
        eq("x".repeat(382)+"😀", Text.literal("x".repeat(382)+"😀tail"));
        eq("x".repeat(382)+"😀", Text.literal("x".repeat(382)).append("😀tail"));
        eq("x".repeat(383), Text.literal("x".repeat(383)+"\uD83D").append("\uDE00"));
        eq("x".repeat(382)+"😀", Text.literal("x".repeat(382)+"\uD83D").append("\uDE00"));
        eq("😀", Text.literal("\uD83D").append("\uDE00"));
        eq("x".repeat(383), Text.translatableWithFallback("probe", "x".repeat(383)+"😀"));
        eq("x".repeat(383), Text.keybind("x".repeat(383)+"😀"));
        eq("", wrapInEmptyParents(Text.literal("\uD83D").append("\uDE00"), 32));
        Text budgetCut=Text.empty();
        for(int n=0;n<1022;n++) budgetCut.getSiblings().add(Text.empty());
        budgetCut.getSiblings().add(Text.literal("\uD83D"));
        budgetCut.getSiblings().add(Text.literal("\uDE00"));
        eq("",budgetCut);
        eq("", Text.empty().append(wrapInEmptyParents(Text.literal("\uD83D"), 33)).append("\uDE00"));
        eq(" tail", Text.empty().append(wrapInEmptyParents(Text.literal("\uD83D"), 34)).append("\uDE00 tail"));
        eq("ab",Text.literal("a\uD83Db"));
        eq("ab",Text.literal("a\uDE00b"));
        eq("😀",Text.literal("\uDE00\uD83D😀\uDE00\uD83D"));
        eq("😀",Text.literal("\uD83D").append(Text.empty()).append("\uDE00"));
        eq("ab",Text.translatableWithFallback("probe", "a\uD83Db"));
        eq("ab",Text.keybind("a\uDE00b"));
        eq("a😀b", Text.literal("a\uDE00\uD83D").append("\uDE00b\uD83D"));
        String originalUnicode=new String("Salut 😀 日本語");
        check(SafeSignText.flatten(Text.literal(originalUnicode))==originalUnicode,"Valid Unicode literal should reuse its string");
        System.out.println("PASS: " + checks + " sanitizer checks on actual Minecraft 1.21.11 classes");
    }
}
