import io.netty.buffer.Unpooled;
import net.minecraft.network.PacketByteBuf;
import net.minecraft.network.packet.c2s.play.UpdateSignC2SPacket;
import net.minecraft.text.Text;
import net.minecraft.util.math.BlockPos;
import ro.radu.signguard.SafeSignText;

/** Exercise the actual server-bound sign packet codec, including its decoding limit. */
public final class SignPacketRoundTripTest {
    private static int checks;

    private static void roundTrip(Text input) {
        String sanitized = SafeSignText.flatten(input);
        PacketByteBuf buffer = new PacketByteBuf(Unpooled.buffer());
        try {
            var outgoing = new UpdateSignC2SPacket(BlockPos.ORIGIN, true,
                sanitized, sanitized, sanitized, sanitized);
            UpdateSignC2SPacket.CODEC.encode(buffer, outgoing);
            var decoded = UpdateSignC2SPacket.CODEC.decode(buffer);
            for (String line : decoded.getText()) {
                if (!line.equals(sanitized)) throw new AssertionError("Packet changed sanitized text");
            }
            if (buffer.isReadable()) throw new AssertionError("Packet was not fully consumed");
            checks++;
        } finally {
            buffer.release();
        }
    }

    public static void main(String[] args) {
        // Regression: 385 units were previously returned, then rejected by readString(384).
        roundTrip(Text.translatable("x".repeat(385)));
        roundTrip(Text.keybind("x".repeat(385)));
        roundTrip(Text.translatableWithFallback("probe", "x".repeat(4096)));
        roundTrip(Text.literal("x".repeat(384)));
        roundTrip(Text.literal("x".repeat(385)));
        roundTrip(Text.literal("x".repeat(383) + "😀"));
        roundTrip(Text.literal("x".repeat(382) + "😀"));
        roundTrip(Text.literal("x".repeat(383)).append("😀"));
        roundTrip(Text.literal("x".repeat(382) + "\uD83D").append("\uDE00"));
        roundTrip(Text.literal("x".repeat(383) + "\uD83D").append("\uDE00"));
        roundTrip(Text.literal("Salut șțâ 日本語 😀"));
        roundTrip(Text.empty());
        System.out.println("PASS: " + checks + " actual Minecraft 1.21.11 sign packet round trips");
    }
}
