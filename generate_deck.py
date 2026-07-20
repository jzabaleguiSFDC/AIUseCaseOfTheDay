#!/usr/bin/env python3
"""Render the normalized use-case JSON into a single self-contained HTML deck.

Styled after the Salesforce Corporate Template 2026 (palette + Arial + light
theme, extracted from the .pptx theme1.xml). The Salesforce cloud logo is
embedded as a base64 data URI so the deck stays a single shareable file.

Data step (Sheet -> usecases.json) is separate; this is the render step only.
Reads usecases.json + the logo PNG, writes deck.html. No external deps, no build.
"""
import base64
import html
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
DATA = HERE / "usecases.json"
LOGO = HERE / "Salesforce-Corporate-Logo-Cloud-RBG.png"
OUT = HERE / "deck.html"

URL_RE = re.compile(r"https?://[^\s<>\")]+")

# Small inline SVG flags — keep the deck a single self-contained file (no image deps).
FLAG_ES = (
    '<svg class="flag" viewBox="0 0 30 20" role="img" aria-label="Spain">'
    '<rect width="30" height="20" fill="#AA151B"/>'
    '<rect y="5" width="30" height="10" fill="#F1BF00"/></svg>'
)
FLAG_PT = (
    '<svg class="flag" viewBox="0 0 30 20" role="img" aria-label="Portugal">'
    '<rect width="30" height="20" fill="#DA291C"/>'
    '<rect width="12" height="20" fill="#046A38"/>'
    '<circle cx="12" cy="10" r="3.4" fill="none" stroke="#FFE000" stroke-width="1.2"/>'
    '<circle cx="12" cy="10" r="1.4" fill="#DA291C" stroke="#FFE000" stroke-width=".7"/></svg>'
)
FLAGS = f'<span class="flags">{FLAG_ES}{FLAG_PT}</span>'


def esc(s):
    """HTML-escape user-authored text."""
    return html.escape(s or "", quote=True)


def linkify(text):
    """Escape text, then turn bare URLs into safe anchor tags."""
    out, last = [], 0
    for m in URL_RE.finditer(text or ""):
        out.append(esc(text[last:m.start()]))
        url = m.group(0)
        out.append(f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(url)}</a>')
        last = m.end()
    out.append(esc(text[last:]))
    return "".join(out)


def multiline(text):
    """Escape + linkify, preserving newlines as <br>."""
    return "<br>".join(linkify(line) for line in (text or "").split("\n"))


def tag(label, cls=""):
    return f'<span class="tag {cls}">{esc(label)}</span>'


def field_block(label, value, *, multi=False):
    """Only emit a block when the optional value is present."""
    if not value or not str(value).strip():
        return ""
    body = multiline(value) if multi else linkify(value)
    return f'<div class="field"><div class="field-label">{esc(label)}</div><div class="field-body">{body}</div></div>'


