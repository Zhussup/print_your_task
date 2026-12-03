#!/usr/bin/env python3
"""hanyu — print-your-own textbook worksheets (汉语 / English / Math / Technical).

Workflow:
  python hanyu.py sample            # offline demo PDFs, no API key needed
  python hanyu.py list              # subjects and sheet kinds
  python hanyu.py bank build [120]  # fill the cached HSK5 vocab bank
  python hanyu.py make chinese reading
  python hanyu.py week              # Mon–Fri plan + 15 sheets
Requires OLLAMA_API_KEY (https://ollama.com/settings/keys) for everything except `sample`.
"""
import os
import sys

# Re-exec under the project venv if the current interpreter isn't the venv one
# (venv symlinked to system python, so compare sys.prefix, not realpath),
# letting `python3 hanyu.py …` work without ever activating anything.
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
import datetime
import tomllib

import ollamaio
import render
import samples
import sheets

ROOT = os.path.dirname(os.path.abspath(__file__))
DEFAULT_WEEK = {
    "chinese": ["reading", "vocab-test", "handwriting", "grammar", "dictation"],
    "english": ["reading", "vocab-upgrade", "writing-task2", "error-hunt", "speaking-card"],
    "math": ["lesson", "drill", "lesson", "drill", "lesson"],
}
SUBJ_LABEL = {"chinese": "汉语", "english": "English", "math": "数学", "technical": "Technical"}
BANK_KINDS = {"chinese": {"handwriting", "vocab-test", "dictation"}}


def load_cfg():
    with open(os.path.join(ROOT, "config.toml"), "rb") as f:
        raw = tomllib.load(f)
    base = (raw.get("api") or {}).get("base") or "https://ollama.com/api"
    gloss = (raw.get("gloss") or {}).get("language") or "english"
    configured = (raw.get("api") or {}).get("model") or ""
    return raw, base, gloss, configured


def pick_model(base, configured, override, save=True):
    if override:
        return override
    if configured:
        return configured
    p = os.path.join(ROOT, "cache", "model.txt")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            m = f.read().strip()
        if m:
            print(f"· model: {m} (cached in cache/model.txt — delete to re-pick)")
            return m
    names = []
    try:
        names = ollamaio.list_models(base)
        print("· ollama.com models: " + ", ".join(names[:14]) + (" …" if len(names) > 14 else ""))
    except Exception as e:
        print(f"· could not list models ({e}) — falling back to deepseek-v4-pro, override with --model")
    # Prefer models from Chinese-native labs (better 汉语 prose + math), then gemma.
    for pref in ("deepseek-v4-pro", "deepseek", "glm-5", "kimi-k3", "qwen", "gemma"):
        m = next((x for x in names if x.lower().startswith(pref) or pref in x.lower()), None)
        if m:
            break
    else:
        m = names[0] if names else "deepseek-v4-pro"
    if save and names:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(m)
        print(f"· model: {m}")
    else:
        print(f"· model for this run: {m} (not cached — no verified model list)")
    return m


# ------------------------------------------------------------- commands

def do_list(_a):
    import bank
    raw, _base, gloss, _m = load_cfg()
    print(f"config: glosses in {gloss}; week rotations in config.toml\n")
    for subject, specs in sheets.SPECS.items():
        note = f"   (vocab bank: {len(bank.load(subject))} words in cache)" if subject == "chinese" else ""
        print(f"  {SUBJ_LABEL[subject]} ({subject}){note}")
        for sp in specs:
            print(f"    · {sp.kind:<14} {sp.zh} — {sp.en}")
    print("\nusage: python hanyu.py make chinese reading")


def do_models(_a):
    _raw, base, _g, _m = load_cfg()
    for name in ollamaio.list_models(base):
        print(name)


def do_sample(_a):
    print("· rendering offline samples (no API key needed)…")
    samples.run()


def do_bank(a):
    import bank
    raw, base, gloss, configured = load_cfg()
    op, size = "build", 120
    toks = list(a.args or [])
    for t in toks:
        if t.isdigit():
            size = int(t)
        elif t.lower() in ("build", "fill", "extend"):
            op = t.lower()
    model = pick_model(base, configured, None)
    print(f"· building cached HSK5 vocab bank (+{size} target, glosses in {gloss})…")
    bank.build("chinese", size, gloss, model, base)
    print("· done. handwriting / vocab-test / dictation now draw from it.")


