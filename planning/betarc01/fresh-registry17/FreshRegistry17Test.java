package vn.rtr.aeris.mission;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.Arrays;

public final class FreshRegistry17Test {
    private static final String AUTH = "a".repeat(64);
    private static final String OTHER = "b".repeat(64);
    private static final String ZERO = "0".repeat(64);
    private static final String GENERATION = "1".repeat(32);
    private static final byte[] JOURNAL_MAGIC =
            "AERIS_INPUT_JOURNAL_V2\n".getBytes(StandardCharsets.US_ASCII);

    private interface Operation {
        void run() throws IOException;
    }

    private static void check(boolean condition, String reason) {
        if (!condition) {
            throw new AssertionError(reason);
        }
    }

    private static void refused(Operation action, String scenario) throws IOException {
        try {
            action.run();
        } catch (IOException expected) {
            return;
        }
        throw new AssertionError("accepted " + scenario);
    }

    private static void sync(File directory) throws IOException {
        try (FileChannel channel = FileChannel.open(directory.toPath(), StandardOpenOption.READ)) {
            channel.force(true);
        }
    }

    private static JournalRegistry17 registry(
            Path root, JournalGuard17.Boundary boundary, JournalLifecycle17.Sync sync) throws IOException {
        return new JournalRegistry17(root.toFile(), sync, point -> {}, boundary);
    }

    private static Path index(Path root) {
        return root.resolve("product-input-registry17/highwater.aj17");
    }

    private static void empty(JournalRegistry17.Snapshot s) {
        check(!s.pending && !s.head.equals(ZERO), "committed head");
        check(s.reservedGenerations == 0 && s.committedGenerations == 0
                && s.reservedRecords == 0 && s.committedRecords == 0
                && s.reservedArchives == 0 && s.committedArchives == 0
                && s.reservedRequests == 0 && s.committedReceipts == 0, "zero counters");
    }

    public static void main(String[] args) throws Exception {
        Path scratch = Path.of(args[0]);
        JournalGuard17.Boundary ordinary = new JournalGuard17.Boundary();
        Path root = Files.createDirectory(scratch.resolve("pristine"));
        refused(() -> registry(root, ordinary, FreshRegistry17Test::sync), "no writer lock");
        try (JournalGuard17.Scope ignored = JournalGuard17.enter(
                root.toFile(), ordinary, FreshRegistry17Test::sync, 32768)) {
            JournalRegistry17 writer = registry(root, ordinary, FreshRegistry17Test::sync);
            refused(() -> writer.initializeFresh(ZERO), "zero authorization");
            check(!Files.exists(index(root)), "invalid authorization wrote index");
            JournalRegistry17.Snapshot initial = writer.initializeFresh(AUTH);
            empty(initial);
            byte[] original = Files.readAllBytes(index(root));
            Files.write(scratch.resolve("original-fresh.aj17"), original, StandardOpenOption.CREATE_NEW);
            JournalRegistry17 reopened = registry(root, ordinary, FreshRegistry17Test::sync);
            JournalRegistry17.Snapshot anchored = reopened.inspect(initial.head, false);
            empty(anchored);
            check(anchored.externalAnchorVerified, "known external head");
            refused(() -> reopened.inspect(OTHER, false), "wrong external head");
            check(reopened.initializeFresh(AUTH).head.equals(initial.head), "exact idempotent initialization");
            refused(() -> reopened.initializeFresh(OTHER), "different authorization");
            check(Arrays.equals(original, Files.readAllBytes(index(root))), "duplicate changed original bytes");
            Path active = Files.createDirectory(root.resolve("product-input01"));
            JournalRegistry17.Ticket intent = reopened.beginGeneration(GENERATION);
            Files.write(active.resolve(GENERATION + ".aj02"), JOURNAL_MAGIC, StandardOpenOption.CREATE_NEW);
            reopened.commitGeneration(intent, JOURNAL_MAGIC.length, ZERO);
            JournalRegistry17.Snapshot advanced = registry(root, ordinary, FreshRegistry17Test::sync)
                    .inspect(initial.head, false);
            check(advanced.reservedGenerations == 1 && advanced.committedGenerations == 1
                    && advanced.reservedRequests == 0, "first generation charged exactly once");
            refused(() -> reopened.initializeFresh(AUTH), "reinitialization after producer");
        }
        System.out.println("PASS genesis, external head, idempotency, first producer and guards");

        Path occupied = Files.createDirectory(scratch.resolve("occupied"));
        Files.createDirectory(occupied.resolve("product-input01"));
        try (JournalGuard17.Scope ignored = JournalGuard17.enter(
                occupied.toFile(), ordinary, FreshRegistry17Test::sync, 32768)) {
            refused(() -> registry(occupied, ordinary, FreshRegistry17Test::sync).initializeFresh(AUTH),
                    "preexisting input directory");
            check(!Files.exists(index(occupied)), "occupied path wrote index");
        }
        System.out.println("PASS preexisting app state refused");

        Path torn = Files.createDirectory(scratch.resolve("torn"));
        JournalGuard17.Boundary tear = new JournalGuard17.Boundary() {
            @Override
            public FileOutputStream exclusive(File file) throws IOException {
                if (!file.createNewFile()) {
                    throw new IOException("mock exclusive");
                }
                return new FileOutputStream(file) {
                    @Override
                    public void write(byte[] value) throws IOException {
                        super.write(value, 0, value.length / 2);
                        getFD().sync();
                        throw new IOException("mock interruption during write");
                    }
                };
            }
        };
        try (JournalGuard17.Scope ignored = JournalGuard17.enter(
                torn.toFile(), tear, FreshRegistry17Test::sync, 32768)) {
            refused(() -> registry(torn, tear, FreshRegistry17Test::sync).initializeFresh(AUTH), "torn write");
            check(!Files.exists(index(torn)), "torn temp published");
        }
        try (JournalGuard17.Scope ignored = JournalGuard17.enter(
                torn.toFile(), ordinary, FreshRegistry17Test::sync, 32768)) {
            refused(() -> registry(torn, ordinary, FreshRegistry17Test::sync).initializeFresh(AUTH), "retry torn write");
            check(!Files.exists(index(torn)), "torn state rewritten");
        }
        System.out.println("PASS interrupted write preserved and refused on restart");

        Path published = Files.createDirectory(scratch.resolve("published"));
        try (JournalGuard17.Scope ignored = JournalGuard17.enter(
                published.toFile(), ordinary, FreshRegistry17Test::sync, 32768)) {
            refused(() -> registry(published, ordinary, directory -> {
                if (directory.getName().equals("product-input-registry17") && Files.exists(index(published))) {
                    throw new IOException("mock interruption after publish");
                }
                sync(directory);
            }).initializeFresh(AUTH), "publish before directory fsync");
            byte[] complete = Files.readAllBytes(index(published));
            empty(registry(published, ordinary, FreshRegistry17Test::sync).initializeFresh(AUTH));
            check(Arrays.equals(complete, Files.readAllBytes(index(published))), "replay changed published bytes");
        }
        System.out.println("PASS complete publication recovered after directory fsync interruption");
    }
}
