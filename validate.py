"""JSON extraction + per-kind validators.

Ollama Cloud has no structured outputs, so every sheet's JSON is validated here;
on problems we send the model a repair request (see sheets.py).
"""
import json
import re

ALLOWED_TAGS = ("sup", "sub", "b", "i")


class ValidationError(ValueError):
    def __init__(self, problems):
        self.problems = [str(p) for p in problems]
        super().__init__("; ".join(self.problems) or "invalid data")


def extract_json(text):
    """Parse a JSON object/array out of a model reply, tolerating fences/chat."""
    t = text.strip()
    t = re.sub(r"^```[a-zA-Z0-9]*\s*", "", t)
    t = re.sub(r"\s*```$", "", t)
    try:
        return json.loads(t)
    except Exception:
        pass
    dec = json.JSONDecoder()
    for opener in ("{", "["):
        i = t.find(opener)
        if i == -1:
            continue
        try:
            obj, _ = dec.raw_decode(t, idx=i)
            return obj
        except ValueError:
            continue
    raise ValidationError(
        [f"could not find JSON in the reply (starts with: {t[:120]!r})"])


def _str(d, key, where):
    v = d.get(key, "")
    if not isinstance(v, str) or not v.strip():
        raise ValidationError([f"{where}.{key} missing or not a string"])
    return v.strip()

