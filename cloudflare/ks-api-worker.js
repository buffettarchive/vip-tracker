/**
 * ks-api: koreanstocks login (Google) and Elite subscription (Paddle Billing)
 *
 * Bindings (Cloudflare dashboard > Workers > ks-api > Settings)
 *   KV namespace  USERS          users, keyed u:<google sub>; e:<email> -> sub; p:<email> subscriptions paid before signing in
 *   KV namespace  PREMIUM        paid content, keyed note:<ticker>
 *   Variable      GOOGLE_CLIENT_ID      xxxx.apps.googleusercontent.com
 *   Variable      SITE                  https://koreanstocks.net
 *   Variable      PADDLE_ENV            live or sandbox
 *   Secret        SESSION_SECRET        long random string (signs login tokens)
 *   Secret        PADDLE_API_KEY        Paddle > Developer tools > Authentication
 *   Secret        PADDLE_WEBHOOK_SECRET Paddle > Developer tools > Notifications > the destination's secret key
 *
 * Routes
 *   POST /auth/google      {credential}        -> {token, user}
 *   GET  /me               Bearer token        -> {user}
 *   POST /billing/portal   Bearer token        -> {url}  Paddle customer portal (cancel, change card, invoices)
 *   POST /paddle/webhook   Paddle notification -> updates the user's plan
 *   GET  /premium/note/:t  Bearer token, Elite -> {note}
 */
const enc = new TextEncoder();
const b64u = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const b64uStr = (s) => b64u(enc.encode(s));
const unb64u = (s) => decodeURIComponent(escape(atob(s.replace(/-/g, "+").replace(/_/g, "/"))));

async function hmac(secret, msg) {
  const key = await crypto.subtle.importKey("raw", enc.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return crypto.subtle.sign("HMAC", key, enc.encode(msg));
}
const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
function safeEq(a, b) { if (a.length !== b.length) return false; let r = 0; for (let i = 0; i < a.length; i++) r |= a.charCodeAt(i) ^ b.charCodeAt(i); return r === 0; }

function cors(env, res) {
  const h = new Headers(res.headers);
  h.set("Access-Control-Allow-Origin", env.SITE || "https://koreanstocks.net");
  h.set("Access-Control-Allow-Headers", "Authorization, Content-Type");
  h.set("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
  h.set("Vary", "Origin");
  return new Response(res.body, { status: res.status, headers: h });
}
const json = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { "Content-Type": "application/json" } });

async function makeToken(env, sub) {
  const body = b64uStr(JSON.stringify({ sub, exp: Math.floor(Date.now() / 1000) + 60 * 60 * 24 * 180 }));
  return body + "." + b64u(await hmac(env.SESSION_SECRET, body));
}
async function readToken(env, req) {
  const m = (req.headers.get("Authorization") || "").match(/^Bearer (.+)$/);
  if (!m) return null;
  const [body, sig] = m[1].split(".");
  if (!body || !sig || !safeEq(sig, b64u(await hmac(env.SESSION_SECRET, body)))) return null;
  const p = JSON.parse(unb64u(body));
  return p.exp > Date.now() / 1000 ? p.sub : null;
}
function isElite(u) {
  if (!u || !u.sub_status) return false;
  if (u.sub_status === "active" || u.sub_status === "trialing" || u.sub_status === "past_due") return true;
  return u.sub_status === "canceled" && u.paid_until && Date.parse(u.paid_until) > Date.now();
}
const pub = (u) => ({ sub: u.sub, email: u.email, name: u.name, picture: u.picture, plan: isElite(u) ? "elite" : "free", sub_status: u.sub_status || null, paid_until: u.paid_until || null, since: u.created });

async function googleLogin(env, req) {
  const { credential } = await req.json().catch(() => ({}));
  if (!credential) return json({ error: "missing credential" }, 400);
  // Google checks the signature and expiry; we check the audience and the verified email
  const r = await fetch("https://oauth2.googleapis.com/tokeninfo?id_token=" + encodeURIComponent(credential));
  if (!r.ok) return json({ error: "invalid Google token" }, 401);
  const t = await r.json();
  if (t.aud !== env.GOOGLE_CLIENT_ID || !(t.email_verified === true || t.email_verified === "true")) return json({ error: "token not for this site" }, 401);
  const key = "u:" + t.sub;
  const u = (await env.USERS.get(key, "json")) || { sub: t.sub, created: new Date().toISOString() };
  Object.assign(u, { email: t.email, name: t.name || "", picture: t.picture || "", last: new Date().toISOString() });
  const pk = "p:" + t.email.toLowerCase(), pend = await env.USERS.get(pk, "json");
  if (pend && (!u.updated || !pend.updated || pend.updated >= u.updated)) { Object.assign(u, pend); await env.USERS.delete(pk); }
  await env.USERS.put(key, JSON.stringify(u));
  await env.USERS.put("e:" + t.email.toLowerCase(), t.sub);
  return json({ token: await makeToken(env, t.sub), user: pub(u) });
}

