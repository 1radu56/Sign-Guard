import io.netty.buffer.Unpooled;
import io.netty.handler.codec.DecoderException;
import io.netty.handler.codec.EncoderException;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.protocol.game.ServerboundSignUpdatePacket;
import net.minecraft.network.chat.Component;
import net.minecraft.core.BlockPos;
import ro.radu.signguard.SafeSignText;

/** Exercise the actual server-bound sign packet codec, including its decoding limit. */
public final class SignPacketRoundTripTest {
    private static int checks;

    private static void roundTrip(Component input) {
        String sanitized = SafeSignText.flatten(input);
        FriendlyByteBuf buffer = new FriendlyByteBuf(Unpooled.buffer());
        try {
            var outgoing = new ServerboundSignUpdatePacket(BlockPos.ZERO, true,
                sanitized, sanitized, sanitized, sanitized);
            ServerboundSignUpdatePacket.STREAM_CODEC.encode(buffer, outgoing);
            var decoded = ServerboundSignUpdatePacket.STREAM_CODEC.decode(buffer);
            for (String line : decoded.getLines()) {
                if (!line.equals(sanitized)) throw new AssertionError("Packet changed sanitized text");
            }
            if (buffer.isReadable()) throw new AssertionError("Packet was not fully consumed");
            checks++;
        } finally {
            buffer.release();
        }
    }

    public static void main(String[] args) {
        FriendlyByteBuf control = new FriendlyByteBuf(Unpooled.buffer());
        try {
            String tooLong = "x".repeat(385);
            var invalid = new ServerboundSignUpdatePacket(BlockPos.ZERO, true, tooLong, "", "", "");
            ServerboundSignUpdatePacket.STREAM_CODEC.encode(control, invalid);
            ServerboundSignUpdatePacket.STREAM_CODEC.decode(control);
            throw new AssertionError("Unfiltered 385-unit control unexpectedly accepted");
        } catch (EncoderException | DecoderException expected) {
            // The native protocol refused the invalid line, as expected.
        } finally {
            control.release();
        }
        // Regression: 385 units were previously returned, then rejected by readUtf(384).
        roundTrip(Component.translatable("x".repeat(385)));
        roundTrip(Component.keybind("x".repeat(385)));
        roundTrip(Component.translatableWithFallback("probe", "x".repeat(4096)));
        roundTrip(Component.literal("x".repeat(384)));
        roundTrip(Component.literal("x".repeat(385)));
        roundTrip(Component.literal("x".repeat(383) + "😀"));
        roundTrip(Component.literal("x".repeat(382) + "😀"));
        roundTrip(Component.literal("x".repeat(383)).append("😀"));
        roundTrip(Component.literal("x".repeat(382) + "\uD83D").append("\uDE00"));
        roundTrip(Component.literal("x".repeat(383) + "\uD83D").append("\uDE00"));
        roundTrip(Component.literal("Salut șțâ 日本語 😀"));
        roundTrip(Component.empty());
        System.out.println("PASS: " + checks + " actual Minecraft 1.21.11 sign packet round trips");
    }
}
