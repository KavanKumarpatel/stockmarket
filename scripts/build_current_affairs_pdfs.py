#!/usr/bin/env python3
"""Build Gujarati 16:9 slide-style daily and weekly current-affairs PDFs.

Only approved source-backed content is published. Each slide keeps event date and
source publication date separate. Photos are used only when an editor supplies a
source image; otherwise the slide uses a data-derived infographic panel.
"""
from __future__ import annotations

import argparse
import html
import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from weasyprint import HTML

ROOT = Path(__file__).resolve().parents[1]
CONTENT_DIR = ROOT / "content" / "current-affairs"
WEB_DATA = ROOT / "web" / "data"
DOWNLOADS = ROOT / "web" / "downloads"
TIMEZONE = ZoneInfo("Asia/Kolkata")
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}\.json$")

CATEGORY_LABELS = {
    "Gujarat": "ગુજરાત", "National": "રાષ્ટ્રીય", "International": "આંતરરાષ્ટ્રીય",
    "Economy": "અર્થતંત્ર", "Science": "વિજ્ઞાન અને ટેકનોલોજી",
    "Environment": "પર્યાવરણ", "Schemes": "સરકારી યોજનાઓ",
    "Sports": "રમતગમત", "Awards": "પુરસ્કાર", "Defence": "સંરક્ષણ",
    "Misc": "અન્ય",
}

