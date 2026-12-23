// Passes sound from the Canto Live page to Qwen, adding the Qwen key on the way.
// /live goes to Qwen speech-to-text, /lt goes to Qwen LiveTranslate.
// Nothing is stored or logged: audio passes straight through and is never written anywhere.
const cors = (env) => ({
  "Access-Control-Allow-Origin": env.ALLOWED_ORIGIN,
  "Access-Control-Allow-Headers": "x-canto-pass",
  "Cache-Control": "no-store",
  Vary: "Origin",
});

async function same(a, b) {
  const h = (t) => crypto.subtle.digest("SHA-256", new TextEncoder().encode(t));
  const [x, y] = (await Promise.all([h(a), h(b)])).map((v) => new Uint8Array(v));
  let d = 0;
  for (let i = 0; i < x.length; i++) d |= x[i] ^ y[i];
  return d === 0;
}

const unhex = (h) =>
  new TextDecoder().decode(new Uint8Array((h.match(/../g) || []).map((x) => parseInt(x, 16))));

const qwen = (env, lt) =>
  fetch(lt ? env.QWEN_LT_URL : env.QWEN_URL, {
    headers: { Upgrade: "websocket", Authorization: `Bearer ${env.QWEN_API_KEY}`, "OpenAI-Beta": "realtime=v1" },
  });

export default {
  async fetch(req, env) {
    const url = new URL(req.url), path = url.pathname;
    const say = (status, text) => new Response(text, { status, headers: cors(env) });
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors(env) });
    if (path !== "/check" && path !== "/live" && path !== "/lt") return say(200, "Canto Live relay is running.");
    if (!env.QWEN_API_KEY || !env.PASSCODE || env.PASSCODE.length < 8) return say(500, "Set QWEN_API_KEY and a PASSCODE of 8 or more characters.");
    if (req.headers.get("Origin") !== env.ALLOWED_ORIGIN) return say(403, "Not allowed.");

    if (path === "/check") {
      if (!(await same(req.headers.get("x-canto-pass") || "", env.PASSCODE))) return say(403, "Wrong passcode.");
      const up = await qwen(env, url.searchParams.get("m") === "lt").catch(() => null);
      if (!up?.webSocket) return say(502, "Qwen refused the connection.");
      up.webSocket.accept();
      up.webSocket.close(1000);
      return say(200, "ok");
    }

    if (req.headers.get("Upgrade") !== "websocket") return say(426, "Expected a live connection.");
    const offered = (req.headers.get("Sec-WebSocket-Protocol") || "").split(",").map((x) => x.trim());
    const pass = offered.find((x) => /^p([0-9a-f]{2})+$/.test(x));
    if (!pass || !(await same(unhex(pass.slice(1)), env.PASSCODE))) return say(403, "Wrong passcode.");
    const up = await qwen(env, path === "/lt").catch(() => null);
    if (!up?.webSocket) return say(502, "Qwen refused the connection.");
    // Hand the open connection straight to the phone.
    return new Response(null, { status: 101, webSocket: up.webSocket, headers: { "Sec-WebSocket-Protocol": "canto" } });
  },
};