def do_make(a):
    import bank
    raw, base, gloss, configured = load_cfg()
    sp = sheets.spec(a.subject, a.kind)
    model = pick_model(base, configured, a.model)
    sheets.configure({"base": base, "gloss": gloss, "model": model})
    if a.subject in BANK_KINDS and a.kind in BANK_KINDS[a.subject]:
        bank.ensure(a.subject, 40, gloss, model, base)
    sheets.run(a.subject, a.kind, a.n or sp.default_n, a.out)
    print("· print it: worksheets are meant for paper and pen.")


def do_week(a):
    raw, base, gloss, configured = load_cfg()
    rot = raw.get("week") or DEFAULT_WEEK
    days = ["周一 MON", "周二 TUE", "周三 WED", "周四 THU", "周五 FRI"]
    out = os.path.join(ROOT, "worksheets", f"week-{datetime.date.today().isoformat()}")
    os.makedirs(out, exist_ok=True)
    kinds_by = {s: [ (rot.get(s) or DEFAULT_WEEK[s])[i % len(rot.get(s) or DEFAULT_WEEK[s])]
                     for i in range(5) ]
                for s in ("chinese", "english", "math")}
    # ---- the plan page
    head = "<tr><th style='text-align:left'></th>" + "".join(f"<th>{d}</th>" for d in days) + "</tr>"
    rows = ""
    for subject in ("chinese", "english", "math"):
        rows += (f"<tr><td class='w'><b>{SUBJ_LABEL[subject]}</b></td>"
                 + "".join(f"<td><span class='cbox'></span>{k}</td>" for k in kinds_by[subject])
                 + "</tr>")
    body = (render.sec("本周计划", "one sheet per subject per day — tick the box when done")
            + f"<table class='gl'>{head}{rows}</table>"
            + "<div class='small' style='margin-top:4mm'>参考答案都在同类命名的 <b>_KEY</b> 文件里 — "
              "做完再看。Everything below is in this folder; answer keys are the *_KEY.pdf files. "
              "打印顺序：周一 → 周五，做完装订起来。</div>")
    for p in render.write_docs(render.make_docs("chinese", "本周计划", "Weekly plan", body, None),
                               os.path.join(out, "00_plan")):
        print("  ✓ " + os.path.relpath(p, ROOT))
    if a.plan_only:
        print("· plan-only: the 15 sheets generate with `python hanyu.py week` once your key is set.")
        return
    model = pick_model(base, configured, a.model)
    sheets.configure({"base": base, "gloss": gloss, "model": model})
    import bank
    # ---- the sheets, day by day
    if any(s in BANK_KINDS and any(k in BANK_KINDS[s] for k in v) for s, v in (("chinese", kinds_by["chinese"]),)):
        bank.ensure("chinese", 40, gloss, model, base)
    for di, day in enumerate(days):
        for subject in ("chinese", "english", "math"):
            kind = kinds_by[subject][di]
            sp = sheets.spec(subject, kind)
            print(f"\n[{day}] {subject}/{kind}")
            sheets.run(subject, kind, sp.default_n, out_dir=out)
    print(f"\n· week ready in {os.path.relpath(out, ROOT)} — print the whole folder, staple per day.")


# ------------------------------------------------------------- parser

def main():
    ollamaio.load_dotenv(os.path.join(ROOT, ".env"))
    p = argparse.ArgumentParser(prog="hanyu", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="show subjects and sheet kinds")
    sub.add_parser("models", help="list cloud models available to your key")
    sub.add_parser("sample", help="render offline demo PDFs (no key needed)")
    b = sub.add_parser("bank", help="build the cached HSK5 vocab bank",
                       epilog="accepts `bank build 120`, `bank 120` or plain `bank`")
    b.add_argument("args", nargs="*", type=str, default=[])
    mk = sub.add_parser("make", help="generate one sheet kind")
    mk.add_argument("subject", choices=list(sheets.SPECS))
    mk.add_argument("kind")
    mk.add_argument("--n", type=int, default=None, help="item count override")
    mk.add_argument("--model", default=None)
    mk.add_argument("--out", default=None, help="output directory")
    wk = sub.add_parser("week", help="Mon–Fri plan + one sheet per subject per day")
    wk.add_argument("--model", default=None)
    wk.add_argument("--out", default=None)
    wk.add_argument("--plan-only", action="store_true",
                    help="render only the plan page — no API key needed")

    a = p.parse_args()
    fn = {"list": do_list, "models": do_models, "sample": do_sample,
          "bank": do_bank, "make": do_make, "week": do_week}
    try:
        fn[a.cmd](a)
    except ollamaio.LlmError as e:
        print(f"\n✗ {e}")
        print("· remember: only `sample` works without OLLAMA_API_KEY.")
        raise SystemExit(1)
    except KeyboardInterrupt:
        raise SystemExit(130)


if __name__ == "__main__":
    main()
