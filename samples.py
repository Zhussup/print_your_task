"""Offline demo: renders hand-written fixtures through the real layout code,
so you can see the textbook aesthetic before any API key exists."""
import os

import render
import sheets

ROOT = os.path.dirname(os.path.abspath(__file__))

ZH_READING = {
    "title": "数字时代的「慢生活」",
    "passage": ("近年来，随着互联网的普及，越来越多的年轻人觉得生活节奏越来越快。无论是在地铁上还是在餐厅里，人们总是"
                "低头看手机，仿佛只要慢一步，就会被时代抛弃。然而，最近在一些大城市出现了与此相反的现象：一部分年轻人"
                "开始追求「慢生活」，他们关掉手机通知，每周给自己留出半天时间，不接受任何信息的打扰。\n\n"
                "心理学专家指出，长期处于那种「随时在线」的状态，会让人产生心理负担，影响睡眠，甚至降低工作效率。适当"
                "的休息不但不会耽误工作，反而能使人恢复精力，提高创造力。于是，「数字排毒」的概念渐渐流行起来：人们在"
                "周末离开电子设备，去爬山、散步，面对面地与朋友交流。\n\n当然，也有不少人对此持怀疑态度。他们认为，在"
                "现代工作环境中，完全离开网络是不现实的，与其追求极端的方式，不如学会合理安排时间。这场关于「快与慢」"
                "的讨论，恰恰反映了当代人内心的矛盾：既想抓住时代带来的机会，又不想失去内心的安静。"),
    "glosses": [
        {"word": "普及", "pinyin": "pǔjí", "meaning": "to become widespread"},
        {"word": "仿佛", "pinyin": "fǎngfú", "meaning": "as if; as though"},
        {"word": "抛弃", "pinyin": "pāoqì", "meaning": "to abandon; to cast aside"},
        {"word": "负担", "pinyin": "fùdān", "meaning": "burden; load"},
        {"word": "恢复", "pinyin": "huīfù", "meaning": "to recover; to restore"},
        {"word": "极端", "pinyin": "jíduān", "meaning": "extreme"},
        {"word": "恰恰", "pinyin": "qiàqià", "meaning": "exactly; precisely"},
        {"word": "矛盾", "pinyin": "máodùn", "meaning": "contradiction; conflict"},
    ],
    "questions": [
        {"q": "很多年轻人为什么开始追求「慢生活」？",
         "options": ["他们不习惯使用手机", "长期「随时在线」造成了心理负担", "他们的工作越来越简单", "他们想搬到农村去住"],
         "answer": "B", "why": "第二段专家指出长期随时在线会产生心理负担，影响睡眠和效率。"},
        {"q": "文中「数字排毒」指的是什么？",
         "options": ["少生产电子产品", "周末离开电子设备去放松", "学习更新的网络技术", "把手机上的应用全部卸载"],
         "answer": "B", "why": "第二段定义：人们在周末离开电子设备，去爬山、散步、面对面交流。"},
        {"q": "根据短文，专家认为适当的休息会带来什么？",
         "options": ["耽误工作", "降低创造力", "使人恢复精力", "增加心理负担"],
         "answer": "C", "why": "「适当的休息不但不会耽误工作，反而能使人恢复精力，提高创造力」。"},
        {"q": "持怀疑态度的人认为应该怎么做？",
         "options": ["完全离开网络", "换一个工作环境", "学会合理安排时间", "关掉所有手机通知"],
         "answer": "C", "why": "他们建议「与其追求极端的方式，不如学会合理安排时间」。"},
        {"q": "短文最后一段说，这场讨论反映了什么？",
         "options": ["年轻人对科技完全没有信心", "两代人之间的矛盾", "机会与内心安静之间的矛盾", "快节奏的生活已经过时了"],
         "answer": "C", "why": "结尾句：「既想抓住时代带来的机会，又不想失去内心的安静」。"},
    ],
    "opens": [
        {"q": "你怎么看待「数字排毒」？结合短文，用一两句话说明你的理由。",
         "model": "参考：我认为适当远离手机是必要的，因为长期在线会带来心理负担；周末的「数字排毒」既能放松，也有助于恢复精力。"},
        {"q": "你平时用手机做什么？你的使用习惯健康吗？想怎么改进？",
         "model": "参考：我主要用手机查资料和与朋友交流。虽然很难完全「排毒」，但我至少可以在睡前把手机放远一点，限制使用时间。"},
    ],
}

