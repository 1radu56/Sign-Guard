import java.nio.file.Path;
import java.util.Optional;
import net.minecraft.network.chat.Component;
import net.minecraft.server.packs.PackLocationInfo;
import net.minecraft.server.packs.PathPackResources;
import net.minecraft.server.packs.repository.Pack;
import net.minecraft.server.packs.repository.PackSource;

public final class ResourcePackTest {
    public static void main(String[] args) {
        net.minecraft.SharedConstants.tryDetectVersion();
        net.minecraft.server.Bootstrap.bootStrap();
        var info = new PackLocationInfo("mod:signguard", Component.literal("SignGuard"), PackSource.DEFAULT, Optional.empty());
        var supplier = new PathPackResources.PathResourcesSupplier(Path.of(args[0]));
        var metadata = Pack.readPackMetadata(info, supplier, net.minecraft.server.packs.metadata.pack.PackFormat.of(94, 1), net.minecraft.server.packs.PackType.CLIENT_RESOURCES);
        if (metadata == null || !metadata.compatibility().isCompatible()) throw new AssertionError("Invalid resource pack metadata");
        System.out.println("Minecraft 1.21.11 resource pack metadata: valid");
    }
}
