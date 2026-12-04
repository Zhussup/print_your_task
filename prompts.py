"""Prompt builders. Every prompt demands ONE JSON value, real content, exact counts."""
import random

TOPICS_ZH = ["城市生活与科技", "环保与绿水青山", "青年人的职业选择", "家庭教育与成长", "传统节日与现代生活",
             "网络购物与消费观念", "健康与运动习惯", "旅行与社会", "留学与文化交流", "中国美食文化",
             "工作压力与休闲", "人工智能与日常生活", "公共图书馆的价值", "志愿者活动", "住房与城市变化",
             "老年人的数字生活", "共享单车与城市交通", "电影与人们的思想", "友谊与社交软件", "宠物与家庭生活"]
TOPICS_EN = ["the future of public libraries", "why cities are redesigning streets", "the psychology of long-haul flights",
             "how hobbies survive in adulthood", "the economics of second-hand markets", "sleep debt in modern work",
             "the return of board games", "space debris as a business problem", "the decline of the dinner party",
             "in-car data as a commodity", "why offices keep trying to come back", "the ethics of food delivery platforms",
             "archives in a digital age", "the quiet power of community choirs", "language loss in the internet era",
             "conspiracy beliefs as a social symptom", "the rise of ultramarathon culture", "what vending machines reveal about us"]
TOPICS_TECH = ["how B-trees keep databases fast", "why compilers optimise the order of your code",
               "content-addressable storage and Git", "how HTTPS actually authenticates a server",
               "garbage collection strategies compared", "the physics limiting chip clock speeds",
               "how a GPS receiver triangulates position", "what happens between typing a URL and seeing a page",
               "vector databases and semantic search", "why distributed systems need quorums"]
TOPICS_MATH = ["quadratic equations and the discriminant", "arithmetic and geometric sequences",
               "logarithms and exponential growth", "trigonometric identities and equations",
               "vectors in the plane", "analytic geometry: lines and circles",
               "counting, permutations and combinations", "complex numbers and their arithmetic",
               "functions: domain, composition and inverse", "plane geometry: similar triangles and circles",
               "probability: independent events and expectation", "sets, logic and proof by contradiction"]

GLOSS = {"english": "in simple English",
         "russian": "in simple Russian (значения по-русски)"}


def sys_prompt():
    return (
        "You write study sheets for a printed worksheet/textbook series. Hard rules:\n"
        "- Reply with ONE JSON value and nothing else: no markdown fences, no prose before or after.\n"
        "- Fill every field with real, finished content. Never use placeholder text, ellipses "
        "brackets like \\u201cTBD\\u201d, or the same sentence twice.\n"
        "- Obey the exact item counts requested.\n"
        "- No emojis. No LaTeX, no $...$ math. If HTML markup is called for, use only "
        "<sup>, <sub>, <b>, <i> and nothing else."
    )


def _pick(topics, rng):
    return rng.choice(topics)


# ------------------------------------------------------------------汉语

def zh_reading(topic, gloss, rng, n_mc=5):
    sub = rng.choice(["from an approving perspective", "from a sceptical perspective",
                      "first as a problem, then as a solution", "through one person's experience"])
    return f"""Write ONE reading-comprehension exercise for an adult learner of Chinese who recently passed HSK 4.

Theme: {topic}. Approach the theme {sub}. Write natural mainland-China textbook prose.

Return exactly this JSON: {{
 "title": "短文标题",
 "passage": "第一段……\\n\\n第二段……\\n\\n第三段……",
 "glosses": [{{"word":"","pinyin":"必须带声调","meaning":""}}],
 "questions": [{{"q":"","options":["","","",""],"answer":"B","why":"一句话解释"}}],
 "opens": [{{"q":"两道简答题之一","model":"参考答案（一两句话）"}}]
}}

Requirements:
- Simplified characters. Grammar and vocabulary stay close to HSK 4, plus a handful of natural HSK 5 words — do not show off rare literary vocabulary.
- The passage is 4 paragraphs, 420–560 Chinese characters in total. No dialogues, no bullet lists inside the passage.
- glosses: 6–9 words from the passage that are HIGHER than HSK 4 core vocab; give pinyin with tone marks and a short meaning {gloss}.
- questions: exactly {n_mc} four-option items testing main idea, specific detail, inference, and one word in context. Exactly one correct option, plausible near-miss distractors, correct answers roughly balanced across A/D/C/B.
- opens: 2 short-answer questions that ask the reader's own opinion or retelling; each model answer is 1–2 sentences."""