HANDWRITING = {"words": [
    {"word": "普及", "pinyin": "pǔjí", "meaning": "to become widespread", "example": "智能手机在城市里已经非常普及。"},
    {"word": "仿佛", "pinyin": "fǎngfú", "meaning": "as if", "example": "他仿佛没有听见我说的话。"},
    {"word": "抛弃", "pinyin": "pāoqì", "meaning": "to abandon", "example": "他抛弃了原来的生活方式。"},
    {"word": "负担", "pinyin": "fùdān", "meaning": "burden", "example": "减轻学生的负担很重要。"},
    {"word": "恢复", "pinyin": "huīfù", "meaning": "to recover", "example": "休息以后，他恢复了精力。"},
    {"word": "矛盾", "pinyin": "máodùn", "meaning": "contradiction", "example": "这两个观点之间存在矛盾。"},
]}

EN_READING = {
    "title": "The Quiet Return of the Handwritten Note",
    "passage": ("Consider the curious career revival enjoyed by one of the oldest technologies in intellectual life: "
                "putting ink to paper. Between the arrival of the typewriter and the dominance of the smartphone, "
                "handwriting was demoted from the primary instrument of thought to a peripheral one — a grocery list, "
                "a birthday card, a signature. Yet over the past five years, stationery sales have grown steadily in "
                "markets saturated with screens, and among the most fashionable accessories at technology conferences, "
                "of all places, have been paper notebooks bound like fine books.\n\n"
                "The conventional explanation is aesthetic: paper is pleasant in a way pixels are not. This is true "
                "but insufficient. The more interesting explanation is cognitive. A growing body of research suggests "
                "that the very slowness of handwriting is its hidden virtue. Because we cannot transcribe a lecture "
                "word for word by pen, we are forced to compress, select and rephrase in real time — operations that "
                "correlate strongly with comprehension and retention. The keyboard invites a shallower strategy: "
                "capture everything first, understand later, understand never.\n\n"
                "Education systems have been slow to absorb the lesson. Tablets and laptops entered classrooms as "
                "inevitably as weather, and many institutions treated resistance to them as retrograde. But universities "
                "from Canada to the Netherlands have begun banning laptops not from nostalgia but from an unglamorous "
                "conclusion: students using devices to multi-task depress not only their own performance but also that "
                "of everyone seated behind them. If distraction is contagious, so is attention.\n\n"
                "Sceptics object that the evidence is correlational, that the instrument matters less than the discipline "
                "of the writer, that we risk mistaking one social class's preference for a universal good. They are right, "
                "up to a point. But the argument for paper was never that it is more efficient; it is that certain "
                "inefficiencies are load-bearing. In an economy that treats every instant of attention as an asset to be "
                "harvested, an instrument that permits nothing to be harvested may be the scarcest luxury of all."),
    "glosses": [
        {"word": "demoted", "meaning": "moved to a less important position"},
        {"word": "peripheral", "meaning": "on the edge; not central"},
        {"word": "transcribe", "meaning": "to write out speech word for word"},
        {"word": "correlational", "meaning": "showing a link without proving cause"},
        {"word": "retrograde", "meaning": "moving backwards; unreasonably old-fashioned"},
        {"word": "load-bearing", "meaning": "carrying essential weight; structurally necessary"},
        {"word": "harvested", "meaning": "collected for profit"},
    ],
    "questions": [
        {"q": "Between the typewriter and the smartphone, handwriting was…",
         "options": ["the primary instrument of thought", "a peripheral instrument",
                     "banned from classrooms", "a fashionable accessory"],
         "answer": "B", "why": "«demoted … to a peripheral one» — a grocery list, a birthday card, a signature."},
        {"q": "What does the writer claim is the «hidden virtue» of handwriting's slowness?",
         "options": ["It saves battery and paper", "It lets you copy lectures exactly",
                     "It forces compression and rephrasing, which deepen understanding",
                     "It makes notes look more elegant"],
         "answer": "C", "why": "«forced to compress, select and rephrase … correlate strongly with comprehension and retention»."},
        {"q": "Why have some universities banned laptops in class, according to the writer?",
         "options": ["Out of nostalgia for paper", "Because evidence showed multi-tasking harms neighbouring students too",
                     "To reduce electricity costs", "Because tablet makers failed to pay licensing fees"],
         "answer": "B", "why": "«an unglamorous conclusion … depress not only their own performance but also that of everyone seated behind them»."},
        {"q": "The line «If distraction is contagious, so is attention» suggests that…",
         "options": ["focused behaviour can also spread through a room", "distraction spreads faster than attention",
                     "attentive students isolate themselves", "professors cause both distraction and attention"],
         "answer": "A", "why": "If device use of one student harms others, the parallel implies one focused student can also lift the room."},
        {"q": "Which objection do the sceptics raise?",
         "options": ["Stationery firms paid for the studies", "Paper is more expensive than screens",
                     "The evidence is correlational and reflects a class preference",
                     "Handwriting harms the environment"],
         "answer": "C", "why": "«the evidence is correlational … mistaking one social class's preference for a universal good»."},
        {"q": "The writer means by «certain inefficiencies are load-bearing» that…",
         "options": ["paper mills must be subsidised", "inefficiency is always regrettable",
                     "some inefficient practices are exactly what makes the practice valuable",
                     "handwriting will soon be automated"],
         "answer": "C", "why": "the inefficiency is structural: it «bears weight» — paper's refusal to record us is its value."},
    ],
    "opens": [
        {"q": "Explain in your own words what the writer means by «an instrument that permits nothing to be harvested» (max 30 words).",
         "model": "Paper is rare because it cannot be mined for data or attention; its refusal to produce anything usable is precisely its worth."},
        {"q": "Summarise the cognitive argument for handwriting (paragraph 2) in one sentence that does not copy its wording.",
         "model": "Because writing by hand is slower than typing, the writer must summarise ideas while listening, and that mental work strengthens understanding and memory."},
    ],
}

