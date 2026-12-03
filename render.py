"""HTML assembly + WeasyPrint PDF rendering. All typography knobs live in CSS."""
import datetime
import html
import os

from weasyprint import HTML
from weasyprint.text.fonts import FontConfiguration

ROOT = os.path.dirname(os.path.abspath(__file__))

ACCENTS = {"chinese": "#9e2b1e", "english": "#1f3a5f", "math": "#3a3a3a", "technical": "#2f5b4f"}
SEALS = {"chinese": "汉", "english": "EN", "math": "∑", "technical": "CS"}

CSS = """
@font-face{font-family:NotoSerifSC;font-weight:400;src:url("assets/fonts/NotoSerifSC-Regular.otf")}
@font-face{font-family:NotoSerifSC;font-weight:700;src:url("assets/fonts/NotoSerifSC-Bold.otf")}
@font-face{font-family:NotoSansSC;font-weight:400;src:url("assets/fonts/NotoSansSC-Regular.otf")}
@font-face{font-family:NotoSansSC;font-weight:700;src:url("assets/fonts/NotoSansSC-Bold.otf")}
@page{size:A4;margin:15mm 16mm 15mm 16mm;
  @bottom-center{content:counter(page)" / "counter(pages);font-family:NotoSansSC;font-size:8pt;color:#a49e92}}
body{font-family:NotoSerifSC,serif;font-size:10.5pt;line-height:1.75;color:#191714;margin:0}
.sans{font-family:NotoSansSC,sans-serif}
/* ---- sheet head ---- */
.shead{margin-bottom:2.5mm}
table.shtab{width:100%;border-collapse:collapse}
.shtab .sealtd{width:11mm;height:10.5mm;border-radius:1.6mm;color:#fff;font-family:NotoSansSC;
  font-weight:700;font-size:15pt;text-align:center;vertical-align:middle}
.shtab .subjtd{font-family:NotoSansSC;font-weight:700;font-size:14.5pt;padding-left:3mm;
  letter-spacing:.4pt;color:#191714;vertical-align:middle}
.shtab .klabtd{text-align:right;font-family:NotoSansSC;font-size:10pt;color:#5f594e;vertical-align:middle}
.shtab .klabtd b{font-size:11.5pt;color:#191714}
.drule{border-top:1.7pt solid #191714;border-bottom:.4pt solid #191714;height:.8mm;margin:2mm 0}
.inforow{font-family:NotoSansSC;font-size:9.5pt;color:#57503f;margin-bottom:4mm}
.inforow span{margin-right:8mm}
.fill{display:inline-block;width:20mm;height:3.2mm;border-bottom:.5pt solid #6a655c}
.fill-s{display:inline-block;width:9mm;height:3.2mm;border-bottom:.5pt solid #6a655c}
.foot{margin-top:5mm;font-family:NotoSansSC;font-size:7.5pt;color:#b3a999;text-align:right}
/* ---- section heads ---- */
h2.sec{font-family:NotoSansSC;font-weight:700;font-size:11.5pt;line-height:1.5;margin:5.5mm 0 2.5mm;
  border-left:2.6mm solid #9e2b1e;padding-left:2.4mm}
h2.sec .en{font-weight:400;font-size:9pt;color:#6b655c;margin-left:2mm}
.acc-english h2.sec{border-color:#1f3a5f}
.acc-math h2.sec{border-color:#3a3a3a}
.acc-technical h2.sec{border-color:#2f5b4f}
.acc-chinese h2.sec{border-color:#9e2b1e}
/* ---- passage ---- */
.ttl{font-weight:700;font-size:12.5pt;margin:1mm 0 2.5mm}
.passage p{text-indent:2em;margin:0 0 1.6mm;text-align:justify}
.passage.indent0 p{text-indent:0}
/* ---- glossary box ---- */
table.gl{width:100%;border:1pt solid #191714;border-collapse:collapse;margin:2mm 0 3mm;font-size:9.5pt;line-height:1.55}
table.gl th{font-family:NotoSansSC;font-weight:700;background:#f3efe6;border:.5pt solid #191714;padding:1.2mm 2mm;text-align:left}
table.gl td{border:.5pt solid #8f8a80;padding:1.2mm 2mm}
table.gl td.w{white-space:nowrap}
.py{color:#7a5c33}
/* ---- multiple choice ---- */
.mc{margin:2.5mm 0}
.mcq{margin-bottom:1.2mm}
.mcq .n{font-family:NotoSansSC;font-weight:700;margin-right:1.5mm}
.opt{margin:0 0 .9mm 5mm;color:#191714}
.opt .L{font-family:NotoSansSC;font-weight:700;margin-right:1.5mm}
.two .opt{display:inline-block;width:47%;margin-right:2%}
/* ---- writing lines ---- */
.wl{height:6.8mm;border-bottom:.5pt solid #b7ad9e}
.wls{height:8.5mm;border-bottom:.5pt solid #b7ad9e}
.keep{page-break-inside:avoid}
.pb{page-break-before:always}
/* ---- 田字格 ---- */
.ww{margin:0 0 1mm}
.ww .w{font-weight:700;font-size:15pt;margin-right:3mm}
.ww .py{font-size:11pt;margin-right:3mm}
.ww .mn{font-size:9.5pt;color:#6b655c}
.ww .ex{display:block;font-size:9pt;color:#6b655c;margin-bottom:.6mm}
.tzrow{margin:.6mm 0 3mm}
.tz{width:12.6mm;height:12.6mm;border:1pt solid #98948c;margin:0 1.1mm 1.1mm 0;display:inline-block;position:relative;overflow:hidden}
.tz .gv{position:absolute;left:6.3mm;top:0;bottom:0;width:0;border-left:.4pt dashed #d0cabd}
.tz .gh{position:absolute;top:6.3mm;left:0;right:0;height:0;border-top:.4pt dashed #d0cabd}
.tz .trace{position:absolute;left:0;top:0;width:12.6mm;height:12.6mm;line-height:12.6mm;text-align:center;font-size:23pt;color:#dad4c7}
/* ---- math ---- */
.theory{margin:2.2mm 0;padding:1.8mm 3mm;border-left:1.2pt solid #3a3a3a;background:#faf8f3}
.theory .th-name{font-family:NotoSansSC;font-weight:700;font-size:10pt}
.workedx{border:1pt solid #3a3a3a;padding:2.2mm 3mm;margin:2mm 0 3mm}
.workedx .lbl,.prob .lbl{font-family:NotoSansSC;font-weight:700;font-size:9.5pt;letter-spacing:.3pt}
.steps{margin:1mm 0 0;padding-left:5mm}
.steps li{margin:.7mm 0}
.space{border:.4pt dashed #cbbfae;height:24mm;margin:1.5mm 0 3mm}
/* ---- answer key ---- */
table.khead{width:100%;border:1pt solid #191714;border-collapse:collapse;background:#f7f3ea;
  margin:0 0 4mm;font-family:NotoSansSC}
table.khead .k1td{font-weight:700;font-size:13pt;padding:2mm 3mm}
table.khead .k2td{text-align:right;font-size:9.5pt;color:#5f594e;padding-right:3mm}
.why{font-size:9pt;color:#6b655c;margin:0 0 1.2mm 5mm}
.bigletter{font-family:NotoSansSC;font-weight:700}
table.anskey{border-collapse:collapse;margin:1.5mm 0 3mm}
table.anskey th{border:.5pt solid #8f8a80;padding:1.2mm 2.6mm;font-size:9pt;font-family:NotoSansSC;background:#f7f3ea}
table.anskey td{border:.5pt solid #8f8a80;padding:1.4mm 2.6mm;font-size:10pt}
table.anskey td.b{font-family:NotoSansSC;font-weight:700;font-size:12pt;text-align:center;background:#f7f3ea}
.essay{column-count:2;column-gap:7mm;column-rule:.4pt solid #8f8a80;text-align:justify}
.cbox{display:inline-block;width:3.2mm;height:3.2mm;border:.8pt solid #191714;margin-right:2.2mm;vertical-align:-.2mm}
.tag{display:inline-block;background:#f3efe6;border:.4pt solid #b7ad9e;border-radius:2mm;padding:.1mm 2mm;font-size:8.5pt;font-family:NotoSansSC;color:#3d382e;margin-right:2mm}
.small{font-size:9pt;color:#6b655c}
"""