def zh_cloze(topic, n, rng):
    return f"""Write ONE Chinese cloze exercise at HSK 4/5 level.

Theme: {topic}

Return exactly this JSON: {{
 "title": "选择填空",
 "story": "……（1）……（2）……每段之间用\\n\\n",
 "bank": ["", "", "…"],
 "answers": ["", "", "…"]
}}

Requirements:
- story: a coherent short narrative or essay of about 300–420 Chinese characters, 2–3 paragraphs, in which {n} numbered blanks appear as （1）, （2）, …… （{n}） IN TEXT ORDER.
- Each blank is a single word (mostly 2-character words) selected from {n}+{3} bank words.
- bank: exactly {n + 3} words, simplified, no duplicates — {n} correct answers plus 3 tempting distractors of the same part of speech families.
- answers: the {n} correct words in order of the blanks. Every answer must be spelled EXACTLY as in the bank."""


FOCUS_GRAMMAR = ["把 sentences and resultative complements", "the aspect markers 了/过/着",
                 "conjunctions: 尽管/虽然/即使 and 而/却", "离合词 and 离词 extensions",
                 "comparing 比/更/最 structures", "directional complements and 起来/下去",
                 "副词: 竟然 vs. 居然, 往往 vs. 常常, 几乎 vs. 差点"]


def zh_grammar(rng, n_a=8, n_b=6, focus=None):
    focus = focus or rng.choice(FOCUS_GRAMMAR)
    return f"""Write ONE Chinese grammar exercise at HSK 4/5 level. Focus of this sheet: {focus}.

Return exactly this JSON: {{
 "choice": [{{"sentence":"他_______（　　）没来上课，原来是生病了。","options":["","","",""],"answer":"A","why":"一句话解释"}}],
 "fixes": [{{"bad":"病句。","fixed":"改正后的句子。","why":"错在哪里，一句话。"}}]
}}

Requirements:
- choice: exactly {n_a} items. In each sentence the place after "_______（　　）" is where the tested item goes; write the sentence so exactly one option is correct and the other three are classic near-misses (wrong nuance, wrong collocation, wrong position).
- fixes: exactly {n_b} sentences, each with exactly ONE typical HSK-4/5-stage error (word misuse, wrong order, missing complements; do NOT use exotic errors).
- All simplified characters; explanations {GLOSS['english']}."""


def zh_dictation(words, n):
    wl = "、".join(words)
    return f"""You prepare a 汉字听写 (read pinyin → student writes characters) exercise.

Use ONLY these target words (feel free to add normal HSK 1–4 supporting words): {wl}

Return exactly this JSON: {{"items":[{{"zh":"汉字句子。","pinyin":"Zhàngyu tǐng yǒuyìsi (tone-marked pinyin for the whole sentence, word spaces kept)","gloss":"short English meaning of the sentence"}}]}}

Requirements:
- Exactly {n} natural sentences, 12–22 Chinese characters each, each containing one or two of the target words, varied sentence patterns.
- pinyin: complete tone-marked pinyin matching the sentence word for word."""