EN_WRITING = {
    "prompt": "Write about the following topic: Some universities permit students to use AI tools freely in written assignments; "
              "others ban them outright. Discuss both views and give your own opinion.",
    "genre": "discussion essay",
    "contention": "Universities should ban AI where the finished text is the product, and openly integrate it where the aim is practice.",
    "arguments": [
        {"point": "Assignments are practice, not product.",
         "develop": "When a machine performs the central cognitive labour — constructing the argument — the practice quietly disappears, so the credential stops certifying anything."},
        {"point": "A blanket ban is crude and probably unenforceable.",
         "develop": "Detection tools are unreliable, false accusations fall hardest on innocents, and graduates will enter professions that expect fluency with these tools."},
        {"point": "The workable line separates process from product.",
         "develop": "Prohibit AI for drafting; allow it, with disclosure, for summarising sources and challenging the argument as a hostile reader."},
    ],
    "lexical_pack": [
        {"chunk": "intellectual labour", "gloss": "the thinking work a task exists to produce"},
        {"chunk": "formative work", "gloss": "work that trains the student rather than grades them"},
        {"chunk": "a blanket ban", "gloss": "a total prohibition without exceptions"},
        {"chunk": "unenforceable", "gloss": "impossible to apply in practice"},
        {"chunk": "false accusations", "gloss": "wrongly blaming someone"},
        {"chunk": "disclosed use", "gloss": "declaring openly that you used a tool"},
        {"chunk": "a demanding tutor", "gloss": "a tool that challenges rather than replaces you"},
        {"chunk": "a ghostwriter", "gloss": "someone who secretly writes in your name"},
        {"chunk": "devalue the credential", "gloss": "make the degree worth less"},
        {"chunk": "the act of composing thought", "gloss": "the process of building your own reasoning"},
    ],
    "scaffold": [
        "State the two views neutrally in your own words and commit to a contention in paragraph one.",
        "Give the view you will ultimately reject its strongest, fairest version before answering it.",
        "Present your position as a distinction (process vs product), not as an absolute rule.",
        "Close on consequences: what is lost if universities get this wrong — never restate the introduction.",
    ],
    "essay": ("Whether artificial intelligence belongs in the university essay is best treated not as a question of cheating but "
              "of purpose. Universities exist to develop a student's capacity to think, and an assignment is primarily practice, "
              "not product. When a machine performs the intellectual labour the task was designed to exercise — constructing an "
              "argument, weighing evidence, revising prose — the practice quietly disappears. Prohibiting AI in formative work is "
              "therefore not Luddism but a defence of what the degree certifies.\n\n"
              "That said, a blanket ban is crude and probably unenforceable. Detection tools are unreliable, and the consequences "
              "of false accusations fall hardest on innocents. More importantly, graduates will join professions in which fluency "
              "with these tools is expected; pretending they do not exist prepares students badly.\n\n"
              "The defensible line, then, distinguishes process from product. AI could be prohibited for drafting and allowed for "
              "later stages — summarising sources, checking grammar, interrogating the argument as a demanding tutor rather than a "
              "ghostwriter — with its use disclosed. Done this way, the essay remains the student's own intellectual work while the "
              "tool is kept out of the act of composing thought.\n\n"
              "My own view is that universities should ban AI where the assignment is assessed purely as a finished text, but openly "
              "integrate it into the process where the aim is learning itself. A degree earned by delegation certifies nothing, and an "
              "institution that tolerates it devalues the very credential it sells."),
    "checklist": [
        "Does every paragraph actually advance the contention, or merely describe the debate?",
        "Is each claim developed with a concrete mechanism or example, not a vague assertion of importance?",
        "Have you used at least six lexical-pack chunks naturally, not pasted?",
        "Could you defend every connective you chose — does 'therefore', 'however' name the real logical move?",
    ],
    "band_notes": "It commits in paragraph one, gives its strongest critic a fair hearing before answering, and closes on consequences "
                  "instead of restating. That progression of stance — concession, distinction, stake — is what moves an essay from band 7 to 8.",
}

