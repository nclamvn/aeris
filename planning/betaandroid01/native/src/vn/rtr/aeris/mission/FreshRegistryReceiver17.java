package vn.rtr.aeris.mission;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import java.io.File;
import java.io.IOException;
import java.util.concurrent.RejectedExecutionException;
import java.util.concurrent.SynchronousQueue;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;

/** One administrative initialization for the isolated development application. */
public final class FreshRegistryReceiver17 extends BroadcastReceiver {
    private static final String PACKAGE = "vn.rtr.aeris.betasim09";
    private static final String ACTION = "vn.rtr.aeris.mission.FRESH_REGISTRY17";
    private static final ThreadPoolExecutor IO = new ThreadPoolExecutor(
            0, 1, 10, TimeUnit.SECONDS, new SynchronousQueue<Runnable>());

    @Override
    public void onReceive(Context context, Intent intent) {
        String authorization = intent.getStringExtra("authorizationSHA256");
        String nonce = intent.getStringExtra("requestNonce");
        if (!isOrderedBroadcast() || !ACTION.equals(intent.getAction())
                || !PACKAGE.equals(context.getPackageName())
                || (context.getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) == 0
                || authorization == null || !authorization.matches("[a-f0-9]{64}")
                || nonce == null || !nonce.matches("[a-f0-9]{32}")) {
            return;
        }
        final PendingResult result = goAsync();
        try {
            IO.execute(() -> initialize(context, authorization, nonce, result));
        } catch (RejectedExecutionException busy) {
            finish(result, Activity.RESULT_CANCELED, "FRESH_INIT_BUSY");
        }
    }

    private static void initialize(Context context, String authorization, String nonce, PendingResult result) {
        String data;
        int code;
        try {
            JournalAndroidBoundary17 boundary = new JournalAndroidBoundary17();
            File files = context.getFilesDir();
            if (!boundary.fact(files).directory) {
                throw new IOException("FRESH_INIT_FILES_LEAF");
            }
            File root = files.getCanonicalFile();
            File[] entries = root.listFiles();
            if (entries == null || entries.length > 2) {
                throw new IOException("FRESH_INIT_PRIVATE_FOOTPRINT");
            }
            for (File entry : entries) {
                String name = entry.getName();
                if ((!name.equals("product-input-lifecycle17") && !name.equals("product-input-registry17"))
                        || !boundary.fact(entry).directory) {
                    throw new IOException("FRESH_INIT_PRIVATE_FOOTPRINT");
                }
            }
            try (JournalGuard17.Scope ignored = JournalGuard17.enter(
                    root, boundary, JournalLifecycleReceiver17::sync, 32768)) {
                JournalRegistry17 registry = new JournalRegistry17(
                        root, JournalLifecycleReceiver17::sync, point -> {}, boundary);
                JournalRegistry17.Snapshot snapshot = registry.initializeFresh(authorization);
                data = "FRESH_INIT_OK " + nonce + " " + snapshot.head;
            }
            code = Activity.RESULT_OK;
        } catch (IOException | RuntimeException error) {
            String reason = error.getMessage();
            data = "FRESH_INIT_REFUSED " + nonce + " " + (
                    reason != null && reason.matches("[A-Z0-9_]{1,96}") ? reason : "INTERNAL");
            code = Activity.RESULT_CANCELED;
        }
        finish(result, code, data);
    }

    private static void finish(PendingResult result, int code, String data) {
        try {
            result.setResultCode(code);
            result.setResultData(data);
        } finally {
            result.finish();
        }
    }
}