def zh_translation(words, n):
    return f"""You prepare a translation section for a Chinese worksheet (student writes Chinese on paper).

Use ONLY these target words — every sentence must contain exactly one of them: {"、".join(words)}

Return exactly this JSON: {{"items":[{{"en":"English sentence to translate","zh":"model Chinese translation"}}]}}

Requirements:
- Exactly {n} items, English sentences 8–18 words, everyday academic/workplace register, no idioms that don't translate.
- zh: correct HSK-4/5-level model translation using the required word."""


# ------------------------------------------------------------------ English

def en_reading(topic, rng, n_mc=6):
    angle = rng.choice(["through economics", "through psychology research", "with light scepticism about a trend",
                        "through an institutional/policy lens", "as a cultural phenomenon"])
    return f"""Write ONE reading exercise for an adult learner targeting CEFR C2 (IELTS Reading 8+).

Topic: {topic}. Treat it {angle}. Register: serious magazine prose (think The Economist): precise verbs, varied clause structure, one aphoristic sentence allowed, zero AI-cliché filler (never "delve", "tapestry", "in today's fast-paced world", "moreover" spam).

Return exactly this JSON: {{
 "title": "",
 "passage": "Paragraph one.\\n\\nParagraph two. …",
 "glosses": [{{"word":"","meaning":"one-line natural gloss"}}],
 "questions": [{{"q":"","options":["","","",""],"answer":"B","why":"one-sentence justification"}}],
 "opens": [{{"q":"Explain/summarise … in your own words, no more than 30 words.","model":"model paraphrase"}}]
}}

Requirements:
- passage: 4 paragraphs, 380–460 words, genuinely C2 (specific nouns, collocation-dense, subordinate structure) but nothing a strong C1 reader can't follow.
- glosses: 5–7 of the most unusual words from the passage with short natural glosses.
- questions: exactly {n_mc} four-option items — global understanding, detail, inference, vocabulary in context, writer's stance, and one "function of a sentence/paragraph" question. Exactly one correct option each.
- opens: 2 paraphrase/summary tasks of the IELTS "explain in your own words" kind, each with a model answer under 30 words that does NOT recycle the passage's wording."""


WRITING_QS = ["Some universities permit students to use AI tools freely in written assignments; others ban them outright. Discuss both views and give your own opinion.",
              "Many adults struggle to keep up hobbies they loved as children, while others turn hobbies into careers and lose the joy. Discuss both views and give your own opinion.",
              "Cities increasingly charge drivers to enter the centre. Some celebrate this; others see it as discriminatory. Discuss both views and give your own opinion.",
              "Companies now advertise 'unlimited holidays' instead of fixed leave. Does this protect workers' freedom or erode it? Discuss both views and give your own opinion.",
              "Public money spent on preserving minority languages is money well spent. To what extent do you agree?"]


def en_writing(rng, q=None):
    q = q or rng.choice(WRITING_QS)
    return f"""Prepare one IELTS Academic Writing Task 2 practice sheet.

Question: {q}

Return exactly this JSON: {{
 "prompt": "the IELTS prompt text (as given, may be lightly rephrased), stated as 'Write about the following topic: …'",
 "planning": {{
   "genre": "e.g. discussion essay / opinion essay",
   "contention": "the line the model essay will defend, one sharp sentence",
   "arguments": [{{"point":"paragraph thesis","develop":"2 sentences of concrete development (example, contrast, implication)"}}],
   "lexical_pack": [{{"chunk":"topic-specific collocation","gloss":"one-line gloss"}}],
   "scaffold": ["step 1 of a 4-step writing plan","step 2","step 3","step 4"]
 }},
 "key": {{
   "essay": "model essay of 270–320 words, band 8+",
   "checklist": ["4 concrete things the student should check in their own draft","…"],
   "band_notes": "2–3 sentences on exactly which moves push this essay to band 8"
 }}}}

Requirements:
- arguments: exactly 3 body-paragraph plans; development must be concrete (numbers, mechanisms, named counter-arguments), never "this is important because it matters".
- lexical_pack: 8–10 chunks that a C1 writer would NOT think of spontaneously — precise collocations, nominalisations, hedges.
- essay: cohesive but not formulaic; do not begin both paragraphs "Firstly/Secondly"; use at least 6 chunks from the lexical pack."""


