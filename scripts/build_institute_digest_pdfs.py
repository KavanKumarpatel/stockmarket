#!/usr/bin/env python3
"""Build daily institute lecture index PDFs. Thumbnails are video previews, not slide screenshots."""
import json, os, tempfile, requests
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"web/data/source-monitor.json"
OUT=ROOT/"web/downloads"
HEADERS={"User-Agent":"Mozilla/5.0 CCEStudyArchive"}

def main():
    data=json.loads(DATA.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True,exist_ok=True)
    day=data.get("updated_at","")[:10] or "latest"
    font_path="/usr/share/fonts/truetype/noto/NotoSansGujarati-Regular.ttf"
    font="Helvetica"
    if os.path.exists(font_path):
        try:
            pdfmetrics.registerFont(TTFont("Gujarati",font_path)); font="Gujarati"
        except Exception: pass
    styles=getSampleStyleSheet()
    title=ParagraphStyle("GTitle",parent=styles["Title"],fontName=font,fontSize=22,leading=28,textColor=colors.HexColor("#14233d"),alignment=TA_LEFT)
    body=ParagraphStyle("GBody",parent=styles["BodyText"],fontName=font,fontSize=10,leading=15,textColor=colors.HexColor("#26354a"))
    small=ParagraphStyle("GSmall",parent=body,fontSize=8,leading=11,textColor=colors.HexColor("#64748b"))
    for source in data.get("sources",[]):
        path=OUT/f"{source['id']}-lecture-monitor-{day}.pdf"
        doc=SimpleDocTemplate(str(path),pagesize=(297*mm,167*mm),rightMargin=12*mm,leftMargin=12*mm,topMargin=10*mm,bottomMargin=10*mm)
        story=[Paragraph(source["name"]+" — Daily Lecture Monitor",title),Spacer(1,3*mm),Paragraph("Collection date: "+day+" | Public YouTube RSS and Telegram metadata",small),Spacer(1,5*mm)]
        videos=source.get("videos",[])[:10]
        for v in videos:
            preview="Video thumbnail preview"
            tmp=None
            try:
                response=requests.get(v.get("thumbnail",""),headers=HEADERS,timeout=12)
                if response.ok:
                    tmp=tempfile.NamedTemporaryFile(delete=False,suffix=".jpg")
                    tmp.write(response.content); tmp.close()
                    preview=Image(tmp.name,width=62*mm,height=35*mm)
            except Exception: pass
            title_text=(v.get("title") or "Current Affairs lecture").replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
            date=(v.get("published_at") or "")[:16].replace("T"," ")
            url=v.get("video_url","#")
            right=[Paragraph("<b>"+title_text+"</b>",body),Spacer(1,2*mm),Paragraph(date,small),Spacer(1,2*mm),Paragraph('<link href="'+url+'" color="#e35f38">Open original YouTube video ↗</link>',small)]
            table=Table([[preview,right]],colWidths=[67*mm,193*mm],rowHeights=[40*mm])
            table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),colors.HexColor("#f1f5f9")),("BOX",(0,0),(-1,-1),0.5,colors.HexColor("#dbe3ed")),("VALIGN",(0,0),(-1,-1),"MIDDLE"),("LEFTPADDING",(0,0),(-1,-1),4*mm),("RIGHTPADDING",(0,0),(-1,-1),4*mm),("TOPPADDING",(0,0),(-1,-1),2*mm),("BOTTOMPADDING",(0,0),(-1,-1),2*mm)]))
            story.extend([table,Spacer(1,3*mm)])
        if not videos: story.append(Paragraph("No current video items were returned by the public YouTube RSS feed in this collection run.",body))
        story.extend([Spacer(1,3*mm),Paragraph("This is an automated source index. Images are YouTube thumbnail previews, not screenshots of lecture slides. Original videos and institute PDFs remain hosted by their publishers.",small)])
        doc.build(story)
        source["daily_digest_pdf"]="./downloads/"+path.name
        print("Built",path)
    DATA.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__": main()
