package com.bleh.ai;

import android.Manifest;
import android.content.ContentValues;
import android.provider.MediaStore;
import android.util.Base64;
import android.webkit.JavascriptInterface;
import java.io.OutputStream;
import androidx.activity.ComponentActivity;
import androidx.activity.OnBackPressedCallback;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient.FileChooserParams;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;
import java.net.HttpURLConnection;
import java.net.URL;

public class MainActivity extends ComponentActivity {

    private static final String URL = "http://127.0.0.1:8765/";
    private static final int REQUEST_AUDIO_PERMISSION = 4102;
    private WebView web;
    private final Handler handler = new Handler();
    private boolean starting = false;
    private boolean firstPageAnimated = false;
    private PermissionRequest pendingAudioRequest;
    private ValueCallback<Uri[]> pendingFileCallback;
    private static final int REQUEST_BACKUP_FILE = 4103;

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);

        web = new WebView(this);
        web.setAlpha(0f);
        web.setTranslationY(12f);

        web.getSettings().setJavaScriptEnabled(true);
        web.addJavascriptInterface(new BackupBridge(), "BlehNative");
        web.getSettings().setDomStorageEnabled(true);
        web.getSettings().setLoadWithOverviewMode(true);
        web.getSettings().setUseWideViewPort(true);
        web.getSettings().setAllowFileAccess(false);
        web.getSettings().setAllowContentAccess(false);

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onPermissionRequest(final PermissionRequest request) {
                runOnUiThread(() -> handleWebPermissionRequest(request));
            }

            @Override
            public void onPermissionRequestCanceled(PermissionRequest request) {
                if (pendingAudioRequest == request) pendingAudioRequest = null;
            }

            @Override
            public boolean onShowFileChooser(
                WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (pendingFileCallback != null) pendingFileCallback.onReceiveValue(null);
                pendingFileCallback = callback;
                Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                intent.addCategory(Intent.CATEGORY_OPENABLE);
                intent.setType("application/json");
                intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                try {
                    startActivityForResult(intent, REQUEST_BACKUP_FILE);
                    return true;
                } catch (Exception e) {
                    pendingFileCallback = null;
                    callback.onReceiveValue(null);
                    Toast.makeText(MainActivity.this, "Could not open backup picker.", Toast.LENGTH_LONG).show();
                    return false;
                }
            }
        });

        web.setWebViewClient(new WebViewClient() {

            @Override
            public void onPageFinished(WebView view, String url) {
                super.onPageFinished(view, url);
                if (!firstPageAnimated && view == web) {
                    firstPageAnimated = true;
                    view.animate()
                        .alpha(1f)
                        .translationY(0f)
                        .setDuration(360L)
                        .start();
                }
            }

            @Override
            public boolean shouldOverrideUrlLoading(
                WebView view, WebResourceRequest request) {

                Uri uri = request.getUrl();

                if ("127.0.0.1".equals(uri.getHost())
                    && "http".equals(uri.getScheme())) {
                    return false;
                }

                Toast.makeText(
                    MainActivity.this,
                    "External navigation blocked",
                    Toast.LENGTH_SHORT
                ).show();

                return true;
            }

            @Override
            public void onReceivedError(
                WebView view,
                WebResourceRequest request,
                WebResourceError error) {

                if (request.isForMainFrame()) {
                    showRetryPage();
                }
            }
        });

        setContentView(web);

        getOnBackPressedDispatcher().addCallback(this, new OnBackPressedCallback(true) {
            @Override
            public void handleOnBackPressed() {
                if (web != null && web.canGoBack()) {
                    web.goBack();
                } else {
                    finish();
                }
            }
        });

        startTermux();
        waitForServerAndLoad();
    }

    public class BackupBridge {
        @JavascriptInterface
        public String saveBackup(String fileName, String base64Content) {
            if (android.os.Build.VERSION.SDK_INT < 29) {
                return "ERROR: Android 10 or newer is required for safe Downloads export.";
            }
            try {
                String safeName = fileName == null ? "BLEH_BACKUP.json"
                    : fileName.replaceAll("[^A-Za-z0-9._-]", "_");
                byte[] bytes = Base64.decode(base64Content, Base64.DEFAULT);
                ContentValues values = new ContentValues();
                values.put(MediaStore.Downloads.DISPLAY_NAME, safeName);
                values.put(MediaStore.Downloads.MIME_TYPE, "application/json");
                values.put(MediaStore.Downloads.RELATIVE_PATH, "Download/BLEH_BACKUP");
                values.put(MediaStore.Downloads.IS_PENDING, 1);
                android.content.ContentResolver resolver = getContentResolver();
                android.net.Uri uri = resolver.insert(
                    MediaStore.Downloads.EXTERNAL_CONTENT_URI, values);
                if (uri == null) return "ERROR: Could not create backup file.";
                try (OutputStream out = resolver.openOutputStream(uri)) {
                    if (out == null) throw new IllegalStateException("Could not open backup file.");
                    out.write(bytes);
                    out.flush();
                }
                ContentValues ready = new ContentValues();
                ready.put(MediaStore.Downloads.IS_PENDING, 0);
                resolver.update(uri, ready, null, null);
                return "OK:Download/BLEH_BACKUP/" + safeName;
            } catch (Exception e) {
                return "ERROR: " + e.getMessage();
            }
        }
    }

    private void handleWebPermissionRequest(PermissionRequest request) {
        Uri origin = Uri.parse(request.getOrigin().toString());
        boolean localOrigin = "http".equals(origin.getScheme())
            && "127.0.0.1".equals(origin.getHost())
            && (origin.getPort() == -1 || origin.getPort() == 8765);

        String[] resources = request.getResources();
        boolean audioOnly = resources != null && resources.length == 1
            && PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(resources[0]);

        if (!localOrigin || !audioOnly) {
            request.deny();
            return;
        }

        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO)
            == PackageManager.PERMISSION_GRANTED) {
            request.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});
            return;
        }

        if (pendingAudioRequest != null && pendingAudioRequest != request) {
            pendingAudioRequest.deny();
        }
        pendingAudioRequest = request;
        requestPermissions(
            new String[]{Manifest.permission.RECORD_AUDIO},
            REQUEST_AUDIO_PERMISSION
        );
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == REQUEST_BACKUP_FILE && pendingFileCallback != null) {
            Uri[] results = null;
            if (resultCode == RESULT_OK && data != null && data.getData() != null) {
                results = new Uri[]{data.getData()};
            }
            pendingFileCallback.onReceiveValue(results);
            pendingFileCallback = null;
        }
    }

    @Override
    public void onRequestPermissionsResult(
        int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);

        if (requestCode != REQUEST_AUDIO_PERMISSION) return;

        PermissionRequest request = pendingAudioRequest;
        pendingAudioRequest = null;

        if (request == null) return;

        if (grantResults.length > 0
            && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
            request.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});
        } else {
            request.deny();
            Toast.makeText(
                this,
                "Microphone permission is needed for voice input.",
                Toast.LENGTH_LONG
            ).show();
        }
    }

    private void startTermux() {
        if (starting) return;
        starting = true;

        try {
            Intent intent = new Intent("com.termux.RUN_COMMAND");

            intent.setClassName(
                "com.termux",
                "com.termux.app.RunCommandService"
            );

            intent.putExtra(
                "com.termux.RUN_COMMAND_PATH",
                "/data/data/com.termux/files/usr/bin/bash"
            );

            intent.putExtra(
                "com.termux.RUN_COMMAND_ARGUMENTS",
                new String[]{
                    "-lc",
                    "/data/data/com.termux/files/home/bleh_start.sh"
                }
            );

            intent.putExtra(
                "com.termux.RUN_COMMAND_WORKDIR",
                "/data/data/com.termux/files/home"
            );

            intent.putExtra(
                "com.termux.RUN_COMMAND_BACKGROUND",
                true
            );

            intent.putExtra("com.termux.RUN_COMMAND_SESSION_ACTION", "0");
            startService(intent);

        } catch (Exception e) {
            Toast.makeText(
                this,
                "Could not start Termux. Open Termux once and check permissions.",
                Toast.LENGTH_LONG
            ).show();
        }
    }

    private void waitForServerAndLoad() {
        Thread waiter = new Thread(() -> {
            boolean ready = false;
            for (int attempt = 0; attempt < 40; attempt++) {
                HttpURLConnection connection = null;
                try {
                    connection = (HttpURLConnection) new URL(URL).openConnection();
                    connection.setRequestMethod("GET");
                    connection.setConnectTimeout(900);
                    connection.setReadTimeout(1200);
                    connection.setUseCaches(false);
                    ready = connection.getResponseCode() == HttpURLConnection.HTTP_OK;
                    if (ready) break;
                } catch (Exception ignored) {
                    // Termux may still be starting; retry without blocking the UI.
                } finally {
                    if (connection != null) connection.disconnect();
                }
                try {
                    Thread.sleep(500);
                } catch (InterruptedException interrupted) {
                    Thread.currentThread().interrupt();
                    return;
                }
            }
            final boolean serverReady = ready;
            handler.post(() -> {
                if (web == null || isFinishing()) return;
                if (serverReady) web.loadUrl(URL);
                else showRetryPage();
            });
        }, "BLEH-server-readiness");
        waiter.setDaemon(true);
        waiter.start();
    }

    private void showRetryPage() {
        String html =
            "<html><head><meta name='viewport' content='width=device-width'>"
            + "</head><body style='background:#050A10;color:#00E5FF;"
            + "font-family:sans-serif;text-align:center;padding:20vh 20px'>"
            + "<h1>BLEH AI</h1>"
            + "<p>Connecting to your BLEH core...</p>"
            + "<p>Starting local assistant services.</p>"
            + "<button onclick='location.href=\"" + URL + "\"'>RETRY</button>"
            + "<script>setTimeout(function(){location.href='"
            + URL + "'},4000);</script>"
            + "</body></html>";

        web.loadDataWithBaseURL(
            URL, html, "text/html", "UTF-8", null
        );
    }

    @Override
    protected void onDestroy() {
        handler.removeCallbacksAndMessages(null);

        if (pendingFileCallback != null) {
            pendingFileCallback.onReceiveValue(null);
            pendingFileCallback = null;
        }

        if (pendingAudioRequest != null) {
            pendingAudioRequest.deny();
            pendingAudioRequest = null;
        }

        if (web != null) {
            web.destroy();
        }

        super.onDestroy();
    }
}
