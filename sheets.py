"""Sheet kinds: generation (LLM + validate + repair loop) and paper layout per kind."""
import datetime
import os
import random

import prompts
import render
import validate as V
from ollamaio import LlmError, chat

CFG = {"base": "https://ollama.com/api", "gloss": "english", "model": None}
ROOT = os.path.dirname(os.path.abspath(__file__))


def configure(cfg):
    CFG.update(cfg)


def generate(prompt, check, *, temperature=0.8, num_predict=4096, label=""):
    """Ask the cloud model for JSON, validate, and repair up to 3 attempts."""
    messages = [{"role": "system", "content": prompts.sys_prompt()},
                {"role": "user", "content": prompt}]
    for attempt in range(3):
        raw = chat(CFG["model"], messages, base=CFG["base"], temperature=temperature,
                   num_predict=num_predict)
        try:
            data = V.extract_json(raw)
            return check(data)
        except V.ValidationError as e:
            if attempt == 2:
                raise LlmError(f"{label}: model kept returning invalid JSON ({e})") from None
            print(f"  · {label}: repairing JSON (attempt {attempt + 1})…")
            messages.append({"role": "user", "content":
                "Your previous JSON had these problems: " + " | ".join(e.problems[:6])
                + "\nReturn ONLY the corrected JSON value, same schema, no commentary."})
    raise LlmError(f"{label}: unreachable")


class Spec:
    def __init__(self, kind, zh, en, default_n, gen, rnd, temp, topics=None, n_hints=None):
        self.kind, self.zh, self.en = kind, zh, en
        self.default_n, self.gen, self.render, self.temp = default_n, gen, rnd, temp
        self.topics = topics        # selectable topic list (or None — bank-driven kinds)
        self.n_hints = n_hints      # (label, min, max) when the item count is a real knob


SPECS = {}


def spec(subject, kind):
    for s in SPECS.get(subject, []):
        if s.kind == kind:
            return s
    raise SystemExit(f"unknown kind {kind!r} for subject {subject!r}; "
                     f"see: python hanyu.py list")


def kinds(subject):
    return ", ".join(s.kind for s in SPECS.get(subject, []))


# ======================================================================
#  汉语 — HSK 4 → 5
# ======================================================================

def gen_zh_reading(rng, n, topic=None):
    topic = topic or rng.choice(prompts.TOPICS_ZH)
    print(f"  · theme: {topic}")
    return generate(prompts.zh_reading(topic, CFG["gloss"], rng), V.zh_reading,
                    temperature=0.85, label="zh/reading")


def render_zh_reading(data):
    b = [render.sec("一、阅读短文", "read once, then twice"),
         f'<div class="ttl">{render.esc(data["title"])}</div>',
         f'<div class="passage">{render.paragraphed(data["passage"])}</div>',
         render.sec("二、词语表", "glossary — check before solving"),
         render.glossbox(data["glosses"], pinyin=True),
         render.sec("三、选择正确答案", "choose ONE correct option"),
         "".join(render.mc_block(i + 1, q["q"], q["options"])
                 for i, q in enumerate(data["questions"])),
         render.sec("四、回答问题", "answer on the lines, 1–2 sentences"),
         "".join(f'<div class="keep"><div class="mcq"><span class="n">{i + 1}.</span>'
                 f'{render.esc(o["q"])}</div>{render.writelines(3)}</div>'
                 for i, o in enumerate(data["opens"]))]
    k = [render.sec("选择题答案", "multiple choice"),
         render.mc_answers(data["questions"]), render.explain_list(data["questions"]),
         render.sec("简答参考", "model answers"),
         "".join(f'<p class="why"><span class="bigletter">{i + 1}.</span>{render.esc(o["model"])}</p>'
                 for i, o in enumerate(data["opens"]))]
    return "".join(b), "".join(k)


def gen_handwriting(rng, n, topic=None):
    import bank
    words = bank.sample("chinese", n, rng)
    return {"words": words}


def render_handwriting(data):
    b = ['<div class="small" style="margin-bottom:4mm">先描灰字，再按笔顺把每个空格写满。Trace the grey characters first, '
         'then fill every square in proper stroke order. 注意偏旁占格要匀称。</div>']
    for i, w in enumerate(data["words"]):
        b.append('<div class="keep">'
                 f'<div class="ww"><span class="w">{i + 1}. {render.esc(w["word"])}</span>'
                 f'<span class="py">{render.esc(w["pinyin"])}</span>'
                 f'<span class="mn">{render.esc(w["meaning"])}</span>'
                 f'<span class="ex">例 {render.esc(w["example"])}</span></div>'
                 + render.tian_row(12, w["word"], trace=min(len(w["word"]), 2)) + "</div>")
    return "".join(b), None


