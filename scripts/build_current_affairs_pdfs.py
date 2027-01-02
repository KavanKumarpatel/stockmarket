#!/usr/bin/env python3
"""Build Gujarati daily and weekly current-affairs PDFs from approved JSON content.

The script intentionally refuses to publish draft entries. It does not invent
news or create unsourced MCQs; editorial content must be reviewed first.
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
    "Sports": "રમતગમત", "Awards": "પુરસ્કાર", "Misc": "અન્ય",
}

CSS = """
@page { size: A4; margin: 15mm 14mm 18mm;
  @bottom-left { content: "CCE CURRENT AFFAIRS  •  GSSSB EXAM PREPARATION"; color: #7a8795; font-size: 8pt; }
  @bottom-right { content: "Page " counter(page) " of " counter(pages); color: #7a8795; font-size: 8pt; }
}
* { box-sizing: border-box; }
body { font-family: "Noto Sans Gujarati", "Nirmala UI", sans-serif; color: #26354a; font-size: 10pt; line-height: 1.65; }
.cover { background: #14233d; color: #fff; padding: 22mm 15mm 18mm; border-radius: 5mm; margin-bottom: 9mm; }
.brand { color: #ffd071; font-size: 9pt; font-weight: 700; letter-spacing: 1.2px; }
.cover h1 { font-size: 25pt; line-height: 1.35; margin: 10mm 0 3mm; }
.cover p { color: #d3deeb; font-size: 10pt; margin: 0; }
.meta { display: flex; gap: 8mm; margin-top: 11mm; color: #d5dfeb; font-size: 9pt; }
.kicker { color: #e7653b; font-size: 8pt; font-weight: 700; letter-spacing: 1px; margin-bottom: 2mm; }
.section { margin: 0 0 8mm; page-break-inside: avoid; }
.section h2 { font-size: 15pt; color: #14233d; margin: 1mm 0 2mm; }
.section h3 { font-size: 11pt; color: #14233d; margin: 0 0 2mm; }
.tag { display: inline-block; background: #fff0e9; color: #c64e2c; padding: 1mm 2mm; border-radius: 2mm; font-size: 7pt; font-weight: 700; margin-right: 2mm; }
.summary { margin: 0 0 2mm; }
.why { background: #f0f5fa; padding: 3mm 4mm; border-left: 3px solid #e7653b; margin: 3mm 0; }
ul { margin: 2mm 0 3mm; padding-left: 6mm; }
li { margin: 1mm 0; }
.source { color: #64748b; font-size: 8pt; overflow-wrap: anywhere; }
.source a { color: #246b9d; text-decoration: none; }
.image { display: block; max-width: 100%; max-height: 55mm; object-fit: contain; margin: 3mm auto; }
.mcq { border: 1px solid #dfe6ec; border-radius: 3mm; padding: 4mm; margin: 0 0 4mm; page-break-inside: avoid; }
.qtitle { color: #14233d; font-weight: 700; margin: 0 0 2mm; }
.options { display: grid; grid-template-columns: 1fr 1fr; gap: 1mm 5mm; margin: 2mm 0; }
.answer { background: #edf7f3; color: #176a55; padding: 2mm 3mm; margin-top: 2mm; border-radius: 2mm; }
.small { color: #7e8b9a; font-size: 8pt; }
hr { border: 0; border-top: 1px solid #e6ebef; margin: 5mm 0; }
.page-break { page-break-before: always; }
"""
def esc(value: object) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)

def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return data

def approved_documents() -> list[dict]:
    docs = []
    if not CONTENT_DIR.exists():
        return docs
    for path in sorted(CONTENT_DIR.iterdir()):
        if not DATE_PATTERN.match(path.name):
            continue
        data = load_json(path)
        if data.get("status") != "approved":
            continue
        doc_date = date.fromisoformat(data.get("date", path.stem))
        data["_path"] = path
        data["_date"] = doc_date
        data.setdefault("sections", [])
        data.setdefault("mcqs", [])
        docs.append(data)
    return docs

def validate_mcq(item: dict, source_date: date, number: int) -> dict:
    options = item.get("options")
    answer = str(item.get("answer", "")).upper()
    if not isinstance(options, dict) or answer not in options:
        raise ValueError(f"Invalid MCQ #{number} in {source_date}: answer must match an option key")
    if not item.get("question"):
        raise ValueError(f"MCQ #{number} in {source_date} has no question")
    return item

def section_html(section: dict) -> str:
    category = CATEGORY_LABELS.get(section.get("category"), section.get("category", "વર્તમાન પ્રવાહ"))
    facts = "".join(f"<li>{esc(fact)}</li>" for fact in section.get("key_facts", []))
    image_url = section.get("image_url")
    image_html = ""
    if isinstance(image_url, str) and image_url.startswith("https://"):
        image_html = f'<img class="image" src="{esc(image_url)}" alt="{esc(section.get("title", ""))}">'
    sources = section.get("sources", [])
    source_html = "".join(
        f'<div class="source">સ્રોત: <a href="{esc(source.get("url", ""))}">{esc(source.get("title") or source.get("url", ""))}</a>'
        f' {esc(source.get("published_at", ""))}</div>'
        for source in sources if source.get("url", "").startswith("https://")
    )
    return f"""
    <article class="section">
      <span class="tag">{esc(category)}</span><span class="tag">{esc(section.get("priority", "IMPORTANT"))}</span>
      <h2>{esc(section.get("title", "વિષય"))}</h2>
      <p class="summary">{esc(section.get("summary", ""))}</p>
      {image_html}
      {f'<div class="why"><b>પરીક્ષાલક્ષી મહત્વ:</b> {esc(section.get("why_it_matters", ""))}</div>' if section.get("why_it_matters") else ""}
      {f'<h3>મહત્વના તથ્યો</h3><ul>{facts}</ul>' if facts else ""}
      {source_html}
    </article><hr>
    """

def mcq_html(item: dict, index: int, source_date: date) -> str:
    validate_mcq(item, source_date, index)
    options = "".join(
        f"<div><b>{esc(key)}.</b> {esc(value)}</div>"
        for key, value in item["options"].items()
    )
    answer = str(item["answer"]).upper()
    answer_text = item["options"][answer]
    source = item.get("source_url")
    source_html = f'<div class="source">સ્રોત: <a href="{esc(source)}">{esc(source)}</a></div>' if isinstance(source, str) and source.startswith("https://") else ""
    return f"""
    <article class="mcq">
      <p class="qtitle">{index}. {esc(item.get("question", ""))}</p>
      <div class="options">{options}</div>
      <div class="answer"><b>સાચો જવાબ: {answer}. {esc(answer_text)}</b><br>{esc(item.get("explanation", ""))}</div>
      {source_html}
    </article>
    """

def document_html(docs: list[dict], title: str, subtitle: str) -> str:
    section_blocks = []
    mcq_blocks = []
    for doc in docs:
        date_label = doc["_date"].strftime("%d-%m-%Y")
        section_blocks.append(f'<div class="kicker">{esc(date_label)} · DAILY BRIEF</div>')
        for section in doc.get("sections", []):
            section_blocks.append(section_html(section))
        if doc.get("mcqs"):
            mcq_blocks.append(f'<div class="kicker">{esc(date_label)} · DAILY MCQ</div>')
            for index, item in enumerate(doc["mcqs"], 1):
                mcq_blocks.append(mcq_html(item, index, doc["_date"]))
    if not section_blocks:
        section_blocks.append('<p>આ આવૃત્તિ માટે મંજૂર કરેલી નોંધ ઉપલબ્ધ નથી.</p>')
    if not mcq_blocks:
        mcq_blocks.append('<p>આ આવૃત્તિ માટે મંજૂર કરેલા MCQs ઉપલબ્ધ નથી.</p>')
    start = docs[0]["_date"].strftime("%d %b %Y")
    end = docs[-1]["_date"].strftime("%d %b %Y")
    return f"""<!doctype html><html lang="gu"><head><meta charset="utf-8"><style>{CSS}</style></head><body>
      <header class="cover">
        <div class="brand">CCE CURRENT AFFAIRS · GUJARAT EXAM PREPARATION</div>
        <h1>{esc(title)}</h1><p>{esc(subtitle)}</p>
        <div class="meta"><span>{esc(start)} — {esc(end)}</span><span>{len(docs)} દિવસ</span><span>{sum(len(d.get("mcqs", [])) for d in docs)} MCQs</span></div>
      </header>
      <h2>વર્તમાન પ્રવાહની નોંધો</h2>{''.join(section_blocks)}
      <div class="page-break"></div><div class="kicker">PRACTICE & REVISION</div><h2>પરીક્ષાલક્ષી MCQs</h2>{''.join(mcq_blocks)}
      <hr><p class="small">આ શૈક્ષણિક અભ્યાસ સામગ્રી છે. દરેક મુદ્દા સાથે આપેલો મૂળ સ્રોત તપાસવો. GSSSB / OJAS ની નવીનતમ સૂચના અંતિમ ગણવી.</p>
    </body></html>"""

def write_pdf(docs: list[dict], title: str, subtitle: str, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    markup = document_html(docs, title, subtitle)
    HTML(string=markup, base_url=str(ROOT)).write_pdf(str(output))
    print(f"Created PDF: {output.relative_to(ROOT)}")

def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def update_site_indexes(docs: list[dict]) -> None:
    latest = sorted(docs, key=lambda item: item["_date"], reverse=True)
    article_items = []
    mcq_items = []
    for doc in latest[:30]:
        date_label = doc["_date"].strftime("%d-%m-%Y")
        for i, section in enumerate(doc.get("sections", [])):
            sources = section.get("sources", [])
            first_source = next((s.get("url") for s in sources if str(s.get("url", "")).startswith("https://")), "")
            article_items.append({
                "date": date_label, "category": section.get("category", "Misc"),
                "priority": section.get("priority", "IMPORTANT"), "title": section.get("title", ""),
                "summary": section.get("summary", ""), "url": first_source, "image_url": section.get("image_url"),
                "event_date": section.get("event_date"),
                "published_at": next((source.get("published_at") for source in sources if source.get("published_at")), None),
                "id": f"{doc['_date'].isoformat()}-{i+1}"
            })
        for i, item in enumerate(doc.get("mcqs", [])):
            validate_mcq(item, doc["_date"], i + 1)
            mcq_items.append({
                "id": item.get("id") or f"{doc['_date'].isoformat()}-mcq-{i+1}",
                "topic": item.get("topic") or f"{section_category(doc)} · {date_label}",
                "question": item.get("question", ""),
                "options": item.get("options", {}),
                "answer": item.get("answer", ""),
                "explanation": item.get("explanation", ""),
                "source_url": item.get("source_url", ""),
                "source_label": item.get("source_label", "મૂળ સ્રોત સાથે")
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

def update_pdf_index(today: date, daily_path: Path | None, weekly_path: Path | None, docs: list[dict]) -> None:
    index_path = WEB_DATA / "pdf-index.json"
    existing = load_json(index_path) if index_path.exists() else {"daily": [], "weekly": []}
    daily = existing.get("daily", [])
    weekly = existing.get("weekly", [])
    if daily_path:
        daily.insert(0, {
            "title": f"દૈનિક વર્તમાન પ્રવાહ — {today.strftime('%d-%m-%Y')}",
            "period": today.strftime("%d-%m-%Y"), "mcq_count": next((len(doc.get("mcqs", [])) for doc in docs if doc["_date"] == today), 0),
            "url": "./downloads/" + daily_path.name
        })
    if weekly_path:
        weekly.insert(0, {
            "title": f"સાપ્તાહિક રિવિઝન — {today.strftime('%d-%m-%Y')}",
            "period": f"{(today - timedelta(days=6)).strftime('%d-%m')} થી {today.strftime('%d-%m-%Y')}",
            "mcq_count": sum(len(doc.get("mcqs", [])) for doc in docs if today - timedelta(days=6) <= doc["_date"] <= today),
            "url": "./downloads/" + weekly_path.name
        })
    def unique(items: list[dict]) -> list[dict]:
        seen, out = set(), []
        for item in items:
            if item.get("url") not in seen:
                seen.add(item.get("url"))
                out.append(item)
        return out[:60]
    write_json(index_path, {"updated_at": datetime.now(TIMEZONE).isoformat(), "daily": unique(daily), "weekly": unique(weekly)})

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--edition", choices=("auto", "daily", "weekly", "both"), default="auto")
    parser.add_argument("--date", help="Issue date YYYY-MM-DD (Asia/Kolkata)")
    args = parser.parse_args()
    today = date.fromisoformat(args.date) if args.date else datetime.now(TIMEZONE).date()
    docs = approved_documents()
    update_site_indexes(docs)

    today_doc = next((doc for doc in docs if doc["_date"] == today), None)
    daily_path = None
    weekly_path = None

    do_daily = args.edition in ("auto", "daily", "both")
    do_weekly = args.edition in ("weekly", "both") or (args.edition == "auto" and today.weekday() == 6)

    if do_daily and today_doc:
        daily_path = DOWNLOADS / f"daily-current-affairs-{today.isoformat()}.pdf"
        write_pdf([today_doc], f"દૈનિક વર્તમાન પ્રવાહ", "GSSSB CCE માટે પસંદ કરેલી દૈનિક નોંધ અને MCQ પ્રેક્ટિસ", daily_path)
    elif do_daily:
        print(f"No approved daily content for {today.isoformat()}; daily PDF skipped.")

    if do_weekly:
        start_date = today - timedelta(days=6)
        weekly_docs = [doc for doc in docs if start_date <= doc["_date"] <= today]
        if weekly_docs:
            weekly_path = DOWNLOADS / f"weekly-current-affairs-{today.isoformat()}.pdf"
            write_pdf(weekly_docs, "સાપ્તાહિક વર્તમાન પ્રવાહ", "છેલ્લા 7 દિવસની સંકલિત નોંધો અને પુનરાવર્તન MCQs", weekly_path)
        else:
            print("No approved content in the last 7 days; weekly PDF skipped.")

    update_pdf_index(today, daily_path, weekly_path, docs)
    print(f"Approved content days available: {len(docs)}")

if __name__ == "__main__":
    main()