CSS = """
@page {
  size: 13.333in 7.5in;
  margin: 0;
  @bottom-left { content: "CCE+  |  GSSSB CCE DAILY LEARNING"; color: #8693a5; font-size: 7pt; margin-left: 0.55in; margin-bottom: 0.18in; }
  @bottom-right { content: counter(page) " / " counter(pages); color: #8693a5; font-size: 7pt; margin-right: 0.55in; margin-bottom: 0.18in; }
}
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; font-family: "Noto Sans Gujarati", "Nirmala UI", sans-serif; color: #24334a; }
body { font-size: 9.2pt; line-height: 1.48; }
.slide {
  width: 13.333in; height: 7.5in; padding: 0.48in 0.62in 0.52in;
  page-break-after: always; position: relative; overflow: hidden;
  background: #ffffff;
}
.slide:before { content: ""; position: absolute; left: 0; top: 0; width: 0.11in; height: 100%; background: #ee754c; }
.slide-head { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #e7ebf0; padding-bottom: 0.12in; margin-bottom: 0.18in; }
.brand { color: #14233d; font-family: "Inter", sans-serif; font-size: 8pt; font-weight: 800; letter-spacing: 1.2px; }
.brand span { color: #ec754a; }
.kicker { color: #e16b42; font-family: "Inter", sans-serif; font-size: 7pt; font-weight: 800; letter-spacing: 1px; text-transform: uppercase; }
.slide-date { color: #7f8b9b; font-family: "Inter", sans-serif; font-size: 7.5pt; }
.slide h1 { color: #14233d; font-size: 24pt; line-height: 1.28; margin: 0 0 0.12in; }
.slide h2 { color: #14233d; font-size: 18pt; line-height: 1.3; margin: 0 0 0.14in; }
.slide h3 { color: #14233d; font-size: 11pt; margin: 0 0 0.08in; }
.muted { color: #718096; }
.cover { background: #14233d; color: #fff; padding: 0.75in 0.82in; }
.cover:before { display: none; }
.cover:after { content: ""; position: absolute; width: 4.2in; height: 4.2in; border: 1px solid #ffffff20; border-radius: 50%; right: -0.8in; top: 1.2in; box-shadow: 0 0 0 0.55in #ffffff08, 0 0 0 1.1in #ffffff06; }
.cover-brand { font-family: "Inter", sans-serif; color: #ffd28d; font-size: 10pt; font-weight: 800; letter-spacing: 2px; }
.cover h1 { color: #fff; font-size: 34pt; max-width: 8.4in; margin: 0.8in 0 0.18in; line-height: 1.24; }
.cover-sub { color: #d5dfeb; font-size: 14pt; max-width: 7.5in; line-height: 1.6; }
.cover-line { width: 0.65in; height: 4px; background: #f07a4d; margin: 0.34in 0; }
.cover-meta { display: flex; gap: 0.35in; margin-top: 0.45in; }
.cover-metric { min-width: 1.55in; border-left: 2px solid #f07a4d; padding-left: 0.14in; }
.cover-metric b { display: block; font-family: "Inter", sans-serif; font-size: 22pt; color: #fff; }
.cover-metric span { color: #c4cfdd; font-size: 8pt; }
.cover-foot { position: absolute; left: 0.82in; bottom: 0.52in; color: #9eacbd; font-size: 7.5pt; }
.cover-mark { position: absolute; right: 0.9in; bottom: 0.65in; font-family: "Inter", sans-serif; font-size: 52pt; font-weight: 800; color: #ffffff12; }
.overview-grid { display: flex; flex-wrap: wrap; margin: 0 -0.07in; }
.overview-item { width: 48%; margin: 0 1% 0.12in; border: 1px solid #e5eaf0; border-radius: 10px; padding: 0.12in 0.15in; background: #fff; }
.overview-item b { display: block; color: #192b46; font-size: 10pt; margin: 0.04in 0; }
.overview-item small { color: #7e8b9c; font-size: 7.5pt; }
.num { display: inline-block; color: #fff; background: #14233d; border-radius: 6px; padding: 3px 7px; font-family: "Inter", sans-serif; font-size: 8pt; font-weight: 800; margin-right: 7px; }
.topic-title { max-width: 11.6in; }
.topic-layout { display: flex; height: 5.0in; }
.topic-copy { flex: 1 1 58%; min-width: 0; padding-right: 0.28in; }
.topic-visual { flex: 0 0 39%; background: #f3f6f9; border: 1px solid #e2e8ef; border-radius: 12px; padding: 0.15in; display: flex; flex-direction: column; overflow: hidden; }
.pills { display: flex; gap: 0.08in; flex-wrap: wrap; margin-bottom: 0.11in; }
.pill { background: #fff0e9; color: #b94f2e; border-radius: 20px; padding: 3px 8px; font-size: 7pt; font-weight: 700; }
.summary { font-size: 10pt; line-height: 1.62; margin: 0 0 0.12in; }
.analysis { background: #f4f7fb; border-left: 3px solid #4f81ad; padding: 0.09in 0.12in; margin: 0.08in 0 0.1in; color: #40556b; font-size: 7.7pt; line-height: 1.38; }
.static-link { color: #64748b; font-size: 7.1pt; margin-top: 0.06in; }
.why { border-left: 3px solid #ed7950; background: #fff5ef; padding: 0.1in 0.13in; margin: 0.1in 0 0.12in; color: #6b4b40; font-size: 8.2pt; }
.facts-title { color: #14233d; font-size: 9pt; font-weight: 800; margin: 0.1in 0 0.05in; }
.facts { margin: 0; padding-left: 0.2in; columns: 2; column-gap: 0.22in; font-size: 8pt; line-height: 1.42; }
.facts li { break-inside: avoid; margin: 0 0 0.045in; padding-left: 0.02in; }
.event-meta { display: flex; gap: 0.12in; margin-top: 0.12in; }
.meta-box { background: #f3f6f9; border-radius: 6px; padding: 0.07in 0.1in; flex: 1; font-size: 7.3pt; color: #69798c; }
.meta-box b { display: block; color: #24334a; font-size: 7.8pt; }
.photo { width: 100%; height: 2.85in; object-fit: cover; border-radius: 8px; background: #e5ebf1; }
.photo-caption { color: #778699; font-size: 6.7pt; margin-top: 0.05in; line-height: 1.3; }
.visual-title { font-size: 8pt; color: #758398; font-family: "Inter", sans-serif; font-weight: 800; letter-spacing: 0.8px; margin: 0.06in 0 0.12in; }
.visual-big { background: #14233d; color: #fff; border-radius: 10px; padding: 0.2in; margin: 0.05in 0 0.12in; min-height: 1.25in; }
.visual-big b { display: block; font-family: "Inter", sans-serif; font-size: 28pt; line-height: 1.1; color: #ffd28d; }
.visual-big span { display: block; color: #d9e1eb; font-size: 8pt; margin-top: 0.06in; }
.visual-stats { display: flex; flex-wrap: wrap; gap: 0.07in; }
.visual-stat { flex: 1 1 42%; background: #fff; border: 1px solid #e2e8ee; border-radius: 8px; padding: 0.09in; min-height: 0.65in; }
.visual-stat b { display: block; color: #e16b42; font-family: "Inter", sans-serif; font-size: 14pt; line-height: 1.2; }
.visual-stat span { display: block; color: #64748b; font-size: 7pt; }
.visual-bottom { margin-top: auto; background: #eaf0f6; border-radius: 7px; padding: 0.09in; color: #465a70; font-size: 7.5pt; }
.exam-tag { color: #ed754b; font-family: "Inter", sans-serif; font-size: 7pt; font-weight: 800; letter-spacing: 1px; margin-bottom: 0.06in; }
.mcq-card { background: #f6f8fa; border: 1px solid #e3e9ef; border-radius: 12px; padding: 0.22in; }
.mcq-q { color: #14233d; font-size: 17pt; line-height: 1.45; font-weight: 800; margin: 0 0 0.22in; }
.option-grid { display: flex; flex-wrap: wrap; }
.option { width: 48%; margin: 0 1% 0.1in; border: 1px solid #e1e7ed; background: #fff; border-radius: 8px; padding: 0.13in; min-height: 0.55in; color: #42536a; font-size: 10pt; }
.option b { display: inline-block; color: #ed754b; margin-right: 8px; font-family: "Inter", sans-serif; }
.answer-box { margin-top: 0.1in; border-left: 4px solid #2b9b79; border-radius: 7px; background: #eaf7f2; padding: 0.14in 0.18in; color: #235f4e; font-size: 9pt; }
.answer-box b { color: #17664f; }
.revision-grid { display: flex; flex-wrap: wrap; }
.revision-item { width: 48%; margin: 0 1% 0.12in; background: #f5f7fa; border-radius: 8px; padding: 0.12in 0.15in; }
.revision-item b { display: block; font-size: 9pt; color: #172944; margin-bottom: 0.04in; }
.revision-item span { color: #65768a; font-size: 7.5pt; }
.source-list { display: flex; flex-wrap: wrap; }
.source-entry { width: 48%; margin: 0 1% 0.08in; padding: 0.08in 0.1in; border: 1px solid #e7ebf0; border-radius: 7px; }
.source-entry b { display: block; color: #273a52; font-size: 7.7pt; }
.source-entry a { display: block; color: #2b6c9e; font-size: 6.7pt; text-decoration: none; overflow-wrap: anywhere; }
.source-entry small { color: #8995a4; font-size: 6.5pt; }
.disclaimer { margin-top: 0.12in; color: #8692a1; font-size: 7pt; }
.footer-note { position: absolute; bottom: 0.42in; left: 0.62in; right: 0.62in; text-align: right; white-space: nowrap; overflow: hidden; color: #9aa5b2; font-size: 6.5pt; }
"""
def esc(value: object) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)