FOOT_TXT = "hanyu · printed to be solved on paper"


def esc(s):
    """Normalise model text: unescape entities, re-escape, keep whitelisted tags."""
    s = str(s)
    for a, b in (("&gt;", ">"), ("&lt;", "<"), ("&quot;", '"'),
                 ("&#39;", "'"), ("&apos;", "'"), ("&nbsp;", " "), ("&amp;", "&")):
        s = s.replace(a, b)
    s = html.escape(s, quote=False)
    for t in ("sup", "sub", "b", "i"):
        s = s.replace(f"&lt;{t}&gt;", f"<{t}>").replace(f"&lt;/{t}&gt;", f"</{t}>")
    return s


def shead(subject, kind_zh, kind_en, date=None):
    d = date or datetime.date.today().isoformat()
    return (f'<table class="shtab"><tr>'
            f'<td class="sealtd" style="background:{ACCENTS[subject]}">{SEALS[subject]}</td>'
            f'<td class="subjtd">{esc(kind_zh)}</td>'
            f'<td class="klabtd"><b>{esc(kind_en)}</b> · {d}</td></tr></table>'
            f'<div class="drule"></div>'
            f'<div class="inforow"><span>姓名 / Name <span class="fill"></span></span>'
            f'<span>日期 / Date <span class="fill"></span></span>'
            f'<span>得分 / Score <span class="fill-s"></span> / <span class="fill-s"></span></span></div>')


