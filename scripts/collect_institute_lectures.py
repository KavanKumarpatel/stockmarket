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
 url=f"https://t.me/s/{src['telegram']}?limit=40"
 try:
  soup=BeautifulSoup(get(url),"html.parser"); items=[]
  for node in soup.select(".tgme_widget_message_wrap"):
   text=node.select_one(".tgme_widget_message_text")
   if not text: continue
   body=" ".join(text.stripped_strings)
   links=[]
   for a in node.select("a[href]"):
    href=a.get("href","")
    if href.startswith("https://") and ("youtube.com/" in href or "youtu.be/" in href or ".pdf" in href.lower()):
     links.append(href)
   video_ids=[]
   for link in links:
    m=YOUTUBE_RE.search(link)
    if m and m.group(1) not in video_ids: video_ids.append(m.group(1))
   date_node=node.select_one("time[datetime]")
   published=date_node.get("datetime","") if date_node else ""
   msg=node.get("data-post","")
   pdfs=[u for u in links if ".pdf" in u.lower()]
   # Telegram file widgets can expose a download URL in the message subtree.
   for a in node.select("a.tgme_widget_message_document_wrap[href], a.tgme_widget_message_video_player[href]"):
    h=a.get("href","")
    if h and h not in pdfs and ".pdf" in h.lower(): pdfs.append(h)
   relevant=("current affairs" in body.lower() or "करंट अफेअर्स" in body.lower() or "current affair" in body.lower() or "કરંટ અફેર્સ" in body or "daily current" in body.lower() or "current affairs" in body.lower())
   if not relevant and not video_ids and not pdfs: continue
   items.append({"title":body[:280],"published_at":published,"telegram_post":f"https://t.me/{msg}" if msg else url,"video_ids":video_ids,"pdf_urls":pdfs,"kind":"telegram"})
  return items
 except Exception:
  return []
def main():
 now=datetime.now(timezone.utc).isoformat()
 result={"updated_at":now,"timezone":"Asia/Kolkata","method":"Public YouTube RSS + public Telegram channel posts; metadata only","notice":"Video thumbnails are previews, not screenshots of lecture slides. Original lecture videos and institute PDFs remain on their source platforms.","sources":[]}
 for src in SOURCES:
  yt=yt_entries(src); tg=telegram_entries(src)
  videos={x["video_id"]:x for x in yt}
  for post in tg:
   for vid in post.get("video_ids",[]):
    videos.setdefault(vid,{"title":post["title"],"video_id":vid,"video_url":f"https://www.youtube.com/watch?v={vid}","published_at":post.get("published_at",""),"thumbnail":f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg","kind":"youtube+telegram"})
  result["sources"].append({**src,"videos":list(videos.values())[:30],"posts":tg[:30],"status":"ok" if yt or tg else "feed_unavailable","counts":{"videos":len(videos),"posts":len(tg),"pdf_links":sum(len(x.get("pdf_urls",[])) for x in tg)}})
 OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+chr(10),encoding="utf-8")
 print("Wrote source monitor:",OUT)
 for s in result["sources"]: print(s["name"],s["counts"],s["status"])
if __name__=="__main__": main()