def safe_url(value: object) -> str:
    url = str(value or "").strip()
    return url if url.startswith("https://") else ""

def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return data

def approved_documents() -> list[dict]:
    """Load approved daily files and approved ISO-week packs."""
    docs: list[dict] = []
    for path in sorted(CONTENT_DIR.iterdir()) if CONTENT_DIR.exists() else []:
        if not DATE_PATTERN.match(path.name):
            continue
        data = load_json(path)
        if data.get("status") != "approved":
            continue
        doc_date = date.fromisoformat(data.get("date", path.stem))
        data["_path"] = path
        data["_kind"] = "daily"
        data["_date"] = doc_date
        data["_period_start"] = doc_date
        data["_period_end"] = doc_date
        data.setdefault("sections", [])
        data.setdefault("mcqs", [])
        docs.append(data)

    weekly_dir = CONTENT_DIR / "weekly"
    if weekly_dir.exists():
        for path in sorted(weekly_dir.glob("????-W??.json")):
            data = load_json(path)
            if data.get("status") != "approved":
                continue
            start = date.fromisoformat(data["period_start"])
            end = date.fromisoformat(data["period_end"])
            if end < start:
                raise ValueError(f"Invalid weekly date range in {path}")
            data["_path"] = path
            data["_kind"] = "weekly"
            data["_date"] = start
            data["_period_start"] = start
            data["_period_end"] = end
            data["_week_id"] = data.get("week_id", path.stem)
            data.setdefault("sections", [])
            data.setdefault("mcqs", [])
            docs.append(data)
    return sorted(docs, key=lambda item: (item["_period_start"], item["_kind"]))


def format_published(sources: list[dict]) -> str:
    values = [str(s.get("published_at"))[:10] for s in sources if s.get("published_at")]
    return ", ".join(dict.fromkeys(values)) if values else "સ્રોત તારીખ ઉપલબ્ધ નથી"

def extract_visual_stats(facts: list[str]) -> list[tuple[str, str]]:
    """Conservative fallback: extract only values with meaningful units, not dates or IDs."""
    items = []
    pattern = re.compile(
        r"(₹\s?[\d,.]+(?:\s?(?:કરોડ|લાખ|અરબ|પ્રતિ લિટર))?|"
        r"\d[\d,]*(?:\.\d+)?\s?(?:થી વધુ|કરોડ|લાખ|લિટર|અધ્યાય|અનુસૂચિઓ?|"
        r"અદાલતો|પ્રશ્નો|ગુણ|મિનિટ|મો|મી|વર્ષ|ઉદ્યોગો|ટેકનોલોજી ટ્રાન્સફર))"
    )
    for fact in facts:
        fact = str(fact)
        match = pattern.search(fact)
        if match:
            value = match.group(1).strip()
            label = fact.replace(value, "", 1).strip(" :—-")
            if label:
                items.append((value, label[:64]))
        if len(items) >= 3:
            break
    return items or [("KEY FACT", str(fact)[:64]) for fact in facts[:3]]

def category_label(section: dict) -> str:
    value = section.get("category", "Misc")
    return CATEGORY_LABELS.get(value, value)