def gen_zh_cloze(rng, n, topic=None):
    topic = topic or rng.choice(prompts.TOPICS_ZH)
    print(f"  · theme: {topic}")
    return generate(prompts.zh_cloze(topic, 10, rng), lambda d: V.zh_cloze(d, 10),
                    temperature=0.85, label="zh/cloze")


def render_zh_cloze(data):
    chips = "".join(f'<span class="tag">{render.esc(w)}</span>' for w in data["bank"])
    b = [render.sec("一、阅读短文", "every gap takes exactly one word from the bank"),
         f'<div class="passage">{render.paragraphed(data["story"])}</div>',
         render.sec("二、词语库", "word bank — 10 answers + 3 distractors"),
         f'<div style="margin:1mm 0 3mm">{chips}</div>']
    k = [render.sec("答案", "answers"),
         "".join(f'<p class="why"><span class="bigletter">{i + 1}.</span>{render.esc(w)}</p>'
                 for i, w in enumerate(data["answers"][: data["n"]]))]
    return "".join(b), "".join(k)


def gen_zh_grammar(rng, n, topic=None):
    return generate(prompts.zh_grammar(rng, focus=topic), V.zh_grammar, temperature=0.7,
                    label="zh/grammar")


def render_zh_grammar(data):
    b = [render.sec("一、选出正确的表达", "choose the correct wording"),
         "".join(
             '<div class="mc"><div class="mcq"><span class="n">%d.</span>%s</div>%s</div>'
             % ((i + 1), render.esc(it["sentence"]),
                '<div class="two">' + "".join(
                    '<div class="opt"><span class="L">%s.</span>%s</div>'
                    % ("ABCD"[j], render.esc(o)) for j, o in enumerate(it["options"]))
                + "</div>")
             for i, it in enumerate(data["choice"])),
         render.sec("二、修改病句", "each sentence has exactly one error"),
         "".join(f'<div class="keep"><div class="mcq"><span class="n">{i + 1}.</span>'
                 f'{render.esc(it["bad"])}</div>{render.writelines(2)}</div>'
                 for i, it in enumerate(data["fixes"]))]
    k = [render.sec("选择答案", "multiple choice"),
         render.mc_answers(data["choice"]), render.explain_list(data["choice"]),
         render.sec("病句修改", "corrections"),
         "".join(f'<p class="why"><span class="bigletter">{i + 1}.</span>{render.esc(it["fixed"])}'
                 f'&nbsp; <span style="color:#8a8378">[{render.esc(it["why"])}]</span></p>'
                 for i, it in enumerate(data["fixes"]))]
    return "".join(b), "".join(k)


def gen_zh_vocabtest(rng, n, topic=None):
    import bank
    words = bank.sample("chinese", 12, rng)
    tr = generate(prompts.zh_translation([w["word"] for w in words[:6]], 5),
                  lambda d: V.zh_translation(d, 5), temperature=0.7, label="zh/vocabtest")
    return {"A": words, "C": tr["items"]}


def render_zh_vocabtest(data):
    rows = "".join(
        f'<tr><td class="w">{render.esc(w["word"])}</td><td></td></tr>'
        for w in data["A"])
    b = [render.sec("一、看汉字写拼音和意义", "write pinyin (with tones) + meaning of each word"),
         f'<table class="gl"><tr><th style="width:18%">词语</th><th>拼音 + 意义</th></tr>{rows}</table>',
         render.sec("二、把句子翻译成汉语", "each sentence needs one word from part 一")]
    for i, t in enumerate(data["C"]):
        b.append(f'<div class="keep"><div class="mcq"><span class="n">{i + 1}.</span>'
                 f'{render.esc(t["en"])}</div>{render.writelines(3)}</div>')
    k = [render.sec("拼音与意义", "pinyin + meaning"),
         render.glossbox(data["A"], headers=("词语", "拼音", "意义"), pinyin=True),
         render.sec("翻译参考", "model translations"),
         "".join(f'<p class="why"><span class="bigletter">{i + 1}.</span>{render.esc(t["zh"])}</p>'
                 for i, t in enumerate(data["C"]))]
    return "".join(b), "".join(k)