def key_banner():
    return ('<table class="khead"><tr><td class="k1td">参考答案 · ANSWER KEY</td>'
            '<td class="k2td">先独立完成，再核对 · check only after attempting</td></tr></table>')


# ------------------------------------------------------------------ building blocks

def sec(zh, en=""):
    en_html = f'<span class="en">{esc(en)}</span>' if en else ""
    return f'<h2 class="sec">{esc(zh)}{en_html}</h2>'


def glossbox(items, headers=("词语", "拼音", "意义"), pinyin=False):
    rows = "".join(
        f'<tr><td class="w">{esc(it.get("word") or it.get("chunk") or it.get("term") or "")}</td>'
        + (f'<td class="w py">{esc(it["pinyin"])}</td>' if pinyin else "")
        + f'<td>{esc(it.get("meaning") or it.get("gloss") or "")}</td></tr>'
        for it in items)
    head = "".join(f"<th>{esc(h)}</th>" for h in headers)
    return f'<table class="gl"><tr>{head}</tr>{rows}</table>'


def mc_block(num, q, options, two=False):
    letters = "ABCD"
    opts = "".join(f'<div class="opt"><span class="L">{letters[i]}.</span>{esc(o)}</div>'
                   for i, o in enumerate(options))
    cls = "mc two" if two else "mc"
    return (f'<div class="{cls}"><div class="mcq"><span class="n">{num}.</span>{esc(q)}</div>'
            f"{opts}</div>")


def mc_answers(mc_list):
    tds = "".join(f'<td class="b">{esc(m["answer"])}</td>' for m in mc_list)
    nums = "".join(f"<td>{i + 1}</td>" for i in range(len(mc_list)))
    return (f'<table class="anskey"><tr><th>№</th>{nums}</tr>'
            f"<tr><th>答案</th>{tds}</tr></table>")


def explain_list(mc_list):
    return "".join(f'<p class="why"><span class="bigletter">{i + 1}.</span> ({esc(m["answer"])}) '
                   f'{esc(m["why"])}</p>' for i, m in enumerate(mc_list))


def writelines(n, tall=False):
    return "".join(f'<div class="{"wls" if tall else "wl"}"></div>' for _ in range(n))


def tian_row(n_boxes, word="", trace=0):
    """A row of 田字格 boxes; the first `trace` boxes show the word's characters in grey."""
    cells = []
    for i in range(n_boxes):
        ch = word[i % len(word)] if (word and trace and i < trace) else ""
        cells.append(f'<span class="tz"><span class="gv"></span><span class="gh"></span>'
                     + (f'<span class="trace">{esc(ch)}</span>' if ch else "") + "</span>")
    return f'<div class="tzrow">{"".join(cells)}</div>'


def paragraphed(text):
    return "".join(f"<p>{esc(p.strip())}</p>" for p in str(text).split("\n") if p.strip())


# ------------------------------------------------------------------ documents

def make_docs(subject, kind_zh, kind_en, body, key_body=None, date=None):
    """Returns (sheet_doc_html, key_doc_html|None)."""
    def doc(b, is_key=False):
        banner = key_banner() if is_key else ""
        return ("<!doctype html><html><head><meta charset='utf-8'>"
                f"<style>{CSS}</style></head><body class='acc-{subject}'>"
                + ("" if is_key else shead(subject, kind_zh, kind_en, date))
                + banner + b
                + f'<div class="foot">{FOOT_TXT}</div></body></html>')
    return doc(body), (doc(key_body, True) if key_body else None)


def write_docs(docs, out_prefix):
    """docs = (sheet_doc, key_doc|None) from make_docs(). Returns list of paths."""
    body, key = docs
    paths = [out_prefix + ".pdf"]
    HTML(string=body, base_url=ROOT).write_pdf(out_prefix + ".pdf", font_config=FontConfiguration())
    if key is not None:
        HTML(string=key, base_url=ROOT).write_pdf(out_prefix + "_KEY.pdf", font_config=FontConfiguration())
        paths.append(out_prefix + "_KEY.pdf")
    return paths