def logo_data_uri():
    if not LOGO.exists():
        return ""
    b64 = base64.b64encode(LOGO.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def render_slide(uc, idx, total, logo):
    stage = uc.get("stage", "")
    tools = uc.get("tools", []) or []
    tool_tags = "".join(tag(t, "tag-tool") for t in tools if str(t).strip())
    stage_tag = tag(stage, "tag-stage") if stage else ""

    link = (uc.get("link") or "").strip()
    link_block = ""
    if link and link.lower().startswith("http"):
        link_block = (
            f'<div class="field"><div class="field-label">Result link</div>'
            f'<div class="field-body"><a class="result-link" href="{esc(link)}" '
            f'target="_blank" rel="noopener noreferrer">{esc(link)}</a></div></div>'
        )

    saved = (uc.get("timeSaved") or "").strip()
    saved_pill = f'<div class="saved-pill"><span class="saved-cap">Time saved</span><span class="saved-num">{esc(saved)}</span></div>' if saved else ""

    return f"""
    <section class="slide" data-idx="{idx}">
      <div class="slide-inner">
        <div class="slide-head">
          <div class="head-top">
            <div class="kicker">Practical AI Use Cases in CSG Iberia {FLAGS}</div>
            <img class="logo" src="{esc(logo)}" alt="Salesforce">
          </div>
          <h1>{esc(uc.get('title', 'Untitled use case'))}</h1>
          <div class="byline">Submitted by {esc(uc.get('submittedBy', ''))}</div>
          <div class="tags">{stage_tag}{tool_tags}</div>
        </div>
        <div class="slide-body">
          <div class="col-main">
            <div class="field"><div class="field-label">The use case</div>
              <div class="field-body">{multiline(uc.get('description', ''))}</div></div>
            {field_block("How anyone can do the same", uc.get("steps"), multi=True)}
          </div>
          <div class="col-side">
            {saved_pill}
            {field_block("Raw info fed to the AI", uc.get("inputs"), multi=True)}
            {field_block("Integrations (APIs / MCPs)", uc.get("integration"), multi=True)}
            {link_block}
          </div>
        </div>
        <div class="slide-foot"><span>Salesforce</span><span class="counter">{idx + 1} / {total}</span></div>
      </div>
    </section>"""


def render_cover(total, logo):
    return f"""
    <section class="slide cover" data-idx="cover">
      <div class="slide-inner cover-inner">
        <img class="cover-logo" src="{esc(logo)}" alt="Salesforce">
        <div class="cover-kicker">CSG Iberia {FLAGS}</div>
        <h1 class="cover-title">Practical AI Use Cases</h1>
        <p class="cover-sub">{total} real use cases from the team in Spain &amp; Portugal — the problem, the tools, and the time saved.</p>
        <div class="cover-hint">Use ← → or Space to navigate</div>
      </div>
    </section>"""


def render_intro(logo):
    return f"""
    <section class="slide intro" data-idx="intro">
      <div class="slide-inner">
        <div class="slide-head">
          <div class="head-top">
            <div class="kicker">Practical AI Use Cases in CSG Iberia {FLAGS}</div>
            <img class="logo" src="{esc(logo)}" alt="Salesforce">
          </div>
          <h1>Why this deck exists</h1>
          <div class="byline">Building AI Fluency across CSG Iberia</div>
        </div>
        <div class="slide-body intro-body">
          <div class="col-main">
            <div class="field"><div class="field-label">Our goal</div>
              <div class="field-body">In <strong>Spain &amp; Portugal</strong> we are actively fostering
              <strong>AI Fluency</strong> — helping every person in the team get comfortable using AI in their
              day-to-day work, learning from each other with concrete, practical examples rather than theory.</div></div>
            <div class="field"><div class="field-label">What you are looking at</div>
              <div class="field-body">This deck is <strong>one of the ways</strong> we do it: a living gallery of
              real use cases from the team. Each slide is a genuine problem someone solved with AI — the raw inputs,
              the tools, the steps, and the time it saved.</div></div>
          </div>
          <div class="col-side">
            <div class="field"><div class="field-label">How it works</div>
              <div class="field-body">A <strong>Slack workflow</strong> collects submissions from the team, they
              land in a Google Sheet, and this deck is <strong>generated automatically</strong> from those responses —
              so it keeps growing every time someone shares a new use case.</div></div>
            <div class="flow">
              <span class="flow-step">Slack workflow</span><span class="flow-arrow">&rarr;</span>
              <span class="flow-step">Google Sheet</span><span class="flow-arrow">&rarr;</span>
              <span class="flow-step">This deck</span>
            </div>
            <div class="field"><div class="field-label">Add yours</div>
              <div class="field-body">Solved something with AI? Submit it through the Slack workflow — it will show
              up here for the rest of the team.</div></div>
          </div>
        </div>
        <div class="slide-foot"><span>Salesforce</span><span class="counter">CSG Iberia</span></div>
      </div>
    </section>"""


def main():
    use_cases = json.loads(DATA.read_text(encoding="utf-8"))
    total = len(use_cases)
    logo = logo_data_uri()
    cover = render_cover(total, logo)
    intro = render_intro(logo)
    slides = "\n".join(render_slide(uc, i, total, logo) for i, uc in enumerate(use_cases))

    doc = (TEMPLATE
           .replace("__COVER__", cover)
           .replace("__INTRO__", intro)
           .replace("__SLIDES__", slides))
    OUT.write_text(doc, encoding="utf-8")
    print(f"Wrote {OUT} — cover + intro + {total} use-case slides")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AI Use Case of the Day — Salesforce</title>
<style>
  /* Palette + type extracted from Salesforce Corporate Template 2026 (theme1.xml) */
  :root {
    --navy:   #001E5B;  /* dk1 — primary ink */
    --blue:   #022AC0;  /* dk2 */
    --sky:    #00B3FF;  /* lt2 — brand cloud blue */
    --a1:     #90D0FE;  /* accent1 */
    --teal:   #04E1CB;  /* accent2 */
    --gold:   #FCC003;  /* accent3 */
    --pink:   #FF538A;  /* accent4 */
    --purple: #D17DFE;  /* accent5 */
    --pale:   #CFE9FE;  /* accent6 — light bg */
    --hlink:  #066AFE;
    --ink: var(--navy);
    --muted: #5a6b8c;
    --line: #d5e3f4;
    --card: #ffffff;
  }
  * { box-sizing: border-box; }
  html, body { margin: 0; height: 100%; }
  body {
    background:
      radial-gradient(900px 600px at 88% -10%, rgba(0,179,255,.22), transparent 60%),
      radial-gradient(1000px 700px at 5% 110%, rgba(209,125,254,.18), transparent 55%),
      var(--pale);
    color: var(--ink);
    font: 18px/1.6 Arial, Helvetica, "Segoe UI", sans-serif;
    overflow: hidden;
  }
  .deck { height: 100vh; width: 100vw; }
  /* Each slide centers a fixed 16:9 stage (matches the .pptx 18288000x10287000 EMU). */
  .slide { display: none; height: 100vh; width: 100vw; padding: 3vh 3vw; place-items: center; }
  .slide.active { display: grid; animation: fade .35s ease; }
  @keyframes fade { from { opacity: 0; transform: translateY(8px);} to { opacity: 1; transform: none; } }
  .slide-inner {
    aspect-ratio: 16 / 9;
    width: min(94vw, calc((100vh - 6vh) * 16 / 9));
    height: auto; max-height: calc(100vh - 6vh);
    background: var(--card);
    border: 1px solid var(--line); border-radius: 20px;
    box-shadow: 0 24px 70px rgba(0,30,91,.20);
    display: flex; flex-direction: column; overflow: hidden;
  }
  /* top brand bar */
  .slide-inner::before {
    content: ""; display: block; height: 6px;
    background: linear-gradient(90deg, var(--sky), var(--blue) 45%, var(--purple) 75%, var(--pink));
  }
  .slide-head { padding: 26px 46px 18px; border-bottom: 1px solid var(--line); }
  .head-top { display: flex; align-items: center; justify-content: space-between; }
  .kicker { color: var(--sky); font-size: 15px; letter-spacing: .16em; text-transform: uppercase; font-weight: 700; }
  .logo { height: 40px; width: auto; }
  h1 { margin: 12px 0 6px; font-size: clamp(26px, 3.2vw, 42px); line-height: 1.12; color: var(--navy); }
  .byline { color: var(--muted); font-size: 17px; }
  .tags { margin-top: 16px; display: flex; flex-wrap: wrap; gap: 10px; }
  .tag { font-size: 15px; padding: 6px 15px; border-radius: 999px; border: 1px solid var(--line); font-weight: 600; }
  .tag-stage { background: rgba(252,192,3,.16); border-color: rgba(252,192,3,.55); color: #8a6a00; }
  .tag-tool { background: rgba(0,179,255,.12); border-color: rgba(0,179,255,.45); color: var(--blue); }
  .slide-body { flex: 1; display: grid; grid-template-columns: 1.6fr 1fr; gap: 0; overflow: hidden; }
  .col-main { padding: 26px 46px; overflow: auto; }
  .col-side { padding: 26px 36px; overflow: auto; background: #f4f9ff; border-left: 1px solid var(--line); }
  .field { margin-bottom: 24px; }
  .field-label { font-size: 14px; letter-spacing: .1em; text-transform: uppercase; color: var(--sky); font-weight: 700; margin-bottom: 8px; }
  .field-body { font-size: 18px; line-height: 1.6; color: #223; word-wrap: break-word; }
  .field-body a { color: var(--hlink); }
  .result-link { color: var(--blue); font-weight: 600; }
  .saved-pill {
    display: flex; flex-direction: column; gap: 4px;
    background: linear-gradient(135deg, rgba(4,225,203,.18), rgba(0,179,255,.14));
    border: 1px solid rgba(4,225,203,.5); border-radius: 16px; padding: 18px 22px; margin-bottom: 26px;
  }
  .saved-cap { font-size: 13px; letter-spacing: .12em; text-transform: uppercase; color: var(--muted); font-weight: 700; }
  .saved-num { font-size: clamp(22px, 2.3vw, 30px); font-weight: 800; color: #017a6c; }
  .slide-foot {
    display: flex; align-items: center; justify-content: space-between;
    padding: 13px 46px; border-top: 1px solid var(--line);
    font-size: 14px; color: var(--muted); letter-spacing: .04em;
  }
  .slide-foot span:first-child { font-weight: 700; color: var(--navy); }
  /* cover */
  .cover-inner { align-items: center; justify-content: center; text-align: center; padding: 6vh 8vw; }
  .cover-logo { height: 84px; margin-bottom: 30px; }
  .cover-kicker { color: var(--sky); font-size: 18px; letter-spacing: .2em; text-transform: uppercase; font-weight: 700; display: inline-flex; align-items: center; }
  .cover-title { font-size: clamp(38px, 6vw, 72px); margin: 18px 0 14px; color: var(--navy); line-height: 1.06; }
  .cover-sub { font-size: clamp(18px, 2.1vw, 24px); color: var(--muted); max-width: 820px; }
  .cover-hint { margin-top: 40px; font-size: 14px; color: var(--muted); letter-spacing: .1em; text-transform: uppercase; }
  /* flags */
  .flags { display: inline-flex; gap: 6px; vertical-align: middle; margin-left: 10px; }
  .flag { width: 30px; height: 20px; border-radius: 3px; box-shadow: 0 0 0 1px rgba(0,30,91,.15); }
  .cover-kicker .flag { width: 36px; height: 24px; }
  /* intro flow chips */
  .flow { display: flex; align-items: center; flex-wrap: wrap; gap: 10px; margin: 6px 0 26px; }
  .flow-step {
    font-size: 16px; font-weight: 700; color: var(--blue);
    background: rgba(0,179,255,.12); border: 1px solid rgba(0,179,255,.45);
    padding: 8px 16px; border-radius: 999px;
  }
  .flow-arrow { color: var(--sky); font-weight: 700; font-size: 18px; }
  /* hud */
  .hud {
    position: fixed; bottom: 16px; left: 50%; transform: translateX(-50%);
    display: flex; align-items: center; gap: 14px; color: var(--muted); font-size: 12px;
    background: rgba(255,255,255,.85); padding: 8px 16px; border-radius: 999px; border: 1px solid var(--line);
    backdrop-filter: blur(6px); box-shadow: 0 6px 20px rgba(0,30,91,.12);
  }
  .hud button { background: #fff; color: var(--navy); border: 1px solid var(--line); border-radius: 8px; padding: 4px 11px; cursor: pointer; font-size: 14px; }
  .hud button:hover { border-color: var(--sky); color: var(--sky); }
  .dots { display: flex; gap: 6px; }
  .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--line); cursor: pointer; }
  .dot.on { background: var(--sky); }
  ::-webkit-scrollbar { width: 9px; } ::-webkit-scrollbar-thumb { background: var(--a1); border-radius: 9px; }
  @media (max-width: 760px) { .slide-body { grid-template-columns: 1fr; } .col-side { border-left: none; border-top: 1px solid var(--line); } }
</style>
</head>
<body>
  <div class="deck" id="deck">
__COVER__
__INTRO__
__SLIDES__
  </div>
  <div class="hud">
    <button id="prev" aria-label="Previous">←</button>
    <div class="dots" id="dots"></div>
    <button id="next" aria-label="Next">→</button>
  </div>
<script>
  var slides = Array.prototype.slice.call(document.querySelectorAll('.slide'));
  var total = slides.length, cur = 0;
  var dotsWrap = document.getElementById('dots');
  slides.forEach(function(_, i){
    var d = document.createElement('div'); d.className = 'dot';
    d.addEventListener('click', function(){ go(i); });
    dotsWrap.appendChild(d);
  });
  var dots = Array.prototype.slice.call(dotsWrap.children);
  function go(i){
    cur = Math.max(0, Math.min(total - 1, i));
    slides.forEach(function(s, k){ s.classList.toggle('active', k === cur); });
    dots.forEach(function(d, k){ d.classList.toggle('on', k === cur); });
    location.hash = cur;
  }
  document.getElementById('prev').addEventListener('click', function(){ go(cur - 1); });
  document.getElementById('next').addEventListener('click', function(){ go(cur + 1); });
  document.addEventListener('keydown', function(e){
    if (e.key === 'ArrowRight' || e.key === 'PageDown' || e.key === ' ') { go(cur + 1); e.preventDefault(); }
    else if (e.key === 'ArrowLeft' || e.key === 'PageUp') { go(cur - 1); e.preventDefault(); }
    else if (e.key === 'Home') { go(0); }
    else if (e.key === 'End') { go(total - 1); }
  });
  var start = parseInt((location.hash || '').replace('#',''), 10);
  go(isNaN(start) ? 0 : start);
</script>
</body>
</html>"""


if __name__ == "__main__":
    main()
