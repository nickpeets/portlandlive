// push-send — drains public.push_outbox to Apple Push (APNs) and, since Dec 14 2026, Android (Firebase FCM v1).
// Secrets (Supabase → Edge Functions → Secrets): APNS_KEY_P8 (the AuthKey .p8 text), APNS_KEY_ID,
// FCM_SERVICE_ACCOUNT (the Firebase service-account JSON; Android is skipped until it is set).
// SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are provided by Supabase automatically.
// TestFlight and App Store builds both use the production APNs host.
import { createClient } from "npm:@supabase/supabase-js@2";
import { SignJWT, importPKCS8 } from "npm:jose@5";

const TEAM_ID = "74SDFKH9TV";
const TOPIC = "com.rainorshows.app";
const HOST = "https://api.push.apple.com";

let cachedJwt = { token: "", at: 0 };
async function apnsJwt(): Promise<string> {
  const now = Math.floor(Date.now() / 1000);
  if (cachedJwt.token && now - cachedJwt.at < 50 * 60) return cachedJwt.token;
  const key = await importPKCS8(Deno.env.get("APNS_KEY_P8")!.trim(), "ES256");
  const token = await new SignJWT({})
    .setProtectedHeader({ alg: "ES256", kid: Deno.env.get("APNS_KEY_ID")!.trim() })
    .setIssuer(TEAM_ID).setIssuedAt(now).sign(key);
  cachedJwt = { token, at: now };
  return token;
}

// ---- Android: FCM HTTP v1 with an OAuth token minted from the service account ----
let cachedFcm = { token: "", at: 0, project: "" };
async function fcmAuth(): Promise<{ token: string; project: string } | null> {
  const raw = Deno.env.get("FCM_SERVICE_ACCOUNT");
  if (!raw) return null;
  const now = Math.floor(Date.now() / 1000);
  if (cachedFcm.token && now - cachedFcm.at < 50 * 60) return cachedFcm;
  const sa = JSON.parse(raw);
  const key = await importPKCS8(sa.private_key, "RS256");
  const assertion = await new SignJWT({ scope: "https://www.googleapis.com/auth/firebase.messaging" })
    .setProtectedHeader({ alg: "RS256", typ: "JWT" })
    .setIssuer(sa.client_email).setSubject(sa.client_email)
    .setAudience("https://oauth2.googleapis.com/token").setIssuedAt(now).setExpirationTime(now + 3600).sign(key);
  const res = await fetch("https://oauth2.googleapis.com/token", {
    method: "POST", headers: { "content-type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ grant_type: "urn:ietf:params:oauth:grant-type:jwt-bearer", assertion }),
  });
  const j = await res.json();
  if (!j.access_token) throw new Error("fcm auth: " + JSON.stringify(j).slice(0, 200));
  cachedFcm = { token: j.access_token, at: now, project: sa.project_id };
  return cachedFcm;
}

Deno.serve(async () => {
  const sb = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!);
  const { data: rows, error } = await sb.from("push_outbox")
    .select("id,user_id,kind,title,body,url,tries").is("sent_at", null).lt("tries", 5).order("id").limit(200);
  if (error) return new Response(JSON.stringify({ error: error.message }), { status: 500 });
  if (!rows?.length) return new Response(JSON.stringify({ sent: 0 }));
  const users = [...new Set(rows.map((r) => r.user_id))];
  const { data: toks } = await sb.from("push_tokens").select("token,user_id,platform").in("user_id", users);
  const byUser = new Map<string, { token: string; platform: string }[]>();
  for (const t of toks ?? []) byUser.set(t.user_id, [...(byUser.get(t.user_id) ?? []), { token: t.token, platform: t.platform }]);
  const jwt = await apnsJwt();
  let fcm: { token: string; project: string } | null = null;
  try { fcm = await fcmAuth(); } catch (_) { fcm = null; }
  let sent = 0;
  for (const r of rows) {
    const tokens = byUser.get(r.user_id) ?? [];
    let ok = tokens.length === 0, lastErr = "";
    for (const t of tokens) {
      const tok = t.token;
      if (t.platform === "android") {
        if (!fcm) { lastErr = "FCM_SERVICE_ACCOUNT not set"; continue; }
        const res = await fetch(`https://fcm.googleapis.com/v1/projects/${fcm.project}/messages:send`, {
          method: "POST",
          headers: { authorization: `Bearer ${fcm.token}`, "content-type": "application/json" },
          body: JSON.stringify({ message: { token: tok, notification: { title: r.title, body: r.body },
            data: { url: r.url ?? "", kind: r.kind ?? "" }, android: { priority: "high" } } }),
        });
        if (res.ok) { ok = true; continue; }
        const why = await res.text();
        lastErr = `${res.status} ${why}`.slice(0, 300);
        if (res.status === 404 || /UNREGISTERED|INVALID_ARGUMENT/.test(why)) await sb.from("push_tokens").delete().eq("token", tok);
        continue;
      }
      const res = await fetch(`${HOST}/3/device/${tok}`, {
        method: "POST",
        headers: { authorization: `bearer ${jwt}`, "apns-topic": TOPIC, "apns-push-type": "alert", "apns-priority": "10" },
        body: JSON.stringify({ aps: { alert: { title: r.title, body: r.body }, sound: "default" }, url: r.url, kind: r.kind }),
      });
      if (res.ok) { ok = true; continue; }
      const why = await res.text();
      lastErr = `${res.status} ${why}`.slice(0, 300);
      if (res.status === 410 || /BadDeviceToken|Unregistered/.test(why)) await sb.from("push_tokens").delete().eq("token", tok);
    }
    if (ok) { await sb.from("push_outbox").update({ sent_at: new Date().toISOString() }).eq("id", r.id); sent++; }
    else await sb.from("push_outbox").update({ tries: r.tries + 1, last_error: lastErr }).eq("id", r.id);
  }
  return new Response(JSON.stringify({ sent }), { headers: { "content-type": "application/json" } });
});