def visual_panel(section: dict) -> str:
    facts = section.get("key_facts", [])
    explicit_stats = section.get("visual_stats")
    if isinstance(explicit_stats, list) and explicit_stats:
        stats = [
            (str(item.get("value", "")), str(item.get("label", "")))
            for item in explicit_stats if isinstance(item, dict) and item.get("value") and item.get("label")
        ][:4]
    else:
        stats = extract_visual_stats(facts)[:3]
    image_url = safe_url(section.get("image_url"))
    if image_url:
        caption = section.get("image_caption") or "વિષય સંબંધિત સંદર્ભ તસવીર"
        credit = section.get("image_credit") or "મૂળ સ્રોત"
        fit = "contain" if section.get("image_fit") == "contain" else "cover"
        photo = (
            f'<img class="photo" style="object-fit:{fit};background:#fff" src="{esc(image_url)}" alt="{esc(section.get("title", ""))}">'
            f'<div class="photo-caption">{esc(caption)} · ચિત્ર શ્રેય: {esc(credit)}</div>'
        )
        supporting_stats = stats
    else:
        main_value, main_label = stats[0] if stats else ("CCE+", "મુખ્ય પરીક્ષાલક્ષી તથ્ય")
        photo = f'<div class="visual-big"><b>{esc(main_value)}</b><span>{esc(main_label)}</span></div>'
        supporting_stats = stats[1:]
    stats_html = "".join(
        f'<div class="visual-stat"><b>{esc(value)}</b><span>{esc(label)}</span></div>'
        for value, label in supporting_stats
    )
    return f"""
      <aside class="topic-visual">
        <div class="visual-title">VISUAL REVISION · ઝડપી યાદ</div>
        {photo}
        <div class="visual-stats">{stats_html}</div>
        <div class="visual-bottom"><b>EXAM NOTE</b><br>મુખ્ય આંકડા, સંસ્થા અને કાનૂની/યોજનાકીય નામ યાદ રાખો.</div>
      </aside>
    """

def source_links(sources: list[dict]) -> str:
    parts = []
    for index, source in enumerate(sources[:3], 1):
        url = safe_url(source.get("url"))
        if not url:
            continue
        parts.append(f'<a href="{esc(url)}">મૂળ સ્રોત {index} ↗</a>')
    return '<span>સ્રોત: </span>' + ' · '.join(parts) if parts else ""

def validate_mcq(item: dict, source_date: date, number: int) -> dict:
    options = item.get("options")
    answer = str(item.get("answer", "")).upper()
    if not isinstance(options, dict) or answer not in options:
        raise ValueError(f"Invalid MCQ #{number} in {source_date}: answer must match an option key")
    if not item.get("question") or len(options) < 2:
        raise ValueError(f"MCQ #{number} in {source_date} needs a question and at least two options")
    if not item.get("explanation"):
        raise ValueError(f"MCQ #{number} in {source_date} must include an explanation")
    return item

def header(date_label: str, kicker: str) -> str:
    return f"""
      <div class="slide-head">
        <div><div class="brand">CCE<span>+</span> &nbsp; CURRENT AFFAIRS</div><div class="kicker">{esc(kicker)}</div></div>
        <div class="slide-date">{esc(date_label)}</div>
      </div>
    """

def topic_slide(section: dict, doc: dict, index: int, total: int) -> str:
    event_raw = section.get("event_date")
    try:
        date_label = date.fromisoformat(str(event_raw)[:10]).strftime("%d-%m-%Y") if event_raw else doc["_date"].strftime("%d-%m-%Y")
    except ValueError:
        date_label = doc["_date"].strftime("%d-%m-%Y")
    facts = [str(x) for x in section.get("key_facts", [])[:7]]
    facts_html = "".join(f"<li>{esc(fact)}</li>" for fact in facts)
    sources = section.get("sources", [])
    event_date = section.get("event_date") or "સ્રોતમાં સ્પષ્ટ નથી"
    published = format_published(sources)
    return f"""
    <section class="slide">
      {header(date_label, f"TOPIC {index:02d} / {total:02d} · {category_label(section)}")}
      <h2 class="topic-title">{esc(section.get("title", "વર્તમાન પ્રવાહ"))}</h2>
      <div class="topic-layout">
        <div class="topic-copy">
          <div class="pills"><span class="pill">{esc(category_label(section))}</span><span class="pill">{esc(section.get("priority", "IMPORTANT"))}</span><span class="pill">GSSSB CCE FOCUS</span></div>
          <p class="summary">{esc(section.get("summary", ""))}</p>
          {f'<div class="analysis"><b>પૃષ્ઠભૂમિ અને સમજણ:</b> {esc(section.get("in_depth", ""))}</div>' if section.get("in_depth") else ""}
          {f'<div class="why"><b>CCE સાથે જોડાણ:</b> {esc(section.get("why_it_matters", ""))}</div>' if section.get("why_it_matters") else ""}
          <div class="facts-title">યાદ રાખવાના મહત્વના તથ્યો</div>
          <ul class="facts">{facts_html}</ul>
          {f'<div class="static-link"><b>સ્થિર વિષય સાથે કડી:</b> {esc(section.get("static_link", ""))}</div>' if section.get("static_link") else ""}
          <div class="event-meta">
            <div class="meta-box"><b>ઘટના / અમલ તારીખ</b>{esc(event_date)}</div>
            <div class="meta-box"><b>સ્રોત પ્રકાશન તારીખ</b>{esc(published)}</div>
          </div>
        </div>
        {visual_panel(section)}
      </div>
      <div class="footer-note">{source_links(sources)}</div>
    </section>
    """

