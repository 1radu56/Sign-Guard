package ro.radu.signguard;

import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentContents;
import net.minecraft.network.chat.contents.KeybindContents;
import net.minecraft.network.chat.contents.PlainTextContents;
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
            int end = Math.min(value.length(), MAX_LENGTH);
            int invalid = firstUnpairedSurrogate(value, end);
            if (invalid < 0) return end == value.length() ? value : value.substring(0, end);
            StringBuilder clean = new StringBuilder(end).append(value, 0, invalid);
            clean.setLength(end); // Only retained characters are written into this buffer.
            return repair(value, clean, invalid, end);
        }
        StringBuilder output = new StringBuilder();
        append(component, output, 0, MAX_COMPONENTS);
        // Check the assembled line so pairs split across components survive.
        int invalid = firstUnpairedSurrogate(output, output.length());
        return invalid < 0 ? output.toString() : repair(output, output, invalid, output.length());
    }

    private static int firstUnpairedSurrogate(CharSequence value, int end) {
        for (int i = 0; i < end; i++) {
            char unit = value.charAt(i);
            if (Character.isHighSurrogate(unit)) {
                if (i + 1 >= end || !Character.isLowSurrogate(value.charAt(i + 1))) return i;
                i++;
            } else if (Character.isLowSurrogate(unit)) {
                return i;
            }
        }
        return -1;
    }

    /** On composite lines the input and output share a buffer: writes always trail reads. */
    private static String repair(CharSequence value, StringBuilder output, int firstInvalid, int end) {
        int write = firstInvalid;
        for (int i = firstInvalid + 1; i < end; i++) {
            char unit = value.charAt(i);
            if (Character.isHighSurrogate(unit)) {
                if (i + 1 < end && Character.isLowSurrogate(value.charAt(i + 1))) {
                    output.setCharAt(write++, unit);
                    output.setCharAt(write++, value.charAt(++i));
                }
            } else if (!Character.isLowSurrogate(unit)) {
                output.setCharAt(write++, unit);
            }
        }
        output.setLength(write);
        return output.toString();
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

    private static int append(Component component, StringBuilder output, int depth, int remaining) {
        remaining--;
        if (depth > MAX_DEPTH) return remaining;
        String value = rawText(component.getContents());
        output.append(value, 0, Math.min(value.length(), MAX_LENGTH - output.length()));
        for (Component sibling : component.getSiblings()) {
            if (remaining == 0 || output.length() >= MAX_LENGTH) break;
            remaining = append(sibling, output, depth + 1, remaining);
        }
        return remaining;
    }
}
