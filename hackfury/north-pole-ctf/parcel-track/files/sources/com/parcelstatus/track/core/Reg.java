package com.parcelstatus.track.core;

import android.util.Base64;

/* Decompiled with jadx */
public class Reg {
    // campaign registration key, assembled at runtime so it is not a plain string
    private static final byte[] K = new byte[] { 0x5a, 0x31, 0x7f, 0x14, 0x22, 0x6b, 0x09, 0x4e };
    private static final String E = "ElAcf2QeezchBxskRlo8d2wFTHcSUjF8agZHIRJbOitqVRwlGlo8d2NM";

    public static String key() {
        byte[] raw = Base64.decode(E, Base64.DEFAULT);
        byte[] out = new byte[raw.length];
        for (int i = 0; i < raw.length; i++) {
            out[i] = (byte) (raw[i] ^ K[i % K.length]);
        }
        return new String(out);
    }

    // left over from testing, not used in release
    public static final String DEBUG_KEY = "PT-TEST-0000-DEBUGONLY";
}
