package com.bleh.ai;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

public class MainActivity extends Activity {

    private static final String URL = "http://127.0.0.1:8765/";
    private WebView web;
    private final Handler handler = new Handler();
    private boolean starting = false;

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);

        web = new WebView(this);

        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setDomStorageEnabled(true);
        web.getSettings().setLoadWithOverviewMode(true);
        web.getSettings().setUseWideViewPort(true);
        web.getSettings().setAllowFileAccess(false);
        web.getSettings().setAllowContentAccess(false);

        web.setWebChromeClient(new WebChromeClient());

        web.setWebViewClient(new WebViewClient() {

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
        startTermux();
        web.loadUrl(URL);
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
    public void onBackPressed() {
        if (web != null && web.canGoBack()) {
            web.goBack();
        } else {
            super.onBackPressed();
        }
    }

    @Override
    protected void onDestroy() {
        handler.removeCallbacksAndMessages(null);

        if (web != null) {
            web.destroy();
        }

        super.onDestroy();
    }
}
