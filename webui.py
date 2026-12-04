#!/usr/bin/env python3
"""hanyu web UI — pick subject / sheet kind / topics in the browser, get print-ready PDFs.

    python3 webui.py                  # → http://127.0.0.1:8080
    python3 webui.py --port 9000
    python3 webui.py --host 0.0.0.0   # reachable from the phone on the same Wi-Fi

Stdlib only (no Flask): generation runs through the exact CLI pipeline
(prompts → ollamaio → validate → sheets → render), one job at a time, with
each job's console log streamed into its card. Topics come from the built-in
pools or any custom phrase; empty = random, exactly like the CLI.
"""
import os
import sys

# venv hand-off, same trick as hanyu.py (venv python is symlinked to the system
# python, so compare sys.prefix, not realpath)
_SELF = os.path.abspath(__file__)
_ROOT = os.path.dirname(_SELF)
_VENV = os.path.join(_ROOT, ".venv")
_VPY = os.path.join(_VENV, "bin", "python")
if os.path.exists(_VPY) and os.path.realpath(sys.prefix) != os.path.realpath(_VENV):
    try:
        import weasyprint  # noqa: F401
    except ImportError:
        os.execv(_VPY, [_VPY, _SELF, *sys.argv[1:]])

import argparse
import json
import queue
import re
import threading
import time
import urllib.parse
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import bank
import hanyu
import ollamaio
import render
import sheets

ROOT = os.path.dirname(os.path.abspath(__file__))
WS_ROOT = os.path.join(ROOT, "worksheets")
PAGE = os.path.join(ROOT, "webui.html")
MAX_TOPICS = 10
MAX_JOBS_KEPT = 40

JOBS = {}    # id → job dict (only the worker mutates; api threads read — GIL-safe)
ORDER = []   # job ids, oldest first
QUEUE = queue.Queue()
ENQUEUE_LOCK = threading.Lock()

_model_cache = {"names": [], "at": 0.0}


# ------------------------------------------------------------------ job plumbing

class JobLog:
    """stdout capture: complete lines go into job['log'], everything also to stderr."""

    def __init__(self, job, real):
        self._job, self._real, self._tail = job, real, ""

    def write(self, s):
        self._tail += s
        while "\n" in self._tail:
            line, self._tail = self._tail.split("\n", 1)
            self._job["log"].append(line)
        self._real.write(s)

    def flush(self):
        self._real.flush()


def _snapshot(job):
    return {"id": job["id"], "label": job["label"], "status": job["status"],
            "log": job["log"][-120:], "files": list(job["files"]),
            "error": job["error"], "accent": job["accent"], "t": job.get("t"),
            "topic": job.get("topic")}


def _prune_jobs():
    while len(ORDER) > MAX_JOBS_KEPT:
        JOBS.pop(ORDER.pop(0), None)


def _enqueue(job):
    with ENQUEUE_LOCK:
        JOBS[job["id"]] = job
        ORDER.append(job["id"])
        _prune_jobs()
    QUEUE.put(job["id"])
    return _snapshot(job)


def _generate_sheet(job):
    raw, base, gloss, configured = hanyu.load_cfg()
    model = hanyu.pick_model(base, configured, job.get("model"), save=True)
    sheets.configure({"base": base, "gloss": gloss, "model": model})
    if job["subject"] in hanyu.BANK_KINDS and job["kind"] in hanyu.BANK_KINDS[job["subject"]]:
        bank.ensure("chinese", 40, gloss, model, base)
    paths = sheets.run(job["subject"], job["kind"], job["n"], topic=job.get("topic"))
    job["files"] = [os.path.relpath(p, WS_ROOT) for p in paths]
    job["status"] = "done"


def _worker():
    while True:
        job_id = QUEUE.get()
        QUEUE.task_done()
        job = JOBS.get(job_id)
        if job is None or job["status"] != "queued":
            continue
        job["status"] = "running"
        tee = JobLog(job, sys.__stderr__)
        old = sys.stdout
        sys.stdout = tee
        try:
            if job["type"] == "bank":
                raw, base, gloss, configured = hanyu.load_cfg()
                model = hanyu.pick_model(base, configured, job.get("model"), save=True)
                print(f"→ bank: building the HSK5 vocab bank (+{job['n']} target, glosses in {gloss})…")
                bank.build("chinese", job["n"], gloss, model, base)
                job["status"] = "done"
            else:
                _generate_sheet(job)
        except Exception as e:  # noqa: BLE001 — one bad job must not kill the worker
            job["status"] = "error"
            job["error"] = str(e) or type(e).__name__
        finally:
            if tee._tail:
                job["log"].append(tee._tail)
            sys.stdout = old