MATH_LESSON = {
    "title": "Quadratic equations and the discriminant",
    "summary": "The discriminant tells you what kind of roots exist before you compute them. Eight problems make you apply it reflexively — "
               "most admission-level parameter questions are discriminant conditions in disguise.",
    "theory": [
        {"name": "Definition", "statement": "For ax<sup>2</sup> + bx + c = 0 (a ≠ 0), the discriminant is Δ = b<sup>2</sup> − 4ac."},
        {"name": "Nature of the roots", "statement": "Δ &gt; 0 → two distinct real roots; Δ = 0 → one repeated root x = −b/(2a); Δ &lt; 0 → no real roots."},
        {"name": "Quadratic formula", "statement": "x = (−b ± √Δ) / (2a) gives the exact real roots whenever Δ ≥ 0."},
        {"name": "Vieta's relations", "statement": "x<sub>1</sub> + x<sub>2</sub> = −b/a and x<sub>1</sub>·x<sub>2</sub> = c/a — "
                                                   "root sums and products without ever solving the equation."},
        {"name": "Strategy", "statement": "When a parameter k appears, translate the requirement ('equal roots', 'no real roots', 'two positive roots') "
                                          "into a condition on Δ first, then into an inequality or equation for k."},
    ],
    "worked": {
        "problem": "Solve 2x<sup>2</sup> − 5x + 2 = 0 exactly.",
        "steps": ["Δ = (−5)<sup>2</sup> − 4·2·2 = 25 − 16 = 9 &gt; 0 → two distinct real roots.",
                  "x = (5 ± √9)/(2·2) = (5 ± 3)/4.",
                  "x = 8/4 = 2 or x = 2/4 = 1/2."],
        "answer": "x = 2 or x = 1/2",
    },
    "problems": [
        {"text": "Solve x<sup>2</sup> − 5x + 6 = 0.", "answer": "x = 2 or x = 3",
         "solution": ["Factorise: (x − 2)(x − 3) = 0.", "Zero product property → x = 2 or x = 3."]},
        {"text": "Solve x<sup>2</sup> + 4x − 5 = 0.", "answer": "x = 1 or x = −5",
         "solution": ["Factorise: (x + 5)(x − 1) = 0.", "→ x = 1 or x = −5."]},
        {"text": "Find k for which x<sup>2</sup> + 6x + k = 0 has a repeated root.", "answer": "k = 9",
         "solution": ["Equal roots ⇔ Δ = 0.", "Δ = 36 − 4k = 0 → k = 9."]},
        {"text": "Without the formula, find the roots of 3x<sup>2</sup> − 7x + 2 = 0.", "answer": "x = 1/3 or x = 2",
         "solution": ["Vieta: x<sub>1</sub> + x<sub>2</sub> = 7/3, x<sub>1</sub>x<sub>2</sub> = 2/3.",
                      "Two numbers with sum 7/3 and product 2/3: 1/3 and 2."]},
        {"text": "Find all values of k for which x<sup>2</sup> − 2kx + (k + 3) = 0 has equal roots.", "answer": "k = (1 ± √13)/2",
         "solution": ["Equal roots ⇔ Δ = 0: 4k<sup>2</sup> − 4(k + 3) = 0.", "Divide by 4: k<sup>2</sup> − k − 3 = 0.",
                      "k = (1 ± √13)/2."]},
        {"text": "For which m does x<sup>2</sup> + mx + 1 = 0 have two distinct positive roots?", "answer": "m &lt; −2",
         "solution": ["Distinct real roots: m<sup>2</sup> − 4 &gt; 0 → m &gt; 2 or m &lt; −2.",
                      "Sum x<sub>1</sub> + x<sub>2</sub> = −m &gt; 0 → m &lt; 0.", "Intersect: m &lt; −2."]},
        {"text": "x<sup>2</sup> − 4x + 1 = 0 has roots x<sub>1</sub>, x<sub>2</sub>. Find x<sub>1</sub><sup>2</sup> + x<sub>2</sub><sup>2</sup> without solving.",
         "answer": "14",
         "solution": ["Vieta: sum = 4, product = 1.", "x<sub>1</sub><sup>2</sup> + x<sub>2</sub><sup>2</sup> = (x<sub>1</sub> + x<sub>2</sub>)<sup>2</sup> − 2x<sub>1</sub>x<sub>2</sub> = 16 − 2 = 14."]},
        {"text": "If a + b = 7 and ab = −8, find a<sup>3</sup> + b<sup>3</sup>.", "answer": "511",
         "solution": ["a<sup>3</sup> + b<sup>3</sup> = (a + b)<sup>3</sup> − 3ab(a + b).", "= 343 − 3(−8)(7) = 343 + 168 = 511."]},
    ],
}


