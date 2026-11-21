import java.io.IOException;
import java.nio.channels.FileChannel;
import java.nio.channels.FileLock;
import java.nio.channels.OverlappingFileLockException;
import java.util.concurrent.TimeUnit;
import java.util.function.LongSupplier;

final class LockProbe {
    static final long WAIT_NS = TimeUnit.MILLISECONDS.toNanos(100);
    static final int MAX_LEASE_MS = 2000;

    interface Check {
        void validate() throws Exception;
    }

    interface Event {
        void emit(String stage, long at, long deadline);
    }

    private static void waitBriefly(long nanos) throws InterruptedException {
        TimeUnit.NANOSECONDS.sleep(Math.min(nanos, TimeUnit.MILLISECONDS.toNanos(1)));
    }

    static boolean run(FileChannel channel, long started, int leaseMs, LongSupplier clock, Check check, Event event)
            throws Exception {
        if (leaseMs < 0 || leaseMs > MAX_LEASE_MS) {
            throw new IOException("LEASE_BOUND");
        }
        long deadline = started + WAIT_NS;
        boolean busyObserved = false;
        while (clock.getAsLong() - deadline < 0) {
            FileLock attempt = null;
            try {
                attempt = channel.tryLock();
            } catch (OverlappingFileLockException busy) {
                // A second channel in this same process also cannot take the region.
            }
            if (attempt == null) {
                busyObserved = true;
                long remaining = deadline - clock.getAsLong();
                if (remaining > 0) {
                    waitBriefly(remaining);
                }
                continue;
            }
            long expires;
            try (FileLock lock = attempt) {
                check.validate();
                long acquired = clock.getAsLong();
                if (acquired - deadline >= 0) {
                    throw new IOException("ACQUISITION_DEADLINE");
                }
                expires = acquired + TimeUnit.MILLISECONDS.toNanos(leaseMs);
                event.emit("ACQUIRED", acquired, expires);
                long remaining;
                while ((remaining = expires - clock.getAsLong()) > 0) {
                    waitBriefly(remaining);
                }
                if (!lock.isValid()) {
                    throw new IOException("LOCK_INVALID_BEFORE_RELEASE");
                }
                check.validate();
            }
            event.emit("RELEASED", clock.getAsLong(), expires);
            return true;
        }
        check.validate();
        if (!busyObserved) {
            throw new IOException("ACQUISITION_NOT_OBSERVED");
        }
        event.emit("COLLISION", clock.getAsLong(), deadline);
        return false;
    }

    private LockProbe() {}
}
