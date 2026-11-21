import android.os.Process;
import android.os.SystemClock;
import android.system.Os;
import android.system.OsConstants;
import android.system.StructStat;

import java.io.File;
import java.io.FileDescriptor;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;

public final class AndroidFence13 {
    private static final String PACKAGE = "vn.rtr.aeris.betasim09";
    private static final String DATA = "/data/user/0/" + PACKAGE;
    private static final String ROOT = DATA + "/files";
    private static final String DIR = ROOT + "/product-input-lifecycle17";
    private static final String PATH = DIR + "/guard.lock";
    private static final String BOOT_ID = "/proc/sys/kernel/random/boot_id";

    private static void require(boolean condition, String reason) throws IOException {
        if (!condition) {
            throw new IOException(reason);
        }
    }

    private static String readSmall(String path, int bound) throws IOException {
        byte[] raw = new byte[bound + 1];
        int count = 0;
        try (FileInputStream input = new FileInputStream(path)) {
            while (count < raw.length) {
                int amount = input.read(raw, count, raw.length - count);
                if (amount < 0) {
                    break;
                }
                count += amount;
            }
        }
        require(count > 0 && count <= bound, "PROC_BOUND");
        return new String(raw, 0, count, StandardCharsets.US_ASCII).trim();
    }

    private static long startTicks(int pid) throws IOException {
        String raw = readSmall("/proc/self/stat", 4096);
        int endName = raw.lastIndexOf(')');
        require(raw.startsWith(pid + " (") && endName > 0 && endName + 2 < raw.length()
                && raw.charAt(endName + 1) == ' ', "PROC_SELF_STAT");
        String[] fields = raw.substring(endName + 2).split(" +");
        require(fields.length >= 20, "PROC_SELF_START");
        long ticks = decimal(fields[19]);
        require(ticks > 0, "PROC_SELF_START");
        return ticks;
    }

    private static long decimal(String raw) throws IOException {
        require(raw.matches("0|[1-9][0-9]{0,18}"), "DECIMAL");
        return Long.parseLong(raw);
    }

    private static void checkDir(String name, int uid) throws Exception {
        StructStat fact = Os.lstat(name);
        require(OsConstants.S_ISDIR(fact.st_mode) && fact.st_uid == uid, "EXACT_DATA_DIRECTORY");
    }

    private static void checkFile(StructStat fact, int uid, long dev, long ino) throws IOException {
        require(OsConstants.S_ISREG(fact.st_mode) && fact.st_nlink == 1
                && fact.st_uid == uid && (fact.st_mode & 0777) == 0600 && fact.st_size == 0
                && fact.st_dev == dev && fact.st_ino == ino, "EXACT_GUARD_IDENTITY");
    }

    private static int execute(String[] args) throws Exception {
        require(args.length == 8, "USAGE_MODE_PACKAGE_ROOT_UID_BOOT_DEV_INO_NONCE");
        boolean holder = args[0].equals("HOLD");
        require(holder || args[0].equals("CONTEND"), "MODE");
        require(args[1].equals(PACKAGE) && args[2].equals(ROOT), "EXACT_PACKAGE_AND_ROOT");
        long declaredUid = decimal(args[3]);
        require(declaredUid >= 10000 && declaredUid <= 19999, "PRIMARY_USER_APP_UID");
        int uid = (int) declaredUid;
        require(Process.myUid() == uid && Os.getuid() == uid && Os.geteuid() == uid, "EXACT_RUN_AS_UID");
        String boot = args[4];
        require(boot.matches("[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}")
                && readSmall(BOOT_ID, 64).equals(boot), "EXACT_KERNEL_BOOT");
        long dev = decimal(args[5]);
        long ino = decimal(args[6]);
        String nonce = args[7];
        require(ino > 0 && nonce.matches("[a-f0-9]{32}"), "IDENTITY_OR_NONCE");
        int pid = Process.myPid();
        long ticks = startTicks(pid);
        require(new File(PATH).getCanonicalPath().equals(PATH), "CANONICAL_GUARD_PATH");
        checkDir(DATA, uid);
        checkDir(ROOT, uid);
        checkDir(DIR, uid);

        long started = SystemClock.elapsedRealtimeNanos();
        checkFile(Os.lstat(PATH), uid, dev, ino);
        FileDescriptor fd = Os.open(PATH, OsConstants.O_RDWR | OsConstants.O_NOFOLLOW, 0);
        boolean acquired;
        try (FileOutputStream handle = new FileOutputStream(fd)) {
            LockProbe.Check check = () -> {
                checkFile(Os.fstat(fd), uid, dev, ino);
                checkFile(Os.lstat(PATH), uid, dev, ino);
            };
            check.validate();
            acquired = LockProbe.run(handle.getChannel(), started, holder ? LockProbe.MAX_LEASE_MS : 0,
                    SystemClock::elapsedRealtimeNanos, check,
                    (stage, at, until) -> {
                        // The single host line is an observation, never archive or flight authority.
                        System.out.println("FENCE13 " + nonce + " " + args[0] + " " + stage
                                + " " + uid + " " + boot + " " + pid + " " + ticks + " " + dev + " " + ino
                                + " " + started + " " + at + " " + until);
                        if (System.out.checkError()) {
                            throw new IllegalStateException("EVIDENCE_OUTPUT_FAILED");
                        }
                    });
        } finally {
            if (fd.valid()) {
                Os.close(fd);
            }
        }
        return acquired ? 0 : 3;
    }

    public static void main(String[] args) {
        try {
            int code = execute(args);
            if (code != 0) {
                System.exit(code);
            }
        } catch (Exception error) {
            String reason = error.getMessage();
            System.err.println("FENCE13_REFUSED " + (reason != null && reason.matches("[A-Z0-9_]{1,64}")
                    ? reason : error.getClass().getSimpleName()));
            System.exit(2);
        }
    }

    private AndroidFence13() {}
}
