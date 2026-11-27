import io.netty.buffer.Unpooled;
import java.util.List;
import net.minecraft.world.level.block.entity.SignTextSlot;
import net.minecraft.network.protocol.game.ServerboundSignUpdatePacket;
import net.minecraft.network.chat.Component;
import net.minecraft.core.BlockPos;
import ro.radu.signguard.SafeSignText;

/** Exercise the actual server-bound sign packet codec, including its decoding limit. */
public final class SignPacketRoundTripTest {
    private static int checks;

    private static void roundTrip(Component input) {
        String sanitized = SafeSignText.flatten(input);
        var buffer = Unpooled.buffer();
        try {
            var outgoing = new ServerboundSignUpdatePacket(BlockPos.ZERO,
                List.of(sanitized, sanitized, sanitized, sanitized), SignTextSlot.FRONT);
            ServerboundSignUpdatePacket.STREAM_CODEC.encode(buffer, outgoing);
            var decoded = ServerboundSignUpdatePacket.STREAM_CODEC.decode(buffer);
            if (decoded.lines().size() != 4 || decoded.slot() != SignTextSlot.FRONT || !decoded.pos().equals(BlockPos.ZERO))
                throw new AssertionError("Sign packet fields changed");
            for (String line : decoded.lines()) {
                if (!line.equals(sanitized)) throw new AssertionError("Packet changed sanitized text");
            }
            if (buffer.isReadable()) throw new AssertionError("Packet was not fully consumed");
            checks++;
        } finally {
            buffer.release();
        }
    }

    public static void main(String[] args) {
        var buffer = Unpooled.buffer();
        try {
            String tooLong = "x".repeat(385);
            var packet = new ServerboundSignUpdatePacket(BlockPos.ZERO,
                List.of(tooLong, "", "", ""), SignTextSlot.BACK);
            try {
                ServerboundSignUpdatePacket.STREAM_CODEC.encode(buffer, packet);
                ServerboundSignUpdatePacket.STREAM_CODEC.decode(buffer);
                throw new AssertionError("Expected 26.3 codec to reject oversized unsanitized line");
            } catch (io.netty.handler.codec.EncoderException | io.netty.handler.codec.DecoderException expected) {
                // The actual protocol rejects the unsanitized control.
            }
        } finally {
            buffer.release();
        }
        // Regression: 385 units were previously returned, then rejected by the fixed-size packet codec.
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
        System.out.println("PASS: " + checks + " actual Minecraft 26.3 sign packet round trips");
    }
}