UPGRADE_FIELDS = ["workplace and management", "climate and environment", "science news reporting",
                  "education and universities", "media, information and persuasion", "cities and transport"]


def en_upgrade(rng, flavor=None):
    flavor = flavor or rng.choice(UPGRADE_FIELDS)
    return f"""Create ONE 'upgrade your lexicon' worksheet at CEFR C1→C2. Semantic field for this sheet: {flavor}.

Return exactly this JSON: {{"items":[ … ]}} — a list of EXACTLY 38 objects CONCATENATED in this order:
 1) 10 objects {{"basic":"simple word a student would use","upgraded":"precise C2 alternative","note":"one-line usage note with a tiny in-context example"}};
 2) 10 objects {{"kind":"collocation","gap":"sentence with a blank ___ where an exact collocation belongs","answer":"the collocation","note":"one-line note on why this partner and not the close rival"}};
 3) 5 objects {{"informal":"a chatty sentence (contractions, vague words)","academic":"same idea in academic register (nominalisation, hedging)","note":"one line naming the register moves"}};
 4) 3 objects {{"kind":"marker","gap":"sentence where ___ replaces a naive 'but'/'because'/'so'","answer":"advanced discourse marker","note":"one-line nuance note"}};
 5) 10 objects {{"kind":"phrasal","gap":"sentence with a blank ___ testing a phrasal verb or preposition from this semantic field","answer":"","note":""}}

Rules:
- "upgraded" must be genuinely more precise or formal — never exotic, obsolete or wrong-register.
- Every collocation is given with its exact preposition/partner.
- All sentences original; no two items reuse the same target word.
- Every note is one line, plain English."""


ERROR_ARENAS = ["news reports", "business emails", "popular-science articles", "university seminar talk"]


def en_errors(rng, n=12, arena=None):
    arena = arena or rng.choice(ERROR_ARENAS)
    return f"""Create ONE 'find and fix the error' worksheet for a strong C1 learner (IELTS 7). Sentences are drafted {arena} style.

Return exactly this JSON: {{"items":[{{"bad":"sentence with exactly one error","fixed":"corrected sentence","label":"error type in 3-6 words","why":"one-line explanation"}}]}}

Requirements:
- Exactly {n} items. Each bad sentence contains EXACTLY ONE error: vary among subject–verb agreement, articles, word choice/collocation, tense/aspect, word order, dangling modifier, register slip, comma splice, preposition misuse.
- The error should be subtle enough that a 7.0 reader hesitates (no misspellings, no obviously broken grammar).
- label uses standard terminology. why is one clear line."""


SPEAKING_CUES = ["Describe a skill you learned mostly on your own.",
                 "Describe a time you had to explain something complicated to a child.",
                 "Describe a piece of old technology that you still miss.",
                 "Describe a place in your city that has changed more than you expected.",
                 "Describe a decision you made slowly and why it took so long."]


def en_speaking(rng, part2=None):
    part2 = part2 or rng.choice(SPEAKING_CUES)
    return f"""Create ONE IELTS Speaking practice sheet (printable cue card). Part 2 cue: "{part2}".

Return exactly this JSON: {{
 "task": "one-line setup for the exercise (e.g. speak 2 minutes, record yourself)",
 "cue": {{"main":"the full Part 2 task sentence","prompts":[] }},
 "part3": [{{"q":"Part 3 question","probe":"one natural follow-up the examiner could ask"}}],
 "chunks": [{{"chunk":"useful spoken chunk","gloss":"one-line gloss"}}],
 "note": "2 sentences of strategy advice"
}}

IMPORTANT: "cue.prompts" holds exactly 5 short bullet prompts to expand on about the topic (what/when/why/how it affected you).
- part3: exactly 5 abstract Part 3 questions in the same theme, with follow-ups.
- chunks: 8–10 spoken-style chunks a 6.5 speaker doesn't use yet (hedges, signposting, vivid collocations); gloss each."""


