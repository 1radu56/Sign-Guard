import java.nio.file.Files;
import java.nio.file.Path;
import com.google.gson.JsonParser;
import com.mojang.serialization.JsonOps;
import net.minecraft.server.packs.metadata.pack.PackMetadataSection;
import net.minecraft.server.packs.metadata.pack.PackFormat;

public final class ResourcePackTest {
    public static void main(String[] args) throws Exception {
        net.minecraft.SharedConstants.tryDetectVersion();
        net.minecraft.server.Bootstrap.bootStrap();
        var json = JsonParser.parseString(Files.readString(Path.of(args[0]))).getAsJsonObject().get("pack");
        var metadata = PackMetadataSection.CLIENT_TYPE.codec().parse(JsonOps.INSTANCE, json).getOrThrow();
        if (!metadata.supportedFormats().isValueInRange(PackFormat.of(88, 0)))
            throw new AssertionError("Incorrect Minecraft 26.2 resource format");
        System.out.println("Minecraft 26.2 resource pack metadata: valid");
    }
}
