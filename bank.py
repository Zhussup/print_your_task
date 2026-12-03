"""Local HSK vocabulary bank — built once with the cloud model, cached in cache/.

The bank powers the paper-heavy kinds (handwriting 田字格, vocab-test, dictation)
so repeated sessions don't re-generate the same word data.
"""
import json
import os
import re

import prompts
import validate as V
from ollamaio import chat

ROOT = os.path.dirname(os.path.abspath(__file__))


def _bank_path(subject):
    return os.path.join(ROOT, "cache", f"bank_{subject}.json")


def _recent_path(subject):
    return os.path.join(ROOT, "cache", f"recent_{subject}.json")


def load(subject):
    try:
        with open(_bank_path(subject), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return []


def _save(subject, rows):
    os.makedirs(os.path.dirname(_bank_path(subject)), exist_ok=True)
    with open(_bank_path(subject), "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)


def build(subject, n, gloss, model, base):
    """Ask the cloud model for n fresh entries; merge-dedupe into the bank file."""
    rows = load(subject)
    have = {r["word"] for r in rows}
    raw = chat(model, [{"role": "system", "content": prompts.sys_prompt()},
                       {"role": "user", "content": prompts.bank_build(n, gloss)}],
               base=base, temperature=0.9, num_predict=8000)
    data = V.extract_json(raw)
    added = 0
    for it in data if isinstance(data, list) else []:
        if not isinstance(it, dict):
            continue
        w = str(it.get("word") or "").strip()
        if not w or not re.search(r"[㐀-鿿]", w):
            continue
        if w in have:
            continue
        rows.append({"word": w,
                     "pinyin": str(it.get("pinyin") or "").strip(),
                     "level": str(it.get("level") or "HSK5"),
                     "meaning": str(it.get("meaning") or "").strip(),
                     "example": str(it.get("example") or "").strip()})
        have.add(w)
        added += 1
    _save(subject, rows)
    print(f"  ✓ bank {subject}: +{added} words → {len(rows)} total ({_bank_path(subject)})")
    return added


def ensure(subject, need, gloss, model, base):
    n = len(load(subject))
    if n < need:
        print(f"  · vocab bank has {n} words, need ≥ {need} — generating more…")
        build(subject, min(need + 60, 150), gloss, model, base)


def sample(subject, k, rng):
    """k bank entries, avoiding the words used on recent sheets."""
    rows = load(subject)
    if len(rows) < k:
        raise RuntimeError(
            f"vocab bank {subject} has {len(rows)} words but {k} requested — "
            f"run: python hanyu.py bank build 120")
    try:
        with open(_recent_path(subject), encoding="utf-8") as f:
            recent = set(json.load(f))
    except FileNotFoundError:
        recent = set()
    pool = [r for r in rows if r["word"] not in recent]
    if len(pool) < k:
        pool = rows
        recent = set()
    picked = rng.sample(pool, k)
    recent |= {p["word"] for p in picked}
    try:
        with open(_recent_path(subject), "w", encoding="utf-8") as f:
            json.dump(sorted(recent)[-120:], f, ensure_ascii=False)
    except OSError:
        pass
    return picked