async function paddleWebhook(env, req) {
  const raw = await req.text();
  const sig = req.headers.get("Paddle-Signature") || "";
  const parts = Object.fromEntries(sig.split(";").map((x) => x.split("=")));
  if (!parts.ts || !parts.h1) return json({ error: "no signature" }, 401);
  if (Math.abs(Date.now() / 1000 - Number(parts.ts)) > 300) return json({ error: "stale" }, 401);
  const want = hex(await hmac(env.PADDLE_WEBHOOK_SECRET, parts.ts + ":" + raw));
  if (!safeEq(want, parts.h1)) return json({ error: "bad signature" }, 401);
  const ev = JSON.parse(raw), d = ev.data || {};
  if (!String(ev.event_type || "").startsWith("subscription.")) return json({ ok: true, ignored: ev.event_type });
  // the checkout passes customData {uid}; fall back to the customer's email
  let sub = d.custom_data && d.custom_data.uid, email = null;
  if (!sub && d.customer_id) {
    const c = await fetch(paddleBase(env) + "/customers/" + d.customer_id, { headers: { Authorization: "Bearer " + env.PADDLE_API_KEY } }).then((r) => r.json()).catch(() => null);
    email = c && c.data && c.data.email;
    if (email) sub = await env.USERS.get("e:" + email.toLowerCase());
  }
  const plan = (u0) => ({
    sub_status: d.status, sub_id: d.id, customer_id: d.customer_id,
    paid_until: (d.current_billing_period && d.current_billing_period.ends_at) || (d.scheduled_change && d.scheduled_change.effective_at) || (u0 && u0.paid_until) || null,
    price_id: d.items && d.items[0] && d.items[0].price && d.items[0].price.id, updated: ev.occurred_at,
  });
  if (!sub) {
    // guest checkout (paid before signing in): keep the subscription under the email; Google sign in with that email attaches it
    if (!email) return json({ ok: true, unmatched: d.id });
    const pk = "p:" + email.toLowerCase(), p0 = await env.USERS.get(pk, "json");
    await env.USERS.put(pk, JSON.stringify(Object.assign(p0 || {}, plan(p0))));
    return json({ ok: true, pending: d.id });
  }
  const key = "u:" + sub, u = (await env.USERS.get(key, "json")) || { sub, created: new Date().toISOString() };
  Object.assign(u, plan(u));
  await env.USERS.put(key, JSON.stringify(u));
  return json({ ok: true });
}
const paddleBase = (env) => (env.PADDLE_ENV === "sandbox" ? "https://sandbox-api.paddle.com" : "https://api.paddle.com");

async function portal(env, sub) {
  const u = await env.USERS.get("u:" + sub, "json");
  if (!u || !u.customer_id) return json({ error: "no subscription yet" }, 404);
  const r = await fetch(paddleBase(env) + "/customers/" + u.customer_id + "/portal-sessions", {
    method: "POST", headers: { Authorization: "Bearer " + env.PADDLE_API_KEY, "Content-Type": "application/json" },
    body: JSON.stringify(u.sub_id ? { subscription_ids: [u.sub_id] } : {}),
  });
  const j = await r.json().catch(() => ({}));
  const url = j.data && j.data.urls && j.data.urls.general && j.data.urls.general.overview;
  return url ? json({ url }) : json({ error: "portal unavailable" }, 502);
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (req.method === "OPTIONS") return cors(env, new Response(null, { status: 204 }));
    try {
      if (url.pathname === "/paddle/webhook" && req.method === "POST") return await paddleWebhook(env, req);
      let res;
      if (url.pathname === "/auth/google" && req.method === "POST") res = await googleLogin(env, req);
      else {
        const sub = await readToken(env, req);
        if (!sub) res = json({ error: "login required" }, 401);
        else {
          const u = await env.USERS.get("u:" + sub, "json");
          if (url.pathname === "/me") res = u ? json({ user: pub(u) }) : json({ error: "unknown user" }, 401);
          else if (url.pathname === "/billing/portal" && req.method === "POST") res = await portal(env, sub);
          else if (url.pathname.startsWith("/premium/note/")) {
            if (!isElite(u)) res = json({ error: "elite required" }, 403);
            else res = json({ note: await env.PREMIUM.get("note:" + url.pathname.split("/").pop(), "json") });
          } else res = json({ error: "not found" }, 404);
        }
      }
      return cors(env, res);
    } catch (e) {
      return cors(env, json({ error: "server error" }, 500));
    }
  },
};
