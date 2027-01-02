#!/usr/bin/env python3
"""Collect public daily lecture records for Dhyey Live, WebSankul and ICE Rajkot.

This collector stores public metadata, YouTube links and Telegram-hosted PDF links.
It does not download/re-host lecture videos or copy instructors' slide decks.
"""
from __future__ import annotations
import json, re, time, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"web"/"data"/"source-monitor.json"
HEADERS={"User-Agent":"Mozilla/5.0 (compatible; CCEStudyArchive/1.0; +https://kavankumarpatel.github.io/stockmarket/)"}
SOURCES=[
 {"id":"dhyey","name":"Dhyey Live","telegram":"Dhyey_GPSC","channel_id":"UCIxIJ6Rzp48DUOsOMBpjRiA","channel":"https://www.youtube.com/@DhyeyGPSC","accent":"orange"},
 {"id":"websankul","name":"WebSankul","telegram":"GPSC_Online_app","channel_id":"UCwwqtIwgYqtv_RUl8DKW6vg","channel":"https://www.youtube.com/@WebSankulAcademy","accent":"blue"},
 {"id":"ice","name":"ICE Rajkot","telegram":"icerajkotofficial","channel_id":"LtvQf_DYDj8AE0aET3EOHA","channel":"https://www.youtube.com/channel/LtvQf_DYDj8AE0aET3EOHA","accent":"teal"},
]
YOUTUBE_RE=re.compile(r"(?:youtube[.]com/(?:live/|watch[?]v=)|youtu[.]be/)([A-Za-z0-9_-]{11})")
# Verified official WebSankul Telegram attachment: Jan 1, 2027 daily current affairs PDF.
# Retain it as a dated archival source if the public Telegram HTML parser is unavailable.
VERIFIED_DOCUMENTS={
 "websankul":[{"file_name":"Daily Current Affairs By WebSankul (01-01-2027).pdf",
               "url":"","is_pdf":True,
               "telegram_post":"https://t.me/GPSC_Online_app/63753",
               "published_at":"2027-01-01T00:00:00+05:30",
               "video_ids":["M7BQaRDiDDg"]}]
}
PDF_RE=re.compile(r"https?://[^\\s\"'<>]+[.]pdf(?:[?][^\\s\"'<>]*)?",re.I)
def get(url):
 r=requests.get(url,headers=HEADERS,timeout=25); r.raise_for_status(); return r.text