def mcq_slide(item: dict, index: int, doc: dict, total: int) -> str:
    validate_mcq(item, doc["_date"], index)
    options = "".join(
        f'<div class="option"><b>{esc(key)}.</b>{esc(value)}</div>'
        for key, value in item["options"].items()
    )
    answer = str(item["answer"]).upper()
    answer_text = item["options"][answer]
    source = safe_url(item.get("source_url"))
    source_html = f'<div class="photo-caption">મૂળ સ્રોત: <a href="{esc(source)}">{esc(item.get("source_label") or source)}</a></div>' if source else ""
    try:
        date_label = date.fromisoformat(str(item.get("event_date", ""))[:10]).strftime("%d-%m-%Y") if item.get("event_date") else doc["_date"].strftime("%d-%m-%Y")
    except ValueError:
        date_label = doc["_date"].strftime("%d-%m-%Y")
    return f"""
    <section class="slide">
      {header(date_label, f"MCQ PRACTICE {index:02d} / {total:02d}")}
      <div class="exam-tag">{esc(item.get("topic") or "CURRENT AFFAIRS")} · GSSSB CCE</div>
      <div class="mcq-card">
        <p class="mcq-q">{index}. {esc(item.get("question", ""))}</p>
        <div class="option-grid">{options}</div>
        <div class="answer-box"><b>સાચો જવાબ: {answer}. {esc(answer_text)}</b><br>{esc(item.get("explanation", ""))}</div>
        {source_html}
      </div>
      <div class="footer-note">પ્રશ્નને ફરી વાંચો અને જવાબ પાછળનું તથ્ય યાદ રાખો.</div>
    </section>
    """

def cover_slide(docs: list[dict], title: str, subtitle: str) -> str:
    start = docs[0].get("_period_start", docs[0]["_date"])
    end = docs[-1].get("_period_end", docs[-1]["_date"])
    sections = sum(len(d.get("sections", [])) for d in docs)
    mcqs = sum(len(d.get("mcqs", [])) for d in docs)
    return f"""
    <section class="slide cover">
      <div class="cover-brand">CCE+ &nbsp; GUJARAT EXAM PREPARATION</div>
      <div class="cover-line"></div>
      <h1>{esc(title)}</h1>
      <p class="cover-sub">{esc(subtitle)}</p>
      <div class="cover-meta">
        <div class="cover-metric"><b>{sum((d.get("_period_end", d["_date"]) - d.get("_period_start", d["_date"])).days + 1 for d in docs):02d}</b><span>કવર થયેલા દિવસ</span></div>
        <div class="cover-metric"><b>{sections:02d}</b><span>વિષય / સમાચાર</span></div>
        <div class="cover-metric"><b>{mcqs:02d}</b><span>સમજૂતી સાથે MCQ</span></div>
      </div>
      <div class="cover-foot">{start.strftime("%d %b %Y")} {("— " + end.strftime("%d %b %Y")) if end != start else ""} · ગુજરાતી માધ્યમ · સ્ત્રોત આધારિત અભ્યાસ</div>
      <div class="cover-mark">CCE+</div>
    </section>
    """

def overview_slides(docs: list[dict]) -> list[str]:
    items = []
    number = 0
    for doc in docs:
        for section in doc.get("sections", []):
            number += 1
            items.append(
                f'<div class="overview-item"><span class="num">{number:02d}</span>'
                f'<b>{esc(section.get("title", ""))}</b>'
                f'<small>{esc(category_label(section))} · {esc(section.get("priority", "IMPORTANT"))} · {esc(str(section.get("event_date") or doc["_date"].strftime("%d-%m-%Y"))[:10])}</small></div>'
            )
    pages = []
    for page_no, start in enumerate(range(0, len(items), 10), 1):
        pages.append(f"""
        <section class="slide">
          {header("STUDY ROADMAP", f"TOPIC INDEX · PAGE {page_no}")}
          <h1>અભ્યાસના વિષયો</h1>
          <p class="muted">દરેક મુદ્દાને અલગ slideમાં સમજણ, મુખ્ય તથ્યો અને રિવિઝન સાથે રજૂ કર્યો છે.</p>
          <div class="overview-grid">{''.join(items[start:start+10])}</div>
        </section>
        """)
    return pages

def revision_slides(docs: list[dict]) -> list[str]:
    items = []
    for doc in docs:
        day = doc["_date"].strftime("%d-%m-%Y")
        for section in doc.get("sections", []):
            try:
                day = date.fromisoformat(str(section.get("event_date"))[:10]).strftime("%d-%m-%Y") if section.get("event_date") else doc["_date"].strftime("%d-%m-%Y")
            except ValueError:
                day = doc["_date"].strftime("%d-%m-%Y")
            facts = section.get("key_facts", [])
            recall = str(facts[0]) if facts else str(section.get("summary", ""))[:100]
            items.append(
                f'<div class="revision-item"><b>{esc(section.get("title", ""))}</b>'
                f'<span>{esc(day)} · {esc(recall)}</span></div>'
            )
    pages = []
    for page_no, start in enumerate(range(0, len(items), 10), 1):
        pages.append(f"""
        <section class="slide">
          {header("QUICK RECALL", f"LAST-MINUTE REVISION · {page_no}")}
          <h1>ઝડપી પુનરાવર્તન</h1>
          <p class="muted">દરેક વિષયનો મુખ્ય મુદ્દો એક નજરે યાદ કરો.</p>
          <div class="revision-grid">{''.join(items[start:start+10])}</div>
        </section>
        """)
    return pages

