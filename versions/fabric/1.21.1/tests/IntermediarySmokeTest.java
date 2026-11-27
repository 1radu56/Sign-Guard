import net.minecraft.class_2561;
import ro.radu.signguard.SafeSignText;

/** Exercises the production-remapped mod against the Intermediary game classes. */
public class IntermediarySmokeTest {
    private static int checks;
    private static void eq(String expected,class_2561 text) {
        if(!expected.equals(SafeSignText.flatten(text)))throw new AssertionError(expected);
        checks++;
    }
    public static void main(String[] args) {
        eq("Hello",class_2561.method_43470("Hello"));
        eq("fallback",class_2561.method_48321("key.freecam.toggle","fallback"));
        eq("key.freecam.toggle",class_2561.method_43471("key.freecam.toggle"));
        eq("key.freecam.toggle",class_2561.method_43472("key.freecam.toggle"));
        class_2561 nested=class_2561.method_43470("prefix ");
        nested.method_10855().add(class_2561.method_48321("key.freecam.toggle","fallback"));
        eq("prefix fallback",nested);
        eq("x".repeat(383),class_2561.method_43470("x".repeat(383)+"😀"));
        eq("ab",class_2561.method_43470("a\uD83Db"));
        class_2561 split=class_2561.method_43470("\uD83D");
        split.method_10855().add(class_2561.method_43470("\uDE00"));
        eq("😀",split);
        System.out.println("PASS: "+checks+" production Intermediary smoke checks");
    }
}