# ------------------------------------------------------------------ meta helpers

def model_names(base):
    """Cloud model names, cached 10 min; [] when there is no working key."""
    if time.time() - _model_cache["at"] > 600:
        names = []
        if os.environ.get("OLLAMA_API_KEY", "").strip():
            try:
                names = ollamaio.list_models(base)
            except Exception:
                names = _model_cache["names"] or []
        _model_cache.update(names=names, at=time.time())
    return _model_cache["names"]


def default_model():
    _raw, _base, _gloss, configured = hanyu.load_cfg()
    if configured:
        return configured
    p = os.path.join(ROOT, "cache", "model.txt")
    try:
        with open(p, encoding="utf-8") as f:
            m = f.read().strip()
        if m:
            return m
    except OSError:
        pass
    return "auto (при запуске)"


def recent_pdfs(limit=60):
    out = []
    if os.path.isdir(WS_ROOT):
        for dirpath, _dirs, files in os.walk(WS_ROOT):
            for fn in files:
                if fn.lower().endswith(".pdf"):
                    p = os.path.join(dirpath, fn)
                    out.append({"path": os.path.relpath(p, WS_ROOT),
                                "size": os.path.getsize(p),
                                "mtime": int(os.path.getmtime(p))})
    out.sort(key=lambda d: -d["mtime"])
    return out[:limit]


def build_meta():
    _raw, base, gloss, _configured = hanyu.load_cfg()
    subjects = []
    for subject, specs in sheets.SPECS.items():
        subjects.append({
            "subject": subject,
            "label": hanyu.SUBJ_LABEL[subject],
            "accent": render.ACCENTS[subject],
            "kinds": [{"kind": sp.kind, "zh": sp.zh, "en": sp.en,
                       "default_n": sp.default_n, "topics": sp.topics,
                       "n_hints": sp.n_hints} for sp in specs],
        })
    return {"has_key": bool(os.environ.get("OLLAMA_API_KEY", "").strip()),
            "model": default_model(), "models": model_names(base), "gloss": gloss,
            "bank": len(bank.load("chinese")),
            "subjects": subjects, "recent": recent_pdfs()}


def _set_gloss(value):
    path = os.path.join(ROOT, "config.toml")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    i = text.find("[gloss]")
    if i < 0:
        raise ValueError("config.toml has no [gloss] section")
    j = text.find("\n[", i + 1)
    section = text[i:j if j >= 0 else None]
    new_section, n = re.subn(r'language\s*=\s*"[^"]*"', f'language = "{value}"', section, count=1)
    if n != 1:
        raise ValueError("config.toml [gloss] language= line not found")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text[:i] + new_section + (text[j:] if j >= 0 else ""))