def source_slides(docs: list[dict]) -> list[str]:
    entries = []
    seen = set()
    for doc in docs:
        for section in doc.get("sections", []):
            for source in section.get("sources", []):
                url = safe_url(source.get("url"))
                if not url or url in seen:
                    continue
                seen.add(url)
                entries.append(
                    f'<div class="source-entry"><b>{esc(source.get("title") or "મૂળ સ્રોત")}</b>'
                    f'<a href="{esc(url)}">{esc(url)}</a>'
                    f'<small>{esc(source.get("published_at") or "પ્રકાશન તારીખ નોંધાયેલ નથી")}</small></div>'
                )
    pages = []
    chunks = [entries[start:start+10] for start in range(0, len(entries), 10)] or [[]]
    for page_no, chunk in enumerate(chunks, 1):
        disclaimer = '<p class="disclaimer">આ અભ્યાસ સામગ્રી છે; સરકારી જાહેરાત કે કાનૂની સલાહ નથી. પરીક્ષા સંબંધિત અંતિમ માહિતી માટે GSSSB / OJAS ની સત્તાવાર સૂચનાઓ તપાસો. તસવીરોનો શ્રેય સંબંધિત પ્રકાશક / સંસ્થાને આપેલો છે.</p>' if page_no == len(chunks) else ""
        pages.append(f"""
        <section class="slide">
          {header("SOURCE CHECK", f"PRIMARY SOURCES & ATTRIBUTION · {page_no}")}
          <h1>મૂળ સ્રોતો અને વધુ વાંચન</h1>
          <p class="muted">મહત્વપૂર્ણ તથ્યો માટે સત્તાવાર જાહેરાત / મૂળ રિલીઝને પ્રાથમિકતા આપો.</p>
          <div class="source-list">{''.join(chunk)}</div>
          {disclaimer}
        </section>
        """)
    return pages

def category_section_slide(category: str, sections: list[dict], index: int, total: int) -> str:
    titles = "".join(
        f'<div class="overview-item"><b>{esc(section.get("title", ""))}</b>'
        f'<small>{esc(section.get("priority", "IMPORTANT"))} · {esc(str(section.get("event_date", ""))[:10])}</small></div>'
        for section in sections[:6]
    )
    return f"""
    <section class="slide">
      {header("MONTHLY SUBJECT INDEX", f"SECTION {index:02d} / {total:02d}")}
      <h1>{esc(category_label({"category": category}))}</h1>
      <p class="muted">આ વિભાગમાં {len(sections)} પરીક્ષાલક્ષી વિષયનો સમાવેશ થાય છે. પહેલાં સંદર્ભ વાંચો, પછી તથ્યો અને MCQથી પુનરાવર્તન કરો.</p>
      <div class="overview-grid">{titles}</div>
    </section>
    """

def document_html(docs: list[dict], title: str, subtitle: str) -> tuple[str, int]:
    slides = [cover_slide(docs, title, subtitle)]
    slides.extend(overview_slides(docs))
    for doc in docs:
        sections = doc.get("sections", [])
        if doc.get("_kind") == "monthly":
            order = ["Gujarat", "National", "Schemes", "Economy", "International", "Defence", "Science", "Environment", "Sports", "Awards", "Misc"]
            groups: dict[str, list[dict]] = {}
            for section in sections:
                groups.setdefault(section.get("category", "Misc"), []).append(section)
            category_names = [name for name in order if name in groups] + [name for name in groups if name not in order]
            topic_number = 0
            for category_number, category in enumerate(category_names, 1):
                slides.append(category_section_slide(category, groups[category], category_number, len(category_names)))
                for section in groups[category]:
                    topic_number += 1
                    slides.append(topic_slide(section, doc, topic_number, len(sections)))
        else:
            for index, section in enumerate(sections, 1):
                slides.append(topic_slide(section, doc, index, len(sections)))
        mcqs = doc.get("mcqs", [])
        if mcqs:
            for index, item in enumerate(mcqs, 1):
                slides.append(mcq_slide(item, index, doc, len(mcqs)))
    slides.extend(revision_slides(docs))
    slides.extend(source_slides(docs))
    markup = f'<!doctype html><html lang="gu"><head><meta charset="utf-8"><style>{CSS}</style></head><body>{"".join(slides)}</body></html>'
    return markup, len(slides)