def gen_zh_dictation(rng, n, topic=None):
    import bank
    words = bank.sample("chinese", min(n, 8) + 2, rng)
    return generate(prompts.zh_dictation([w["word"] for w in words], n),
                    lambda d: V.zh_dictation(d, n), temperature=0.7, label="zh/dictation")


def render_zh_dictation(data):
    b = ['<div class="small" style="margin-bottom:3mm">看拼音写汉字 — read the pinyin, '
         'write the full sentence in characters.</div>']
    for i, it in enumerate(data["items"]):
        b.append(f'<div class="keep"><div class="mcq"><span class="n">{i + 1}.</span>'
                 f'{render.esc(it["pinyin"])}</div>{render.writelines(3)}</div>')
    k = [render.sec("原文", "sentences"),
         "".join(f'<p class="why"><span class="bigletter">{i + 1}.</span>{render.esc(it["zh"])}'
                 f'&nbsp; <span style="color:#8a8378">— {render.esc(it["gloss"])}</span></p>'
                 for i, it in enumerate(data["items"]))]
    return "".join(b), "".join(k)


SPECS["chinese"] = [
    Spec("handwriting", "随手写 · 田字格", "Handwriting grid · HSK 5 words",
         6, gen_handwriting, render_handwriting, 0.0, n_hints=("слов", 3, 12)),
    Spec("reading", "阅读理解", "Reading comprehension",
         1, gen_zh_reading, render_zh_reading, 0.85, topics=prompts.TOPICS_ZH),
    Spec("cloze", "选词填空", "Word-bank cloze",
         1, gen_zh_cloze, render_zh_cloze, 0.85, topics=prompts.TOPICS_ZH),
    Spec("grammar", "语法练习", "Grammar + 病句纠错",
         1, gen_zh_grammar, render_zh_grammar, 0.7, topics=prompts.FOCUS_GRAMMAR),
    Spec("vocab-test", "词汇测验", "Vocabulary test",
         1, gen_zh_vocabtest, render_zh_vocabtest, 0.7),
    Spec("dictation", "看拼音写汉字", "Pinyin → characters",
         10, gen_zh_dictation, render_zh_dictation, 0.7, n_hints=("предложений", 4, 14)),
]

# ======================================================================
#  English — C1 → C2
# ======================================================================

def gen_en_reading(rng, n, topic=None):
    topic = topic or rng.choice(prompts.TOPICS_EN)
    print(f"  · theme: {topic}")
    return generate(prompts.en_reading(topic, rng), lambda d: V.en_text(d, "en-reading"),
                    temperature=0.9, label="en/reading")


def render_en_reading(data):
    b = [render.sec("I. Reading passage", ""),
         f'<div class="ttl">{render.esc(data["title"])}</div>',
         '<div class="passage indent0">'
         + "".join(f"<p>{render.esc(p.strip())}</p>" for p in data["passage"].split("\n") if p.strip())
         + "</div>"]
    if data.get("glosses"):
        b += [render.sec("II. Glossary", ""),
              render.glossbox(data["glosses"], headers=("Word", "Gloss"))]
    b += [render.sec("III. Comprehension", "choose the best answer"),
          "".join(render.mc_block(i + 1, q["q"], q["options"])
                  for i, q in enumerate(data["questions"]))]
    b.append(render.sec("IV. In your own words", "maximum 30 words each"))
    for i, o in enumerate(data["opens"]):
        b.append(f'<div class="keep"><div class="mcq"><span class="n">{i + 1}.</span>'
                 f'{render.esc(o["q"])}</div>{render.writelines(4)}</div>')
    k = [render.sec("Comprehension", "answers"),
         render.mc_answers(data["questions"]), render.explain_list(data["questions"]),
         render.sec("Open tasks", "model paraphrases"),
         "".join(f'<p class="why"><span class="bigletter">{i + 1}.</span>{render.esc(o["model"])}</p>'
                 for i, o in enumerate(data["opens"]))]
    return "".join(b), "".join(k)


def gen_en_writing(rng, n, topic=None):
    return generate(prompts.en_writing(rng, topic), V.en_writing, temperature=0.85,
                    label="en/writing")


