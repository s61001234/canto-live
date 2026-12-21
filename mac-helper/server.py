"""Canto Live helper: turns short recordings into text on this Mac.

Runs only on this computer (127.0.0.1). Tailscale Funnel gives the iPhone a private
https address that reaches it. Every request must carry the passcode in config.json.
Recordings are processed in memory and never saved.
"""
import hmac, io, json, os, sys, threading, time, traceback, wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

HOME = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HOME, "config.json")))
PORT = int(CFG.get("port", 8765))
ORIGINS = set(CFG.get("origins", ["https://s61001234.github.io"]))
FAKE = os.environ.get("CANTO_FAKE") == "1"
STATE = {"breeze": "not installed", "qwen": "not installed"}
MODELS, USE = {}, threading.Lock()   # one recording at a time keeps memory steady


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def pick_device():
    import torch
    return "mps" if torch.backends.mps.is_available() else "cpu"


def load_breeze(path):
    import torch
    from transformers import pipeline
    dev = pick_device()
    pipe = pipeline("automatic-speech-recognition", model=path, device=dev,
                    torch_dtype=torch.float16 if dev == "mps" else torch.float32)
    return lambda audio, ctx, lang: pipe(
        {"raw": audio, "sampling_rate": 16000},
        generate_kwargs={"language": "zh", "task": "transcribe"})["text"]


def load_qwen(path):
    import torch
    from qwen_asr import Qwen3ASRModel
    dev, last = pick_device(), None
    tries = [(dev, torch.bfloat16), (dev, torch.float16), ("cpu", torch.float32)] if dev == "mps" else [("cpu", torch.float32)]
    for d, t in tries:
        try:
            m = Qwen3ASRModel.from_pretrained(path, dtype=t, device_map=d, max_inference_batch_size=1, max_new_tokens=256)
            import numpy as np
            m.transcribe(audio=(np.zeros(16000, dtype="float32"), 16000))  # proves this setting works
            log("qwen runs on", d, t)
            def run(audio, ctx, lang, m=m):
                r = m.transcribe(audio=(audio, 16000), context=ctx or "",
                                 language="Cantonese" if lang == "c2m" else None)
                return r[0].text
            return run
        except Exception as e:
            last = e
            log("qwen could not run on", d, t, "-", e)
    raise last


def load_all():
    for name, loader in (("breeze", load_breeze), ("qwen", load_qwen)):
        path = os.path.join(HOME, "models", name)
        if FAKE:
            MODELS[name] = lambda a, c, l, n=name: (time.sleep(.2), f"{n}:{len(a)/16000:.1f}s")[1]
            STATE[name] = "ready"
            continue
        if not os.path.isdir(path):
            continue
        STATE[name] = "loading"
        try:
            t = time.time()
            MODELS[name] = loader(path)
            STATE[name] = "ready"
            log(name, "ready in", round(time.time() - t), "s")
        except Exception:
            STATE[name] = "failed"
            log(name, "failed to load\n" + traceback.format_exc())


def read_wav(data):
    import numpy as np
    w = wave.open(io.BytesIO(data))
    if w.getsampwidth() != 2 or w.getnchannels() != 1:
        raise ValueError("expected 16-bit mono WAV")
    a = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype("float32") / 32768
    sr = w.getframerate()
    if sr != 16000:  # simple resample; the app already sends 16 kHz
        n = int(len(a) * 16000 / sr)
        a = np.interp(np.linspace(0, len(a), n, endpoint=False), np.arange(len(a)), a).astype("float32")
    return a


class Handler(BaseHTTPRequestHandler):
    server_version = "CantoHelper"

    def log_message(self, *a):
        pass

    def cors(self):
        o = self.headers.get("Origin")
        if o in ORIGINS:
            self.send_header("Access-Control-Allow-Origin", o)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Headers", "x-canto-pass, content-type")
            self.send_header("Access-Control-Allow-Methods", "GET, POST")
            self.send_header("Access-Control-Max-Age", "600")

    def reply(self, code, obj):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def allowed(self):
        p = self.headers.get("x-canto-pass", "")
        if not hmac.compare_digest(p.encode(), CFG["passcode"].encode()):
            self.reply(403, {"error": "wrong passcode"})
            return False
        return True

    def do_OPTIONS(self):
        self.send_response(204)
        self.cors()
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/health":
            return self.reply(200, {"running": True})
        if path == "/check":
            if self.allowed():
                self.reply(200, {"ok": True, "models": STATE})
            return
        self.reply(404, {"error": "not found"})

    def do_POST(self):
        u = urlparse(self.path)
        if u.path != "/transcribe":
            return self.reply(404, {"error": "not found"})
        if not self.allowed():
            return
        q = parse_qs(u.query)
        name = q.get("model", ["breeze"])[0]
        lang = q.get("lang", ["t2m"])[0]
        n = int(self.headers.get("Content-Length") or 0)
        if not 44 < n <= 6_000_000:
            return self.reply(413, {"error": "recording too long or empty"})
        data = self.rfile.read(n)
        if name not in MODELS:
            return self.reply(503, {"error": f"{name} is {STATE.get(name, 'unknown')}"})
        try:
            audio = read_wav(data)
            ctx = self.headers.get("x-canto-words", "")
            ctx = bytes.fromhex(ctx).decode("utf-8", "ignore")[:1000] if ctx else ""
            t = time.time()
            with USE:
                text = MODELS[name](audio, ctx, lang)
            ms = int((time.time() - t) * 1000)
            log(name, lang, f"{len(audio)/16000:.1f}s audio in {ms} ms")
            self.reply(200, {"text": (text or "").strip(), "model": name, "ms": ms})
        except Exception as e:
            log("error:", traceback.format_exc())
            self.reply(500, {"error": str(e)[:200]})


if __name__ == "__main__":
    os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
    threading.Thread(target=load_all, daemon=True).start()
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    log("listening on 127.0.0.1:%d" % PORT)
    srv.serve_forever()