def _ints(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return int(v)

def _list(d, key, where, n=None):
    v = d.get(key)
    if not isinstance(v, list):
        raise ValidationError([f"{where}.{key} must be a list"])
    if n is not None and len(v) < n:
        raise ValidationError([f"{where}.{key} must have {n} entries, got {len(v)}"])
    return v


def _cjk_count(s):
    return len(re.findall(r"[㐀-鿿]", s or ""))


def _word_count(s):
    return len(re.findall(r"[A-Za-z0-9'-]+", s or ""))


def _norm_answer(a, options, where):
    """Accept 'B'/'b'/1/full-option-text -> uppercase letter."""
    opts = [str(o).strip() for o in options]
    a = str(a).strip()
    if re.fullmatch(r"[A-Da-d]", a):
        return a.upper()
    i = _ints(a)
    if i is not None and 1 <= i <= len(opts):
        return "ABCD"[i - 1]
    for k, o in enumerate(opts):
        if o == a:
            return "ABCD"[k]
    raise ValidationError([f"{where}: answer {a!r} does not match an option"])


def _norm_options(opts, where):
    if not isinstance(opts, list) or len(opts) != 4 or any(
            not isinstance(o, str) or not o.strip() for o in opts):
        raise ValidationError([f"{where}.options must be 4 non-empty strings"])
    out = []
    for o in opts:
        o = re.sub(r"^\s*[A-Da-d][.、．:：]\s*", "", o.strip())  # model sometimes pre-letters
        out.append(o)
    return out


# ---------------------------------------------------------------- subject kinds

def zh_reading(data):
    p = ["zh_reading"]
    passage = _str(data, "passage", "root")
    if not 280 <= _cjk_count(passage) <= 640:
        p.append(f"passage has {_cjk_count(passage)} Chinese chars, want 280–640")
    g = _list(data, "glosses", "root")
    gl = []
    for it in g[:10]:
        w = _str(it, "word", "gloss")
        gl.append({"word": w,
                   "pinyin": _str(it, "pinyin", "gloss"),
                   "meaning": _str(it, "meaning", "gloss")})
    if len(gl) < 5:
        p.append(f"glosses: want 5–9, got {len(gl)}")
    qs = _list(data, "questions", "root")
    mc, opens = [], _list(data, "opens", "root") or []
    for iq, q in enumerate(_list(data, "questions", "root")):
        where = f"q{iq + 1}"
        opts = _norm_options(q.get("options"), where)
        mc.append({"q": _str(q, "q", where), "options": opts,
                   "answer": _norm_answer(q.get("answer"), opts, where),
                   "why": _str(q, "why", where)})
    if len(mc) < 4:
        p.append(f"questions: want 5, got {len(mc)}")
    else:
        mc = mc[:6]
    op = []
    for it in opens:
        op.append({"q": _str(it, "q", "open"), "model": _str(it, "model", "open")})
    if len(op) < 1:
        p.append("opens: want 2 short-answer questions")
    return {"title": _str(data, "title", "root"), "passage": passage,
            "glosses": gl, "questions": mc, "opens": op}


def en_text(data, kind):
    p = [f"en_{kind}"]
    out = {"title": _str(data, "title", "root")}
    mc, opens = [], []
    for iq, q in enumerate(_list(data, "questions", "root")):
        where = f"q{iq + 1}"
        opts = _norm_options(q.get("options"), where)
        mc.append({"q": _str(q, "q", where), "options": opts,
                   "answer": _norm_answer(q.get("answer"), opts, where),
                   "why": _str(q, "why", where)})
    if len(mc) < 4:
        p.append(f"questions: want 6, got {len(mc)}")
    else:
        mc = mc[:6]
    for it in _list(data, "opens", "root"):
        opens.append({"q": _str(it, "q", "open"), "model": _str(it, "model", "open")})
    if len(opens) < 2:
        p.append("opens: want 2")
    else:
        opens = opens[:2]
    out.update(passage=_str(data, "passage", "root"), questions=mc, opens=opens)
    if kind == "en-reading":
        w = _word_count(out["passage"])
        if not 280 <= w <= 620:
            p.append(f"passage is {w} words, want 280–620")
        gl = []
        for it in _list(data, "glosses", "root") or []:
            gl.append({"word": _str(it, "word", "gloss"),
                       "meaning": _str(it, "meaning", "gloss")})
        if len(gl) >= 3:
            out["glosses"] = gl[:9]
    if kind == "tech-reading":
        gl = []
        for it in _list(data, "glossary", "root"):
            gl.append({"word": _str(it, "term", "glossary"),
                       "meaning": _str(it, "gloss", "glossary")})
        if len(gl) < 4:
            p.append(f"glossary: want 8, got {len(gl)}")
        else:
            out["glosses"] = gl[:10]
    return out


def zh_cloze(data, n_blanks):
    story = _str(data, "story", "root")
    markers = len(set(re.findall(r"（\s*([0-9]{1,2}|[①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮])\s*）", story))
                  ) or len(re.findall(r"（[0-9①-⑮\s]*）", story))
    bank = [str(w).strip() for w in _list(data, "bank", "root") if str(w).strip()]
    answers = [str(w).strip() for w in _list(data, "answers", "root") if str(w).strip()]
    p = []
    if len(bank) < max(n_blanks, len(answers)):
        p.append(f"bank has {len(bank)} words; want ≥ {max(n_blanks, len(answers))}")
    if len(answers) < n_blanks:
        p.append(f"answers: want {n_blanks}, got {len(answers)}")
    for a in answers:
        if bank and a not in bank:
            p.append(f"answer {a!r} not found in bank")
    return {"title": _str(data, "title", "root"), "story": story,
            "bank": bank, "answers": answers, "n": n_blanks}


def zh_grammar(data):
    a_items, b_items = [], []
    for it in _list(data, "choice", "root"):
        opts = _norm_options(it.get("options"), "choice")
        s = _str(it, "sentence", "choice")
        if "（" not in s:
            s = s + "（　）"
        a_items.append({"sentence": s, "options": opts,
                        "answer": _norm_answer(it.get("answer"), opts, "choice"),
                        "why": _str(it, "why", "choice")})
    for it in _list(data, "fixes", "root"):
        b_items.append({"bad": _str(it, "bad", "fix"), "fixed": _str(it, "fixed", "fix"),
                        "why": _str(it, "why", "fix")})
    p = []
    if len(a_items) < 5:
        p.append(f"choice: want 8, got {len(a_items)}")
    if len(b_items) < 3:
        p.append(f"fixes: want 6, got {len(b_items)}")
    return {"choice": a_items[:9], "fixes": b_items[:8]}


def zh_dictation(data, n):
    items = []
    for it in _list(data, "items", "root"):
        zh = _str(it, "zh", "item")
        if _cjk_count(zh) < 4:
            continue
        items.append({"zh": zh,
                      "pinyin": _str(it, "pinyin", "item"),
                      "gloss": _str(it, "gloss", "item")})
        if len(items) >= n:
            break
    if len(items) < n - 1:
        raise ValidationError([f"dictation items: want {n}, got {len(items)}"])
    return {"items": items}


def zh_translation(data, n):
    items = []
    for it in _list(data, "items", "root"):
        items.append({"en": _str(it, "en", "item"), "zh": _str(it, "zh", "item")})
        if len(items) >= n:
            break
    if len(items) < n - 1:
        raise ValidationError([f"translation items: want {n}, got {len(items)}"])
    return {"items": items}


def en_writing(data):
    plan = data.get("planning") or {}
    key = data.get("key") or {}
    p = []
    args_ = []
    for it in _list(plan, "arguments", "planning"):
        args_.append({"point": _str(it, "point", "planning.arguments"),
                      "develop": _str(it, "develop", "planning.arguments")})
    if not args_:
        p.append("planning.arguments empty")
    pack = []
    for it in _list(plan, "lexical_pack", "planning"):
        pack.append({"chunk": _str(it, "chunk", "lexical_pack"),
                     "gloss": _str(it, "gloss", "lexical_pack")})
    if len(pack) < 6:
        p.append(f"lexical_pack: want 8–10, got {len(pack)}")
    else:
        pack = pack[:10]
    essay = _str(key, "essay", "key")
    w = _word_count(essay)
    if not 240 <= w <= 380:
        p.append(f"model essay is {w} words, want 240–380")
    return {"prompt": _str(data, "prompt", "root"),
            "genre": _str(plan, "genre", "planning"),
            "contention": _str(plan, "contention", "planning"),
            "arguments": args_[:4], "lexical_pack": pack,
            "scaffold": [str(s) for s in _list(plan, "scaffold", "planning")][:6],
            "essay": essay,
            "checklist": [str(s) for s in _list(key, "checklist", "key")][:6],
            "band_notes": _str(key, "band_notes", "key")}


def en_items3(data, n, tag):
    """Generic list-of-{fields} validators for vocab-upgrade / error-hunt."""
    out = []
    for it in _list(data, "items", "root")[: n]:
        if tag == "upgrade":
            out.append({"a": _str(it, "basic", "item"),
                        "b": _str(it, "upgraded", "item"),
                        "note": _str(it, "note", "item")})
        elif tag == "coll":
            out.append({"gap": _str(it, "gap", "item"),
                        "answer": _str(it, "answer", "item"),
                        "note": _str(it, "note", "item")})
        elif tag == "reg":
            out.append({"a": _str(it, "informal", "item"),
                        "b": _str(it, "academic", "item"),
                        "note": _str(it, "note", "item")})
        elif tag == "link":
            out.append({"gap": _str(it, "gap", "item"),
                        "answer": _str(it, "answer", "item"),
                        "note": _str(it, "note", "item")})
        elif tag == "err":
            out.append({"bad": _str(it, "bad", "item"),
                        "fixed": _str(it, "fixed", "item"),
                        "label": _str(it, "label", "item"),
                        "note": _str(it, "why", "item")})
    if len(out) < n - 2:
        raise ValidationError([f"{tag}: want {n} items, got {len(out)}"])
    return out


def en_upgrade_all(data):
    """items come in 5 concatenated groups: 10 upgrade, 10 collocation, 5 register,
    3 marker, 10 phrasal — groups 2/4/5 carry a 'kind' tag."""
    A, B, C, D, E = [], [], [], [], []
    for it in _list(data, "items", "root"):
        if not isinstance(it, dict):
            continue
        if it.get("kind") in ("collocation", "marker", "phrasal"):
            t = {"gap": _str(it, "gap", "kind"), "answer": _str(it, "answer", "kind"),
                 "note": str(it.get("note") or "")}
            {"collocation": B, "marker": D, "phrasal": E}[it["kind"]].append(t)
        elif "informal" in it or "academic" in it:
            C.append({"a": _str(it, "informal", "reg"), "b": _str(it, "academic", "reg"),
                      "note": str(it.get("note") or "")})
        elif "basic" in it or "upgraded" in it:
            A.append({"a": _str(it, "basic", "upgrade"), "b": _str(it, "upgraded", "upgrade"),
                      "note": str(it.get("note") or "")})
    p = []
    if len(A) < 7:
        p.append(f"upgrade words: want 10, got {len(A)}")
    if len(B) < 7:
        p.append(f"collocations: want 10, got {len(B)}")
    if len(C) < 4:
        p.append(f"register items: want 5, got {len(C)}")
    if len(D) + len(E) < 6:
        p.append(f"markers+phrasals: want 13, got {len(D) + len(E)}")
    if p:
        raise ValidationError(p)
    return {"A": A[:10], "B": B[:10], "C": C[:5], "D": D, "E": E}


def en_speaking(data):
    cue = data.get("cue") or {}
    part3 = []
    for it in _list(data, "part3", "root"):
        part3.append({"q": _str(it, "q", "part3"), "probe": _str(it, "probe", "part3")})
    chunks = []
    for it in _list(data, "chunks", "root"):
        chunks.append({"chunk": _str(it, "chunk", "chunks"),
                       "gloss": _str(it, "gloss", "chunks")})
    p = []
    if len(chunks) < 6:
        p.append(f"chunks: want 8–10, got {len(chunks)}")
    else:
        chunks = chunks[:10]
    prompts = [str(x) for x in _list(cue, "prompts", "cue")]
    if len(prompts) < 3:
        p.append(f"cue.prompts: want 5, got {len(prompts)}")
    return {"task": _str(data, "task", "root"),
            "main": _str(cue, "main", "cue"),
            "prompts": prompts[:6], "part3": part3[:6],
            "chunks": chunks, "note": _str(data, "note", "root")}


def math_lesson(data, n):
    p = []
    theory = []
    for it in _list(data, "theory", "root"):
        theory.append({"name": _str(it, "name", "theory"),
                       "statement": _str(it, "statement", "theory")})
    if len(theory) < 2:
        p.append(f"theory blocks: want 3–5, got {len(theory)}")
    worked = data.get("worked") or {}
    steps = [str(s) for s in _list(worked, "steps", "worked")]
    if not steps:
        p.append("worked.steps empty")
    problems = []
    for q in _list(data, "problems", "root")[: n]:
        sol = [str(s) for s in _list(q, "solution", "problem")]
        if not sol:
            p.append(f"problem '{q.get('text', '?')}' has no solution")
        problems.append({"text": _str(q, "text", "problem"),
                         "answer": _str(q, "answer", "problem"),
                         "solution": sol})
    if len(problems) < n - 1:
        p.append(f"problems: want {n}, got {len(problems)}")
    return {"title": _str(data, "title", "root"),
            "summary": _str(data, "summary", "root"),
            "theory": theory[:6], "worked": {"problem": _str(worked, "problem", "worked"),
                                             "steps": steps, "answer": _str(worked, "answer", "worked")},
            "problems": problems}


def math_drill(data, n):
    items = []
    for it in _list(data, "items", "root")[: n]:
        items.append({"text": _str(it, "text", "item"),
                      "answer": _str(it, "answer", "item")})
    if len(items) < n - 2:
        raise ValidationError([f"drill items: want {n}, got {len(items)}"])
    return {"title": str(data.get("title") or "Quick drills"), "items": items}