def render_en_writing(data):
    b = [f'<div class="workedx"><div class="lbl">IELTS TASK 2 · 40 MINUTES · AT LEAST 250 WORDS</div>'
         f'<div style="margin:1.5mm 0">{render.esc(data["prompt"])}</div>'
         f'<div class="small">{render.esc(data["genre"])} — plan 10 min, write 27, check 3.</div></div>',
         render.sec("A. Plan on this page", "steal this skeleton, fill it with your own points"),
         f'<div class="mcq"><span class="n">▸</span><b>Contention:</b> {render.esc(data["contention"])}</div>',
         "<ul class='steps'>" + "".join(
             f'<li><b>{render.esc(a["point"])}</b> — {render.esc(a["develop"])}</li>'
             for a in data["arguments"]) + "</ul>",
         render.sec("B. Lexical pack", "use at least six of these chunks"),
         render.glossbox(data["lexical_pack"], headers=("Chunk", "Meaning")),
         "<b>Writing steps:</b> <ol class='steps'>" + "".join(
             f"<li>{render.esc(s)}</li>" for s in data["scaffold"]) + "</ol>",
         render.sec("C. Write your essay", "continue on your own paper if needed"),
         "<div class='pb'></div>" + render.writelines(24, tall=True)]
    k = [render.sec("Model essay", "band 8+ reference"),
         f'<div class="essay">{render.paragraphed(data["essay"])}</div>',
         render.sec("Self-check", "before submitting your own"),
         "<ul class='steps'>" + "".join(f"<li>{render.esc(s)}</li>" for s in data["checklist"]) + "</ul>",
         f'<div class="why"><b>Why this is band 8:</b> {render.esc(data["band_notes"])}</div>']
    return "".join(b), "".join(k)


def gen_en_upgrade(rng, n, topic=None):
    return generate(prompts.en_upgrade(rng, topic), V.en_upgrade_all, temperature=0.8,
                    label="en/upgrade")


def render_en_upgrade(data):
    def numbered(items, fmt, tall_lines=0):
        out = []
        for i, it in enumerate(items):
            out.append(f'<div class="keep"><div class="mcq"><span class="n">{i + 1}.</span>'
                       + fmt(it) + "</div>" + (render.writelines(tall_lines) if tall_lines else "")
                       + "</div>")
        return "".join(out)

    b = [render.sec("A. Upgrade the word", "replace with the precise, formal alternative"),
         numbered(data["A"], lambda it: (
             f'{render.esc(it["a"])} &nbsp;<span class="small">→</span> <span class="wl" '
             f'style="display:inline-block;width:60mm;vertical-align:middle"></span>'),
             0),
         render.sec("B. Exact collocations", "fill the gap with the natural partner",
                    ),
         numbered(data["B"], lambda it: f'<span class="small">[collocation]</span> {render.esc(it["gap"])}'
                 + f' <span class="small">→</span> <span class="wl" style="display:inline-block;width:52mm"></span>'),
         render.sec("C. Register lift", "rewrite each sentence in academic register"),
         numbered(data["C"], lambda it: f'{render.esc(it["a"])}', 2),
         render.sec("D. Beyond 'but/because/so'", "upgrade the discourse marker"),
         numbered(data["D"], lambda it: f'{render.esc(it["gap"])} <span class="small">→</span>'
                 f' <span class="wl" style="display:inline-block;width:52mm"></span>'),
         render.sec("E. Phrasal precision", "the right particle or verb"),
         numbered(data["E"], lambda it: f'{render.esc(it["gap"])} <span class="small">→</span>'
                 f' <span class="wl" style="display:inline-block;width:52mm"></span>')]
    def keyline(i, head, body_, note):
        return (f'<p class="why"><span class="bigletter">{i}.</span> {head} → <b>{render.esc(body_)}</b>'
                + (f'&nbsp;<span style="color:#8a8378">[{render.esc(note)}]</span>' if note else "") + "</p>")
    k = [render.sec("A", "answers"),
         "".join(keyline(i + 1, render.esc(it["a"]), it["b"], it["note"]) for i, it in enumerate(data["A"])),
         render.sec("B", "answers"),
         "".join(keyline(i + 1, "", it["answer"], it["note"]) for i, it in enumerate(data["B"])),
         render.sec("C", "model rewrites"),
         "".join(keyline(i + 1, render.esc(it["a"]), it["b"], it["note"]) for i, it in enumerate(data["C"])),
         render.sec("D · E", "answers"),
         "".join(keyline(i + 1, "", it["answer"], it["note"]) for i, it in enumerate(data["D"])),
         "".join(keyline(i + 1, "", it["answer"], it["note"]) for i, it in enumerate(data["E"]))]
    return "".join(b), "".join(k)


