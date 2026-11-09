# -*- coding: utf-8 -*-
"""경매공매용어집.md -> 인쇄용 HTML -> (headless Chrome) PDF"""
import re, html, pathlib

SRC = pathlib.Path("경매공매용어집.md")
OUT_HTML = pathlib.Path("경매공매용어집.print.html")

lines = SRC.read_text(encoding="utf-8").splitlines()

FIELD_ICONS = {
    "정의": "📌",
    "실무 해설": "🔎",
    "낙찰 활용 팁": "💡",
    "관련 법령": "⚖️",
    "파악하는 방법": "🧭",
}

def inline(t: str) -> str:
    t = html.escape(t)
    # **bold**
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    # *italic* (single asterisk, after bold consumed the doubles)
    t = re.sub(r"\*(.+?)\*", r"<em>\1</em>", t)
    return t

def render_table(rows):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    out = ['<table class="ttbl">']
    header_done = False
    for r in cells:
        if all(c and set(c) <= set("-: ") for c in r):  # separator row
            continue
        if not header_done:
            out.append("<thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in r) + "</tr></thead><tbody>")
            header_done = True
            continue
        out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>")
    out.append("</tbody></table>")
    return "".join(out)

body = []
toc = []          # (chap_num, chap_title, [term,...])
cur_terms = None
title = "경매·공매 용어집"
intro = []

i = 0
n = len(lines)
term_counter = 0
chap_counter = 0

while i < n:
    line = lines[i].rstrip()
    if line.startswith("# ") and not line.startswith("## "):
        title = line[2:].strip()
        i += 1; continue
    if line.startswith("> "):
        intro.append(line[2:].strip())
        i += 1; continue
    if line.strip() == "---":
        i += 1; continue
    if line.startswith("## "):
        chap_counter += 1
        chap_title = line[3:].strip()
        anchor = f"chap{chap_counter}"
        cur_terms = []
        toc.append((chap_title, anchor, cur_terms))
        body.append(f'<h2 id="{anchor}" class="chapter">{inline(chap_title)}</h2>')
        i += 1; continue
    if line.startswith("### "):
        term_counter += 1
        term = line[4:].strip()
        anchor = f"t{term_counter}"
        if cur_terms is not None:
            cur_terms.append((term, anchor))
        body.append(f'<div class="term"><h3 id="{anchor}">{inline(term)}</h3>')
        # gather following field lines until blank/next heading/---
        i += 1
        parts = []          # mixed field <p> and <ul> list blocks
        in_list = False
        last_p_idx = None   # index in parts of the last <p> field (for continuations)
        while i < n:
            l = lines[i].rstrip()
            if l.startswith("#") or l.strip() == "---":
                break
            if l.strip() == "":
                i += 1; continue
            stripped = l.lstrip()
            # markdown bullet list item -> full-width list, not squeezed into a field column
            if stripped.startswith("- "):
                if not in_list:
                    parts.append('<ul class="sublist">'); in_list = True
                item = stripped[2:].strip()
                parts.append(f'<li>{inline(item)}</li>')
                i += 1; continue
            if in_list:
                parts.append('</ul>'); in_list = False
            m = re.match(r"^\*\*([^*]+)\*\*\s*[:：]?\s*(.*)$", l)
            if m:
                label = m.group(1).strip()
                val = m.group(2).strip()
                icon = FIELD_ICONS.get(label, "•")
                cls = {"정의":"def","실무 해설":"desc","낙찰 활용 팁":"tip","관련 법령":"law"}.get(label,"other")
                parts.append(
                    f'<p class="field {cls}"><span class="flabel">{icon} {html.escape(label)}</span>'
                    f'<span class="fval">{inline(val)}</span></p>'
                )
                last_p_idx = len(parts) - 1
            else:
                # standalone paragraph (e.g. an example/note after a list):
                # render full-width, do NOT cram into the previous field's value column
                parts.append(f'<p class="para">{inline(l)}</p>')
                last_p_idx = None
            i += 1
        if in_list:
            parts.append('</ul>')
        body.append("".join(parts))
        body.append("</div>")
        continue
    # chapter-level markdown table (e.g. ch.7 약칭 모음)
    if line.startswith("|"):
        tbl = []
        while i < n and lines[i].lstrip().startswith("|"):
            tbl.append(lines[i].strip()); i += 1
        body.append(render_table(tbl))
        continue
    # chapter-level standalone paragraph / closing note
    if line.strip():
        body.append(f'<p class="para note">{inline(line.strip())}</p>')
    i += 1

# Build TOC HTML
toc_html = ['<div class="toc"><h2 class="toc-h">목차</h2>']
for chap_title, anchor, terms in toc:
    toc_html.append(f'<div class="toc-chap"><a href="#{anchor}">{inline(chap_title)}</a></div>')
    if terms:
        toc_html.append('<div class="toc-terms">' +
            " · ".join(f'<a href="#{a}">{inline(t)}</a>' for t,a in terms) + "</div>")
toc_html.append("</div>")

intro_html = "".join(f"<p>{inline(x)}</p>" for x in intro)

CSS = """
@page { size: A4; margin: 18mm 16mm 20mm 16mm; }
* { box-sizing: border-box; }
body { font-family: "Malgun Gothic","맑은 고딕",-apple-system,sans-serif;
  color:#1f2937; line-height:1.62; font-size:10.5pt; margin:0; }
a { color:#1d4ed8; text-decoration:none; }
.cover { text-align:center; padding-top:70mm; page-break-after:always; }
.cover h1 { font-size:30pt; color:#0f172a; margin:0 0 10mm; letter-spacing:-1px; }
.cover .sub { color:#475569; font-size:11pt; max-width:150mm; margin:0 auto; text-align:left;
  background:#f8fafc; border:1px solid #e2e8f0; border-radius:10px; padding:8mm 10mm; }
.cover .sub p { margin:0 0 4mm; }
.cover .sub p:last-child { margin:0; }
.cover .meta { margin-top:14mm; color:#94a3b8; font-size:9pt; }
.toc { page-break-after:always; }
.toc-h, .toc-h2 { color:#0f172a; border-bottom:3px solid #0f172a; padding-bottom:3mm; }
.toc-chap { font-weight:700; font-size:11.5pt; margin:6mm 0 1.5mm; color:#0f172a; }
.toc-terms { font-size:8.7pt; color:#64748b; line-height:1.9; margin-bottom:2mm; }
.toc-terms a { color:#64748b; }
h2.chapter { font-size:16pt; color:#fff; background:#0f172a; padding:4mm 5mm;
  border-radius:8px; margin:0 0 6mm; page-break-before:always; page-break-after:avoid; }
.term { break-inside:auto; border:1px solid #e5e7eb; border-radius:9px;
  padding:4mm 5mm; margin:0 0 4mm; background:#fff; }
.term h3 { font-size:12.5pt; color:#0f172a; margin:0 0 2.5mm; padding-bottom:1.5mm;
  border-bottom:2px solid #3b82f6; break-after:avoid; }
.field { margin:0 0 1.8mm; display:flex; gap:2.5mm; align-items:baseline;
  break-inside:avoid; }
.flabel { flex:0 0 26mm; font-weight:700; font-size:9pt; }
.fval { flex:1; }
.field.def   .flabel { color:#0369a1; }
.field.def   { background:#f0f9ff; padding:1.5mm 2mm; border-radius:5px; }
.field.desc  .flabel { color:#334155; }
.field.tip   .flabel { color:#b45309; }
.field.tip   { background:#fffbeb; padding:1.5mm 2mm; border-radius:5px; }
.field.law   .flabel { color:#6d28d9; font-size:8.5pt; }
.field.law   .fval { font-size:9pt; color:#475569; }
.intro-note { color:#475569; font-size:9.5pt; }
.sublist { margin:1mm 0 2.5mm 5mm; padding:0 0 0 4mm; list-style:disc; }
.sublist li { margin:0 0 1.3mm; font-size:9.8pt; line-height:1.55; break-inside:avoid;
  padding-left:1mm; }
.sublist li strong { color:#0369a1; }
.para { margin:1.5mm 0 2mm; font-size:10pt; color:#374151; break-inside:avoid; }
.para.note { margin-top:6mm; font-size:9.5pt; color:#64748b; border-top:1px solid #e2e8f0;
  padding-top:3mm; }
.ttbl { width:100%; border-collapse:collapse; margin:6mm 0 4mm; font-size:9.8pt;
  break-inside:auto; }
.ttbl th { background:#0f172a; color:#fff; text-align:left; padding:2.5mm 3mm;
  font-size:9.5pt; }
.ttbl td { border:1px solid #e2e8f0; padding:2.3mm 3mm; vertical-align:top; }
.ttbl tbody tr:nth-child(even) { background:#f8fafc; }
.ttbl tr { break-inside:avoid; }
.ttbl td:first-child { font-weight:700; color:#0f172a; white-space:nowrap; }
"""

doc = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<title>{html.escape(title)}</title><style>{CSS}</style></head><body>
<div class="cover">
  <h1>{html.escape(title)}</h1>
  <div class="sub">{intro_html}</div>
  <div class="meta">부동산 경매·공매 실무 용어집 · {term_counter}개 용어 · {chap_counter}개 장</div>
</div>
{''.join(toc_html)}
{''.join(body)}
</body></html>"""

OUT_HTML.write_text(doc, encoding="utf-8")
print(f"HTML written: {OUT_HTML}  ({term_counter} terms, {chap_counter} chapters)")