# ------------------------------------------------------------------ HTTP

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "hanyu/1.0"
    sys_version = ""

    def log_message(self, *_a):  # request noise is off; job logs go to job cards
        pass

    # ---- helpers

    def _send(self, body, code=200, ctype="application/json; charset=utf-8", extra=None):
        data = json.dumps(body, ensure_ascii=False).encode("utf-8") if not isinstance(body, bytes) else body
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)
        except BrokenPipeError:
            pass

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 1_000_000:
            raise ValueError("request body too large")
        raw = self.rfile.read(n) if n else b""
        return json.loads(raw.decode("utf-8")) if raw else {}

    # ---- GET

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        try:
            if u.path in ("/", "/index.html"):
                self._send(_page(), ctype="text/html; charset=utf-8")
            elif u.path == "/api/meta":
                self._send(build_meta())
            elif u.path == "/api/jobs":
                with ENQUEUE_LOCK:
                    ids = list(reversed(ORDER))
                self._send({"jobs": [_snapshot(JOBS[i]) for i in ids if i in JOBS]})
            elif u.path == "/api/file":
                self._file(u)
            else:
                self._send({"error": "not found"}, code=404)
        except BrokenPipeError:
            pass

    def _file(self, u):
        q = urllib.parse.parse_qs(u.query)
        rel = (q.get("path") or [""])[0].strip().strip("/")
        if not rel.endswith(".pdf") or not rel:
            return self._send({"error": "only .pdf files are served"}, code=403)
        allowed = os.path.realpath(WS_ROOT)
        full = os.path.realpath(os.path.join(WS_ROOT, rel))
        if not (full == allowed or full.startswith(allowed + os.sep)) or not os.path.isfile(full):
            return self._send({"error": "no such worksheet"}, code=404)
        dl = (q.get("dl") or ["0"])[0] == "1"
        try:
            with open(full, "rb") as f:
                self.send_response(200)
                self.send_header("Content-Type", "application/pdf")
                self.send_header("Content-Length", str(os.path.getsize(full)))
                self.send_header(
                    "Content-Disposition",
                    ("attachment" if dl else "inline") + f'; filename="{os.path.basename(full)}"')
                self.end_headers()
                while chunk := f.read(65536):
                    self.wfile.write(chunk)
        except BrokenPipeError:
            pass

    # ---- POST

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        try:
            data = self._body()
        except Exception:
            return self._send({"error": "bad JSON body"}, code=400)
        try:
            if u.path == "/api/generate":
                return self._generate(data)
            if u.path == "/api/bank":
                return self._bank(data)
            if u.path == "/api/config":
                return self._config(data)
            return self._send({"error": "not found"}, code=404)
        except (ValueError, TypeError) as e:
            self._send({"error": str(e)}, code=400)

    def _generate(self, data):
        subject = str(data.get("subject") or "")
        kind = str(data.get("kind") or "")
        if subject not in sheets.SPECS or not any(sp.kind == kind for sp in sheets.SPECS[subject]):
            raise ValueError(f"unknown sheet: {subject}/{kind}")
        sp = sheets.spec(subject, kind)
        n = sp.default_n
        if sp.n_hints:
            try:
                n = int(data.get("n") or sp.default_n)
                n = min(max(n, int(sp.n_hints[1])), int(sp.n_hints[2]))
            except (TypeError, ValueError):
                n = sp.default_n
        model = data.get("model") or None
        if model is not None:
            model = str(model).strip()[:80] or None
        topics = data.get("topics") or []
        if not isinstance(topics, list):
            raise ValueError("topics must be a list of strings")
        clean, seen = [], set()
        for t in topics:
            t = str(t).strip()[:300]
            if t and t not in seen:
                seen.add(t)
                clean.append(t)
        topics = clean
        if len(topics) > MAX_TOPICS:
            raise ValueError(f"max {MAX_TOPICS} topics per run")
        if not topics:
            topics = [None]
        accent = render.ACCENTS[subject]
        created = []
        for topic in topics:
            label = f"{hanyu.SUBJ_LABEL[subject]} · {sp.zh}" + (f" — {topic}" if topic else " (случайная тема)")
            job = {"id": uuid.uuid4().hex[:8], "type": "sheet", "subject": subject,
                   "kind": kind, "n": n, "model": model, "topic": topic,
                   "status": "queued", "log": [], "files": [], "error": None,
                   "label": label, "accent": accent, "t": time.time()}
            created.append(_enqueue(job))
        self._send({"jobs": created})

    def _bank(self, data):
        try:
            target = min(max(int(data.get("target") or 120), 20), 150)
        except (TypeError, ValueError):
            target = 120
        model = data.get("model") or None
        if model is not None:
            model = str(model).strip()[:80] or None
        job = {"id": uuid.uuid4().hex[:8], "type": "bank", "subject": "chinese",
               "kind": "bank", "n": target, "model": model, "topic": None,
               "status": "queued", "log": [], "files": [], "error": None,
               "label": f"Банк слов HSK5 (+{target})",
               "accent": render.ACCENTS["chinese"], "t": time.time()}
        self._send({"jobs": [_enqueue(job)]})

    def _config(self, data):
        gloss = data.get("gloss")
        if gloss not in ("english", "russian"):
            raise ValueError('gloss must be "english" or "russian"')
        _set_gloss(gloss)
        self._send({"ok": True, "gloss": gloss})


def _page():
    with open(PAGE, "rb") as f:
        return f.read()


def main():
    ollamaio.load_dotenv(os.path.join(ROOT, ".env"))
    ap = argparse.ArgumentParser(prog="hanyu web", description="hanyu web UI")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8080)
    a = ap.parse_args()

    os.makedirs(WS_ROOT, exist_ok=True)
    threading.Thread(target=_worker, daemon=True).start()
    # prime the model list in the background so the first page load is fast
    threading.Thread(
        target=lambda: model_names(hanyu.load_cfg()[1]), daemon=True).start()

    try:
        httpd = ThreadingHTTPServer((a.host, a.port), Handler)
    except OSError as e:
        print(f"✗ cannot bind {a.host}:{a.port} — {e}")
        raise SystemExit(1)
    httpd.daemon_threads = True
    print(f"· hanyu web UI →  http://{a.host}:{a.port}   (Ctrl-C to stop)")
    if a.host not in ("127.0.0.1", "localhost"):
        if os.environ.get("OLLAMA_API_KEY", "").strip():
            print("· note: anyone on this network can spend your ollama credits now.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n· bye")
        raise SystemExit(0)


if __name__ == "__main__":
    main()