def gen_en_errors(rng, n, topic=None):
    return generate(prompts.en_errors(rng, 12, topic), lambda d: V.en_items3(d, 12, "err"),
                    temperature=0.7, label="en/errors")


def render_en_errors(data):
    b = ['<div class="small" style="margin-bottom:3mm">Each sentence contains exactly ONE error. '
         'Copy the corrected version on the lines. One error per sentence — resistance means look again.</div>']
    for i, it in enumerate(data["items"]):
        b.append(f'<div class="keep"><div class="mcq"><span class="n">{i + 1}.</span>{render.esc(it["bad"])}</div>'
                 + render.writelines(2) + "</div>")
    k = [render.sec("Corrections", ""),
         "".join(f'<p class="why"><span class="bigletter">{i + 1}.</span>{render.esc(it["fixed"])}'
                 f'&nbsp; <span class="tag">{render.esc(it["label"])}</span>'
                 f' <span style="color:#8a8378">{render.esc(it["note"])}</span></p>'
                 for i, it in enumerate(data["items"]))]
    return "".join(b), "".join(k)


def gen_en_speaking(rng, n, topic=None):
    return generate(prompts.en_speaking(rng, topic), V.en_speaking, temperature=0.85,
                    label="en/speaking")


def render_en_speaking(data):
    ticks = "".join(f'<div><span class="cbox"></span>{render.esc(t)}</div>' for t in data["prompts"])
    b = [f'<div class="workedx"><div class="lbl">IELTS SPEAKING · PART 2 · PREPARE 1 MIN · SPEAK 2 MIN</div>'
         f'<div style="margin:1.5mm 0"><b>{render.esc(data["main"])}</b></div>{ticks}'
         f'<div class="small" style="margin-top:1.5mm">{render.esc(data["task"])} — '
         f'{render.esc(data["note"])}</div></div>',
         render.sec("Part 3 — abstract probes", "answer aloud, record, re-record"),
         "".join(f'<div class="mcq"><span class="n">{i + 1}.</span>{render.esc(t["q"])}'
                 f'<div class="small">↳ {render.esc(t["probe"])}</div></div>'
                 for i, t in enumerate(data["part3"])),
         render.sec("Chunk bank", "steal these for the recording"),
         render.glossbox(data["chunks"], headers=("Chunk", "Meaning"))]
    return "".join(b), None


SPECS["english"] = [
    Spec("reading", "Reading — C2", "Reading comprehension", 1,
         gen_en_reading, render_en_reading, 0.9, topics=prompts.TOPICS_EN),
    Spec("writing-task2", "Writing Task 2", "IELTS writing + planner", 1,
         gen_en_writing, render_en_writing, 0.85, topics=prompts.WRITING_QS),
    Spec("vocab-upgrade", "Lexicon — C1→C2", "Vocabulary upgrade drills", 1,
         gen_en_upgrade, render_en_upgrade, 0.8, topics=prompts.UPGRADE_FIELDS),
    Spec("error-hunt", "Error hunt", "Find & fix one error per sentence", 1,
         gen_en_errors, render_en_errors, 0.7, topics=prompts.ERROR_ARENAS),
    Spec("speaking-card", "Speaking card", "Part 2 cue card + Part 3", 1,
         gen_en_speaking, render_en_speaking, 0.85, topics=prompts.SPEAKING_CUES),
]

# ======================================================================
#  Math — admission level
# ======================================================================

def gen_math_lesson(rng, n, topic=None):
    topic = topic or rng.choice(prompts.TOPICS_MATH)
    print(f"  · topic: {topic}")
    return generate(prompts.math_lesson(topic), lambda d: V.math_lesson(d, 8),
                    temperature=0.5, num_predict=6000, label="math/lesson")