# ------------------------------------------------------------------ Math

def math_lesson(topic, n=8):
    return f"""Write ONE printable math lesson sheet on: {topic}.

Target level: strong high-school / university-admission (think CSCA or Chinese gaokao-lite; not olympiad).

Return exactly this JSON: {{
 "title": "",
 "summary": "2 sentences: what this sheet drills and why it matters",
 "theory": [{{"name":"definition/rule name","statement":"statement (HTML with <sup> and <sub> if needed)"}}],
 "worked": {{"problem":"fully stated exercise","steps":["line 1 of reasoning, HTML allowed","…"],"answer":"exact answer"}},
 "problems": [{{"text":"problem statement","answer":"exact answer","solution":["line 1 of solution","…"]}}]
}}

Requirements:
- theory: 3–5 compact blocks (definitions, the rule/theorem, one strategic remark about when to use it).
- worked: one fully reasoned example.
- problems: exactly {n} problems with strictly increasing difficulty — three standard, three medium, two genuinely tricky admission-level. Every problem must have a UNIQUE exact answer (a value, not 'varies').
- Each solution line is one reasoning step; keep it terse (no philosophy).
- Notation: plain Unicode operators (· − ≤ ≥ √ π) and <sup>/<sub> HTML for powers/indices; NEVER LaTeX."""
def math_drill(topic, n=16):
    return f"""Create ONE quick-drill sheet on: {topic}.

Return exactly this JSON: {{"title":"Quick drills — {topic}","items":[{{"text":"short task, HTML <sup>/<sub> allowed","answer":"exact short answer"}}]}}

Requirements:
- Exactly {n} items, each answerable in under 90 seconds with paper and pen.
- Mix difficulty: about half routine computation, half requiring one clever observation.
- Every answer is exact (integers, reduced fractions, radicals); no decimals unless the question forces them."""


# ------------------------------------------------------------------ Technical (English-medium)

def tech_reading(topic, rng, n_mc=5):
    depth = rng.choice(["with careful first-principles reasoning", "as an engineering trade-off survey",
                        "through one concrete walkthrough example"])
    return f"""Write ONE technical reading exercise in English at CEFR C1–C2 for a university science student.

Topic: {topic}. Treat it {depth}. Prose should read like a good systems-engineering column: dense with terms but no marketing fluff.

Return exactly this JSON: {{
 "title": "",
 "passage": "…\\n\\n…  (4 paragraphs, 360–450 words)",
 "glossary": [{{"term":"","gloss":"one-line definition"}}],
 "questions": [{{"q":"","options":["","","",""],"answer":"B","why":"one line"}}],
 "opens": [{{"q":"explain/apply question","model":"model answer, 2 sentences"}}]
}}

Requirements:
- glossary: 8 terms a student may not know, defined in one line each.
- questions: exactly {n_mc} four-option comprehension items (mechanism, detail, inference, purpose).
- opens: 2 questions that make the student APPLY the mechanism to a new situation."""


# ------------------------------------------------------------------ vocab bank

def bank_build(n, gloss):
    return f"""List {n} vocabulary words for an adult learner preparing for HSK 5 (simplified characters).

Return ONLY a JSON array of objects: [{{"word":"","pinyin":"tone-marked","level":"HSK5","meaning":"short meaning {gloss}","example":"自然例句（8–20字）"}}]

Rules:
- Real, high-frequency HSK-5 words (abstract verbs, nouns for opinions/society/work/academia); NOT single characters, NOT proper nouns, NOT words already in HSK 1–4 core.
- No duplicates; each example sentence is natural and self-contained."""