def write_pdf(docs: list[dict], title: str, subtitle: str, output: Path) -> int:
    output.parent.mkdir(parents=True, exist_ok=True)
    markup, slide_count = document_html(docs, title, subtitle)
    HTML(string=markup, base_url=str(ROOT)).write_pdf(str(output))
    print(f"Created slide-style PDF: {output.relative_to(ROOT)} ({slide_count} slides)")
    return slide_count


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def update_site_indexes(docs: list[dict]) -> None:
    latest = sorted(docs, key=lambda item: item["_date"], reverse=True)
    article_items = []
    mcq_items = []
    for doc in latest[:80]:
        date_label = doc["_date"].strftime("%d-%m-%Y")
        for i, section in enumerate(doc.get("sections", [])):
            sources = section.get("sources", [])
            first_source = next((source.get("url") for source in sources if safe_url(source.get("url"))), "")
            article_date = section.get("event_date") or date_label
            article_items.append({
                "date": date_label, "category": section.get("category", "Misc"),
                "priority": section.get("priority", "IMPORTANT"), "title": section.get("title", ""),
                "summary": section.get("summary", ""), "in_depth": section.get("in_depth", ""),
                "why_it_matters": section.get("why_it_matters", ""), "static_link": section.get("static_link", ""),
                "exam_focus": section.get("exam_focus", ""), "prelims_traps": section.get("prelims_traps", ""),
                "mains_angle": section.get("mains_angle", ""), "key_facts": section.get("key_facts", []),
                "sources": section.get("sources", []),
                "url": first_source, "image_url": safe_url(section.get("image_url")) or None,
                "image_caption": section.get("image_caption"), "image_credit": section.get("image_credit"),
                "event_date": article_date,
                "published_at": next((source.get("published_at") for source in sources if source.get("published_at")), None),
                "id": f"{doc['_date'].isoformat()}-{doc.get('_week_id', doc.get('_kind', 'daily'))}-{i+1}"
            })
        for i, item in enumerate(doc.get("mcqs", [])):
            validate_mcq(item, doc["_date"], i + 1)
            mcq_items.append({
                "id": item.get("id") or f"{doc['_date'].isoformat()}-{doc.get('_week_id', 'daily')}-mcq-{i+1}",
                "topic": item.get("topic") or f"{section_category(doc)} · {date_label}",
                "question": item.get("question", ""),
                "options": item.get("options", {}),
                "answer": item.get("answer", ""),
                "explanation": item.get("explanation", ""),
                "source_url": item.get("source_url", ""),
                "source_label": item.get("source_label", "મૂળ સ્રોત સાથે"),
                "event_date": item.get("event_date")
            })
    write_json(WEB_DATA / "daily-index.json", {"updated_at": datetime.now(TIMEZONE).isoformat(), "items": article_items})
    mcq_bank_path = WEB_DATA / "mcq-bank.json"
    if mcq_items:
        write_json(mcq_bank_path, {"updated_at": datetime.now(TIMEZONE).date().isoformat(), "items": mcq_items})
    elif not mcq_bank_path.exists():
        write_json(mcq_bank_path, {"updated_at": datetime.now(TIMEZONE).date().isoformat(), "items": []})


def section_category(doc: dict) -> str:
    categories = [s.get("category") for s in doc.get("sections", []) if s.get("category")]
    return CATEGORY_LABELS.get(categories[0], categories[0]) if categories else "વર્તમાન પ્રવાહ"

def update_pdf_index(today: date, daily_records: list[dict], weekly_records: list[dict],
                     monthly_records: list[dict]) -> None:
    index_path = WEB_DATA / "pdf-index.json"
    existing = load_json(index_path) if index_path.exists() else {"daily": [], "weekly": [], "monthly": []}

    def merge(old: list[dict], new: list[dict], limit: int = 180) -> list[dict]:
        combined = {item.get("url"): item for item in old if item.get("url")}
        for item in new:
            if item.get("url"):
                combined[item["url"]] = item
        return sorted(combined.values(), key=lambda item: item.get("sort_key", item.get("period_start", item.get("period", ""))), reverse=True)[:limit]

    write_json(index_path, {
        "updated_at": datetime.now(TIMEZONE).isoformat(),
        "daily": merge(existing.get("daily", []), daily_records, 90),
        "weekly": merge(existing.get("weekly", []), weekly_records, 180),
        "monthly": merge(existing.get("monthly", []), monthly_records, 24)
    })

def iso_month_range(year: int, month: int) -> tuple[date, date]:
    start = date(year, month, 1)
    end = (date(year + 1, 1, 1) - timedelta(days=1)) if month == 12 else (date(year, month + 1, 1) - timedelta(days=1))
    return start, end

def make_monthly_issue(weekly_docs: list[dict], year: int, month: int) -> dict | None:
    start, end = iso_month_range(year, month)
    covered: set[date] = set()
    for doc in weekly_docs:
        left = max(start, doc["_period_start"])
        right = min(end, doc["_period_end"])
        if left <= right:
            covered.update(left + timedelta(days=offset) for offset in range((right - left).days + 1))
    if len(covered) != (end - start).days + 1:
        return None

    sections: list[dict] = []
    mcqs: list[dict] = []
    for doc in weekly_docs:
        for section in doc.get("sections", []):
            try:
                event_day = date.fromisoformat(str(section.get("event_date", ""))[:10])
            except ValueError:
                continue
            if start <= event_day <= end:
                sections.append(section)
        for item in doc.get("mcqs", []):
            try:
                event_day = date.fromisoformat(str(item.get("event_date", ""))[:10])
            except ValueError:
                continue
            if start <= event_day <= end:
                mcqs.append(item)
    if not sections:
        return None
    return {
        "date": start.isoformat(), "period_type": "monthly",
        "title": f"{start.strftime('%B %Y')} Current Affairs",
        "_kind": "monthly", "_date": start, "_period_start": start, "_period_end": end,
        "_month_id": start.strftime("%Y-%m"), "sections": sections, "mcqs": mcqs
    }