def render_math_lesson(data):
    b = [f'<div class="ttl">{render.esc(data["title"])}</div>',
         f'<div class="small">{render.esc(data["summary"])}</div>',
         render.sec("Key ideas", ""),
         "".join(f'<div class="theory"><div class="th-name">{render.esc(t["name"])}</div>'
                 f'{render.esc(t["statement"])}</div>' for t in data["theory"]),
         render.sec("Worked example", ""),
         f'<div class="workedx"><div class="lbl">EXAMPLE</div><div style="margin:1mm 0">'
         f'{render.esc(data["worked"]["problem"])}</div>'
         "<ol class='steps'>" + "".join(f"<li>{render.esc(s)}</li>" for s in data["worked"]["steps"])
         + f"</ol><div class='ansl'><span class='L'>Answer:</span> <b>{render.esc(data['worked']['answer'])}</b></div></div>",
         render.sec("Problems", "show your working below each"),
         "".join(f'<div class="keep prob"><div class="mcq"><span class="n">{i + 1}.</span>'
                 f'{render.esc(q["text"])}</div><div class="space"></div></div>'
                 for i, q in enumerate(data["problems"]))]
    k = [render.sec("Solutions", ""),
         "".join(f'<div class="keep" style="margin-bottom:3mm"><div class="mcq"><span class="n">{i + 1}.</span>'
                 f'{render.esc(q["text"])}</div>'
                 "<ol class='steps'>" + "".join(f"<li>{render.esc(s)}</li>" for s in q["solution"])
                 + f"</ol><div class='ansl'><span class='L'>Answer:</span> <b>{render.esc(q['answer'])}</b></div></div>"
                 for i, q in enumerate(data["problems"]))]
    return "".join(b), "".join(k)


def gen_math_drill(rng, n, topic=None):
    topic = topic or rng.choice(prompts.TOPICS_MATH)
    print(f"  · topic: {topic}")
    return generate(prompts.math_drill(topic, 16), lambda d: V.math_drill(d, 16),
                    temperature=0.5, num_predict=5000, label="math/drill")


def render_math_drill(data):
    half = (len(data["items"]) + 1) // 2
    rows = []
    for i in range(max(half, len(data["items"]) - half)):
        l = data["items"][i] if i < len(data["items"]) else None
        r = data["items"][i + half] if i + half < len(data["items"]) else None
        cell = lambda it, num: (
            f'<td style="width:50%;vertical-align:top;padding:1.6mm 2mm">'
            + (f'<div><span class="n sans" style="font-weight:700">{num}.</span>{render.esc(it["text"])}'
               f'<div class="small">answer ________________</div></td>')
            if it else "<td style='width:50%'></td>")
        rows.append(f"<tr>{cell(l, i + 1)}{cell(r, i + half + 1)}</tr>")
    b = [f'<div class="ttl">{render.esc(data["title"])}</div>',
         '<div class="small">90 seconds per item — write answers on the line. If one eats more than two minutes, '
         'mark it and move on.</div>',
         f'<table class="gl">{"".join(rows)}</table>']
    k = [render.sec("Answers", ""),
         "".join(f'<p class="why"><span class="bigletter">{i + 1}.</span>{render.esc(it["answer"])}</p>'
                 for i, it in enumerate(data["items"]))]
    return "".join(b), "".join(k)


SPECS["math"] = [
    Spec("lesson", "数学讲练", "Mini-lesson + problem set", 1,
         gen_math_lesson, render_math_lesson, 0.5, topics=prompts.TOPICS_MATH),
    Spec("drill", "数学速练", "16 quick drills", 1,
         gen_math_drill, render_math_drill, 0.5, topics=prompts.TOPICS_MATH),
]

# ======================================================================
#  Technical reading (English medium)
# ======================================================================

def gen_tech_reading(rng, n, topic=None):
    topic = topic or rng.choice(prompts.TOPICS_TECH)
    print(f"  · topic: {topic}")
    return generate(prompts.tech_reading(topic, rng), lambda d: V.en_text(d, "tech-reading"),
                    temperature=0.6, label="tech/reading")


SPECS["technical"] = [
    Spec("reading", "技术阅读", "technical reading — C1+", 1,
         gen_tech_reading, render_en_reading, 0.6, topics=prompts.TOPICS_TECH),
]


# ======================================================================

def run(subject, kind, n, out_dir=None, topic=None):
    """topic=None → the kind's own random topic pick (exactly the CLI behaviour)."""
    sp = spec(subject, kind)
    rng = random.Random()
    out_dir = out_dir or os.path.join(ROOT, "worksheets")
    os.makedirs(out_dir, exist_ok=True)
    print(f"→ {subject}/{kind}: generating content…")
    data = sp.gen(rng, n, topic)
    body, key = sp.render(data)
    base = f"{datetime.date.today().isoformat()}_{subject}_{kind}"
    path = os.path.join(out_dir, base)
    i = 2
    while os.path.exists(path + ".pdf"):
        path = os.path.join(out_dir, f"{base}_{i}")
        i += 1
    paths = render.write_docs(render.make_docs(subject, sp.zh, sp.en, body, key, ), path)
    for p in paths:
        print(f"  ✓ {os.path.relpath(p, ROOT)}")
    return paths
