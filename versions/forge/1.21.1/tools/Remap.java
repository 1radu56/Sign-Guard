import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import net.fabricmc.tinyremapper.OutputConsumerPath;
import net.fabricmc.tinyremapper.TinyRemapper;
import net.fabricmc.tinyremapper.TinyUtils;

/** Build-time helper only; never included in the runtime mod. */
public final class Remap {
    private Remap() {}

    public static void main(String[] args) throws Exception {
        Path input = Path.of(args[0]);
        Path output = Path.of(args[1]);
        Files.deleteIfExists(output);
        TinyRemapper remapper = TinyRemapper.newRemapper()
            .withMappings(TinyUtils.createTinyMappingProvider(Path.of(args[2]), args[3], args[4]))
            .checkPackageAccess(true)
            .fixPackageAccess(true)
            .build();
        try (OutputConsumerPath consumer = new OutputConsumerPath.Builder(output).build()) {
            if (args.length > 5) {
                remapper.readClassPath(Arrays.stream(args).skip(5).map(Path::of).toArray(Path[]::new));
            }
            remapper.readInputs(input);
            remapper.apply(consumer);
        } finally {
            remapper.finish();
        }
    }
}
