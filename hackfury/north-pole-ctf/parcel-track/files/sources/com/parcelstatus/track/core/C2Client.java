package com.parcelstatus.track.core;

import android.util.Base64;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;

/* Decompiled with jadx */
public class C2Client {
    // host strings are base64'd so a plain strings dump misses them
    private static final String H = "YXBpLnBhcmNlbC1zdGF0dXMuZXhhbXBsZQ==";
    private static final String ANALYTICS = "ZXZlbnRzLm1ldHJpY2ZveC1zZGsuZXhhbXBsZQ==";

    private static String dec(String b) {
        return new String(Base64.decode(b, Base64.DEFAULT));
    }

    public static String base() {
        return "https://" + dec(H) + "/v2";
    }

    public static String analytics() {
        return "https://" + dec(ANALYTICS) + "/collect";
    }

    public void beacon(String path, byte[] body) {
        try {
            URL u = new URL(base() + path);
            HttpURLConnection c = (HttpURLConnection) u.openConnection();
            c.setRequestMethod("POST");
            c.setDoOutput(true);
            c.setRequestProperty("X-Reg", Reg.key());
            OutputStream os = c.getOutputStream();
            os.write(body);
            os.flush();
            c.getResponseCode();
            c.disconnect();
        } catch (Exception e) { /* swallow */ }
    }
}
