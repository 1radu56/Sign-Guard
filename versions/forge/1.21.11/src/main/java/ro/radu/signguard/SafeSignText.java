package ro.radu.signguard;

import net.minecraft.network.chat.contents.KeybindContents;
import net.minecraft.network.chat.contents.PlainTextContents;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentContents;
import net.minecraft.network.chat.contents.TranslatableContents;

/** Uses only text supplied by the server, never local translations or key mappings. */
public final class SafeSignText {
    // Minecraft 1.21.11 ServerboundSignUpdatePacket decodes at most 384 UTF-16 units per line.
    private static final int MAX_LENGTH = 384;
    private static final int MAX_DEPTH = 32;
    private static final int MAX_COMPONENTS = 1024;

    private SafeSignText() {}

    public static String flatten(Component component) {
        if (component.getSiblings().isEmpty()) {
            String value = rawText(component.getContents());
            return validUnicodePrefix(value, Math.min(value.length(), MAX_LENGTH));
        }
        StringBuilder output = new StringBuilder();
        append(component, output, 0, new int[]{MAX_COMPONENTS});
        String value = output.toString();
        return validUnicodePrefix(value, value.length());
    }

    /**
     * Preserve valid pairs across components; discard isolated surrogate halves.
     * Validation runs after traversal, so length, depth and component limits are all covered.
     * Valid, untruncated single lines keep their original String without copying.
     */
    private static String validUnicodePrefix(String value, int end) {
        int firstInvalid = -1;
        for (int i = 0; i < end; i++) {
            char unit = value.charAt(i);
            if (Character.isHighSurrogate(unit)) {
                if (i + 1 < end && Character.isLowSurrogate(value.charAt(i + 1))) {
                    i++;
                } else {
                    firstInvalid = i;
                    break;
                }
            } else if (Character.isLowSurrogate(unit)) {
                firstInvalid = i;
                break;
            }
        }
        if (firstInvalid < 0) return end == value.length() ? value : value.substring(0, end);
        StringBuilder clean = new StringBuilder(end);
        clean.append(value, 0, firstInvalid);
        for (int i = firstInvalid; i < end; i++) {
            char unit = value.charAt(i);
            if (Character.isHighSurrogate(unit)) {
                if (i + 1 < end && Character.isLowSurrogate(value.charAt(i + 1))) {
                    clean.append(unit).append(value.charAt(++i));
                }
            } else if (!Character.isLowSurrogate(unit)) {
                clean.append(unit);
            }
        }
        return clean.toString();
    }

    private static String rawText(ComponentContents contents) {
        return switch (contents) {
            case PlainTextContents plain -> plain.text();
            case TranslatableContents translated ->
                translated.getFallback() != null ? translated.getFallback() : translated.getKey();
            case KeybindContents keybind -> keybind.getName();
            default -> ""; // Never resolve unknown dynamic contents on the client.
        };
    }

    private static void append(Component component, StringBuilder output, int depth, int[] remaining) {
        if (remaining[0] <= 0 || output.length() >= MAX_LENGTH) return;
        remaining[0]--;
        if (depth > MAX_DEPTH) return;
        String value = rawText(component.getContents());
        output.append(value, 0, Math.min(value.length(), MAX_LENGTH - output.length()));
        for (Component sibling : component.getSiblings()) {
            if (remaining[0] <= 0 || output.length() >= MAX_LENGTH) break;
            append(sibling, output, depth + 1, remaining);
        }
    }
}