def run():
    jobs = [
        ("chinese", "阅读理解 · sample", "Reading comprehension · HSK5", "reading", ZH_READING),
        ("chinese", "随手写 · 田字格", "Handwriting grid", "handwriting", HANDWRITING),
        ("english", "Reading — C2", "Reading comprehension", "reading", EN_READING),
        ("english", "Writing Task 2", "IELTS writing + planner", "writing-task2", EN_WRITING),
        ("math", "数学讲练", "Mini-lesson + problem set", "lesson", MATH_LESSON),
    ]
    render_fn = {"reading": lambda subj, d: (sheets.render_zh_reading(d) if subj == "chinese"
                                             else sheets.render_en_reading(d)),
                 "handwriting": lambda subj, d: sheets.render_handwriting(d),
                 "writing-task2": lambda subj, d: sheets.render_en_writing(d),
                 "lesson": lambda subj, d: sheets.render_math_lesson(d)}
    out_dir = os.path.join(ROOT, "worksheets", "samples")
    os.makedirs(out_dir, exist_ok=True)
    for subject, zh, en, kind, data in jobs:
        body, key = render_fn[kind](subject, data)
        path = os.path.join(out_dir, f"sample_{subject}_{kind.replace('-', '_')}")
        paths = render.write_docs(render.make_docs(subject, zh, en, body, key), path)
        for p in paths:
            print(f"  ✓ {os.path.relpath(p, ROOT)}")
    print("\nsamples ready in worksheets/samples/ — print them, or check with any PDF viewer.")