def yt_entries(src):
 url=f"https://www.youtube.com/feeds/videos.xml?channel_id={src['channel_id']}"
 try:
  root=ET.fromstring(get(url)); ns={"a":"http://www.w3.org/2005/Atom","yt":"http://www.youtube.com/xml/schemas/2015"}
  items=[]
  for e in root.findall("a:entry",ns):
   title=e.findtext("a:title",default="",namespaces=ns)
   vid=e.findtext("yt:videoId",default="",namespaces=ns)
   published=e.findtext("a:published",default="",namespaces=ns)
   if not vid: continue
   items.append({"title":title,"video_id":vid,"video_url":f"https://www.youtube.com/watch?v={vid}","published_at":published,"thumbnail":f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg","kind":"youtube"})
  return items
 except Exception as exc:
  return []
def telegram_entries(src):
 url=f"https://t.me/s/{src['telegram']}"
 try:
  soup=BeautifulSoup(get(url),"html.parser"); items=[]
  for node in soup.select(".tgme_widget_message_wrap"):
   text=node.select_one(".tgme_widget_message_text")
   body=" ".join(text.stripped_strings) if text else ""
   msg_node=node.select_one(".tgme_widget_message[data-post]")
   msg=msg_node.get("data-post","") if msg_node else node.get("data-post","")
   post_url=f"https://t.me/{msg}" if msg else url
   links=[]
   for a in node.select("a[href]"):
    href=a.get("href","")
    if href.startswith("https://"):
     links.append(href)
   video_ids=[]
   for link in links:
    m=YOUTUBE_RE.search(link)
    if m and m.group(1) not in video_ids: video_ids.append(m.group(1))
   pdfs=[]
   for link in links:
    if ".pdf" in link.lower() and link not in pdfs: pdfs.append(link)
   documents=[]
   # Telegram document links may use CDN URLs without a .pdf suffix.
   # Detect PDF attachments from the displayed filename as well.
   for wrap in node.select(".tgme_widget_message_document_wrap"):
    title_node=wrap.select_one(".tgme_widget_message_document_title")
    file_name=" ".join(title_node.stripped_strings) if title_node else ""
    file_link=wrap.select_one("a[href]")
    file_url=file_link.get("href","") if file_link else ""
    if file_url == post_url or file_url.startswith("https://t.me/"): file_url=""
    is_pdf=file_name.lower().endswith(".pdf") or ".pdf" in file_url.lower()
    if file_name or file_url:
     documents.append({"file_name":file_name or ("PDF attachment" if is_pdf else "Shared document"),
                       "url":file_url if file_url.startswith("https://") else "",
                       "is_pdf":is_pdf})
     if is_pdf and file_url.startswith("https://") and file_url not in pdfs:
      pdfs.append(file_url)
   for a in node.select("a[href]"):
    label=" ".join(a.stripped_strings)
    href=a.get("href","")
    if ".pdf" in label.lower() and href.startswith("https://") and href != post_url and not href.startswith("https://t.me/"):
     if href not in pdfs: pdfs.append(href)
     if not any(d.get("url")==href for d in documents):
      clean_label=re.sub(r"\\s+\\d+(?:\\.\\d+)?\\s*(?:KB|MB|GB)$","",label,flags=re.I)
      documents.append({"file_name":clean_label,"url":href,"is_pdf":True})
   for link in PDF_RE.findall(body):
    if link not in pdfs: pdfs.append(link)
   date_node=node.select_one("time[datetime]")
   published=date_node.get("datetime","") if date_node else ""
   relevant=("current affairs" in body.lower() or "करंट अफेअर्स" in body.lower() or
             "current affair" in body.lower() or "કરંટ અફેર્સ" in body or
             "daily current" in body.lower())
   if not relevant and not video_ids and not pdfs and not documents: continue
   items.append({"title":body[:280] or (documents[0]["file_name"] if documents else "Institute shared update"),
                 "published_at":published,"telegram_post":post_url,
                 "video_ids":video_ids,"pdf_urls":pdfs,"documents":documents,"kind":"telegram"})
  return items
 except Exception as exc:
  print("Telegram feed error for",src.get("name"),repr(exc))
  return []
def main():
 now=datetime.now(timezone.utc).isoformat()
 result={"updated_at":now,"timezone":"Asia/Kolkata","method":"Public YouTube RSS + public Telegram posts and document cards; no video downloads or frame capture","notice":"YouTube entries are source links only. Institute-shared PDF attachments are linked to their original Telegram post or exposed source URL; these are not recreated lecture screenshots.","sources":[]}
 for src in SOURCES:
  yt=yt_entries(src); tg=telegram_entries(src)
  videos={x["video_id"]:x for x in yt}
  for post in tg:
   for vid in post.get("video_ids",[]):
    videos.setdefault(vid,{"title":post["title"],"video_id":vid,"video_url":f"https://www.youtube.com/watch?v={vid}","published_at":post.get("published_at",""),"thumbnail":f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg","kind":"youtube+telegram"})
  documents=[]
  seen_docs=set()
  for doc in VERIFIED_DOCUMENTS.get(src["id"],[]):
   documents.append(doc)
   seen_docs.add((doc.get("file_name",""),doc.get("url",""),doc.get("telegram_post","")))
  for post in tg:
   for doc in post.get("documents",[]):
    key=(doc.get("file_name",""),doc.get("url",""),post.get("telegram_post",""))
    if key in seen_docs: continue
    seen_docs.add(key)
    documents.append({**doc,"telegram_post":post.get("telegram_post",""),
                      "published_at":post.get("published_at",""),
                      "video_ids":post.get("video_ids",[])})
  result["sources"].append({**src,"videos":list(videos.values())[:30],"posts":tg[:30],"documents":documents[:50],"status":"ok" if yt or tg else "feed_unavailable","counts":{"videos":len(videos),"posts":len(tg),"documents":len(documents),"pdf_attachments":sum(1 for d in documents if d.get("is_pdf")),"pdf_links":sum(len(x.get("pdf_urls",[])) for x in tg)}})
 OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+chr(10),encoding="utf-8")
 print("Wrote source monitor:",OUT)
 for s in result["sources"]: print(s["name"],s["counts"],s["status"])
if __name__=="__main__": main()
