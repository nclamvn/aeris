import java.io.IOException;
import java.nio.channels.FileChannel;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.Map;

public final class JvmFence13 {
    private static Map<String, Object> facts(Path lock) throws IOException {
        return Files.readAttributes(lock, "unix:dev,ino,nlink,mode,size", LinkOption.NOFOLLOW_LINKS);
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 4) {
            throw new IOException("MOCK_ARGUMENTS");
        }
        Path lock = Path.of(args[0]);
        if (!lock.equals(lock.toRealPath())) {
            throw new IOException("MOCK_LOCK_ALIAS");
        }
        long dev = Long.parseLong(args[1]);
        long ino = Long.parseLong(args[2]);
        LockProbe.Check check = () -> {
            Map<String, Object> f = facts(lock);
            if (((Number) f.get("dev")).longValue() != dev || ((Number) f.get("ino")).longValue() != ino
                    || ((Number) f.get("nlink")).intValue() != 1 || ((Number) f.get("size")).longValue() != 0
                    || ((Number) f.get("mode")).intValue() != 0100600) {
                throw new IOException("MOCK_LOCK_IDENTITY");
            }
        };
        long started = System.nanoTime();
        check.validate();
        try (FileChannel channel = FileChannel.open(lock, StandardOpenOption.WRITE, LinkOption.NOFOLLOW_LINKS)) {
            if (!LockProbe.run(channel, started, Integer.parseInt(args[3]), System::nanoTime, check,
                    (stage, at, until) -> {
                        System.out.println(stage + " " + ProcessHandle.current().pid() + " " + started + " " + at + " " + until);
                        System.out.flush();
                    })) {
                System.exit(3);
            }
        }
    }

    private JvmFence13() {}
}
