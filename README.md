# hanyu 汉语 — print-your-own textbook worksheets

A CLI that generates **print-ready worksheet PDFs** with AI-written content, typeset
like a real textbook. The whole point is paper: download → print → pen.

```
汉  随手写 · 田字格          Handwriting grid · HSK 5 words        2026-12-03
────────────────────────────────────────────────────────────────────────────
姓名 / Name ________   日期 / Date ________   得分 / Score ___ / ___
```

## Subjects & sheet kinds

| Subject | Kinds |
|---|---|
| **汉语** (HSK 4 → 5) | `handwriting` 田字格 · `reading` 阅读理解 · `cloze` 选词填空 · `grammar` 语法+病句 · `vocab-test` 词汇测验 · `dictation` 看拼音写汉字 |
| **English** (C1 → C2, IELTS-flavoured) | `reading` C2 passage · `writing-task2` Task 2 + planner · `vocab-upgrade` C1→C2 drills · `error-hunt` find & fix · `speaking-card` Part 2/3 cue card |
| **Math** (admission/CSCA level) | `lesson` mini-lesson + 8-problem ramp · `drill` 16 quick items |
| **Technical** (English medium) | `reading` CS/systems passages with glossary |

Every generation also writes an **`_KEY.pdf`** with answers, explanations and model
answers. Answer keys are separate files so you can print the practice sheets without
the solutions staring at you.

## Setup

The project keeps its deps in a local venv (`.venv/`) — you don't need to activate it:
`python3 hanyu.py …` detects the missing WeasyPrint and re-runs itself under the venv
automatically. (`source .venv/bin/activate` also works if you prefer, e.g. to use
`models` from any directory.)

```bash
export OLLAMA_API_KEY="oz_..."           # from https://ollama.com/settings/keys
# or put it in a .env file next to this README:  OLLAMA_API_KEY=oz_...
```

No key yet? Try the offline demo first:

```bash
python hanyu.py sample      # 5 typeset sample sheets rendered from built-in fixtures
```

## Usage

```bash
python hanyu.py list                      # all subjects × kinds
python hanyu.py models                    # what your key can call
python hanyu.py bank build 120            # build the cached HSK5 vocab bank (one time)

python hanyu.py make chinese reading      # one worksheet + its _KEY.pdf → worksheets/
python hanyu.py make chinese handwriting --n 8
python hanyu.py make english writing-task2
python hanyu.py make math lesson
python hanyu.py make technical reading

python hanyu.py week                      # Mon–Fri plan page + 15 sheets + keys
python hanyu.py week --plan-only          # just the plan page, no key needed
```

Sheets land in `worksheets/` (a `week-YYYY-MM-DD/` folder for `week`). Each run picks
a fresh topic, so two runs never give the same sheet. The vocab bank (`cache/`) is
built once and reused so word-heavy sheets don't burn credits re-generating lists.

## Config — `config.toml`

- `[gloss] language = "english"` — switch to `"russian"` for Russian glosses on
  Chinese vocab.
- `[api] model` — empty = auto-picked from `/api/tags` (cached in `cache/model.txt`;
  delete that file to re-pick). Override any run with `--model qwen3:…`.
- `[week]` — per-subject rotation used by `week`.

## How it works

1. `prompts.py` builds a subject-specific prompt demanding one JSON value with exact counts.
2. Ollama Cloud (`https://ollama.com/api`) answers; **cloud has no structured outputs**,
   so `validate.py` checks shape/content and a repair loop re-asks with the error list
   (3 attempts). 429/502 get `Retry-After`-aware retries.
3. `render.py` typesets the validated data into HTML/CSS and produces PDF via WeasyPrint.
4. Word-heavy sheets (handwriting / vocab-test / dictation) draw from the local vocab
   bank and skip recently-used words (`cache/recent_*.json`).

## Files

```
hanyu.py    CLI        prompts.py   prompt builders   validate.py  JSON checks + repair data
ollamaio.py cloud API  bank.py      vocab bank        sheets.py    kind registry + layouts
render.py   CSS/PDF    samples.py   offline fixtures  config.toml  your knobs
assets/fonts           Noto Sans/Serif SC (OFL, downloaded) — the textbook look
```

## Notes

- Fonts are Noto Sans SC / Noto Serif SC under the SIL OFL licence; they ship inside
  this folder on purpose so the PDFs look identical on every machine.
- Credits: check `GET /api/balance` or ollama.com. A week pack ≈ 15 generations.
- If a render ever looks wrong, regenerate — topic and model both vary per run.