def build_record(path: Path, edition: str, title: str, period: str, docs: list[dict],
                 slide_count: int, **metadata) -> dict:
    return {
        "title": title, "period": period, "slide_count": slide_count,
        "topic_count": sum(len(doc.get("sections", [])) for doc in docs),
        "mcq_count": sum(len(doc.get("mcqs", [])) for doc in docs),
        "format": "16:9 SLIDE PDF", "edition": edition,
        "url": "./downloads/" + path.name, **metadata,
        "sort_key": metadata.get("period_start", metadata.get("month_id", metadata.get("year", "")))
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--edition", choices=("auto", "daily", "weekly", "monthly", "both", "all"), default="auto")
    parser.add_argument("--date", help="Daily issue date YYYY-MM-DD (Asia/Kolkata)")
    args = parser.parse_args()
    today = date.fromisoformat(args.date) if args.date else datetime.now(TIMEZONE).date()
    all_docs = approved_documents()
    daily_docs = [doc for doc in all_docs if doc["_kind"] == "daily"]
    weekly_docs = sorted((doc for doc in all_docs if doc["_kind"] == "weekly"), key=lambda item: item["_period_start"])
    update_site_indexes(all_docs)

    do_daily = args.edition in ("auto", "daily", "both", "all")
    do_weekly = args.edition in ("auto", "weekly", "both", "all")
    do_monthly = args.edition in ("auto", "monthly", "both", "all")
    daily_records: list[dict] = []
    weekly_records: list[dict] = []
    monthly_records: list[dict] = []

    if do_daily:
        today_doc = next((doc for doc in daily_docs if doc["_date"] == today), None)
        if today_doc:
            path = DOWNLOADS / f"daily-current-affairs-{today.isoformat()}.pdf"
            slides = write_pdf([today_doc], "દૈનિક વર્તમાન પ્રવાહ", "GSSSB CCE માટે ફોટો, ઇન્ફોગ્રાફિક, મુદ્દાસર નોંધ અને MCQ સમજણ", path)
            daily_records.append(build_record(
                path, "daily", f"દૈનિક કરંટ અફેર્સ — {today.strftime('%d-%m-%Y')}",
                today.strftime("%d-%m-%Y"), [today_doc], slides,
                period_start=today.isoformat(), period_end=today.isoformat(), year=today.year, month=today.month
            ))
        else:
            print(f"No approved daily content for {today.isoformat()}; daily PDF skipped.")

    if do_weekly:
        for doc in weekly_docs:
            week_id = doc.get("_week_id", doc.get("week_id", doc["_path"].stem))
            start = doc["_period_start"]
            end = doc["_period_end"]
            period = f"{start.strftime('%d-%m-%Y')} થી {end.strftime('%d-%m-%Y')}"
            path = DOWNLOADS / f"weekly-current-affairs-{week_id}.pdf"
            slides = write_pdf([doc], f"{week_id} · સાપ્તાહિક વર્તમાન પ્રવાહ", "GSSSB CCE માટે અઠવાડિયાની વિગતવાર slide-wise નોંધ, visuals અને MCQ", path)
            weekly_records.append(build_record(
                path, "weekly", f"{week_id} · {period}", period, [doc], slides,
                year=start.year, month=start.month, month_id=start.strftime("%Y-%m"),
                week_id=week_id, period_start=start.isoformat(), period_end=end.isoformat()
            ))

    if do_monthly and weekly_docs:
        months = sorted({
            (doc["_period_start"].year, doc["_period_start"].month) for doc in weekly_docs
        } | {
            (doc["_period_end"].year, doc["_period_end"].month) for doc in weekly_docs
        })
        for year, month in months:
            issue = make_monthly_issue(weekly_docs, year, month)
            if not issue:
                print(f"Monthly PDF waiting for complete approved daily coverage: {year}-{month:02d}.")
                continue
            month_docs = [issue]
            month_start, month_end = issue["_period_start"], issue["_period_end"]
            month_label = month_start.strftime("%B %Y")
            path = DOWNLOADS / f"monthly-current-affairs-{year}-{month:02d}.pdf"
            slides = write_pdf(month_docs, f"{month_label} · માસિક વર્તમાન પ્રવાહ",
                "મહિનાની સંપૂર્ણ verified weekly coverageમાંથી તૈયાર કરેલી વિષયવાર compilation, quick revision અને MCQ set", path)
            monthly_records.append(build_record(
                path, "monthly", f"{month_label} · માસિક રિવિઝન",
                f"{month_start.strftime('%d-%m-%Y')} થી {month_end.strftime('%d-%m-%Y')}",
                month_docs, slides, year=year, month=month, month_id=month_start.strftime("%Y-%m"),
                period_start=month_start.isoformat(), period_end=month_end.isoformat()
            ))

    update_pdf_index(today, daily_records, weekly_records, monthly_records)
    print(f"Approved daily documents: {len(daily_docs)}")
    print(f"Approved weekly packs: {len(weekly_docs)}")
    print(f"Complete monthly compilations built: {len(monthly_records)}")


if __name__ == "__main__":
    main()
