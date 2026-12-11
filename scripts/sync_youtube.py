"""Fetch the channel's videos and write them into www/index.html and www/videos.json.

Uses the public RSS feed (latest 15, with descriptions) and, when available,
yt-dlp to list every older upload too. No API key needed.
"""
import json, re, subprocess, sys, urllib.request, xml.etree.ElementTree as ET
from pathlib import Path

CHANNEL_ID = "UCR1WDE2uu33Hm7Wq9G01rNg"
HANDLE_URL = "https://www.youtube.com/@ajaysingh_52/videos"
ROOT = Path(__file__).resolve().parent.parent
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015",
      "media": "http://search.yahoo.com/mrss/"}


HIDDEN = ROOT / "scripts/hidden_videos.txt"


def clean_title(t: str) -> str:
    """Drop hashtags and @mentions; fall back to a plain label if nothing readable is left."""
    t = re.sub(r"[#@][\w\u0900-\u097F_.-]+", "", t or "")
    t = re.sub(r"\s+", " ", t).strip(" |-–—")
    return t if re.search(r"[A-Za-z\u0900-\u097F0-9]", t) else "Janprerna Foundation"


def caption_from(desc: str) -> str:
    for line in (desc or "").splitlines():
        line = line.strip()
        if line and not line.startswith(("http", "#")):
            return line if len(line) <= 110 else line[:107] + "…"
    return ""


def from_rss():
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        root = ET.fromstring(urllib.request.urlopen(req, timeout=30).read())
    except Exception as exc:
        print("RSS failed:", exc, file=sys.stderr)
        return []
    out = []
    for e in root.findall("a:entry", NS):
        vid = e.findtext("yt:videoId", namespaces=NS)
        grp = e.find("media:group", NS)
        desc = grp.findtext("media:description", default="", namespaces=NS) if grp is not None else ""
        out.append({"id": vid, "title": e.findtext("a:title", namespaces=NS),
                    "caption": caption_from(desc), "published": e.findtext("a:published", namespaces=NS),
                    "thumb": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"})
    return out


def from_ytdlp():
    try:
        r = subprocess.run(["yt-dlp", "--flat-playlist", "-J", HANDLE_URL],
                           capture_output=True, text=True, timeout=300)
        data = json.loads(r.stdout)
    except Exception as exc:  # network or bot check: keep RSS result
        print("yt-dlp skipped:", exc, file=sys.stderr)
        return []
    return [{"id": e["id"], "title": e.get("title") or "", "caption": "", "published": "",
             "thumb": f"https://i.ytimg.com/vi/{e['id']}/hqdefault.jpg"}
            for e in data.get("entries") or [] if e.get("id")]


def main():
    rss = from_rss()
    seen = {v["id"] for v in rss}
    videos = rss + [v for v in from_ytdlp() if v["id"] not in seen]
    hidden = {l.strip() for l in HIDDEN.read_text().splitlines() if l.strip() and not l.startswith("#")} if HIDDEN.exists() else set()
    videos = [dict(v, title=clean_title(v["title"])) for v in videos if v["id"] not in hidden]
    print(f"{len(rss)} from RSS, {len(videos)} total")
    if not videos:
        print("No videos found; leaving files unchanged")
        return
    (ROOT / "www/videos.json").write_text(json.dumps(videos, ensure_ascii=False, indent=1) + "\n")
    page = ROOT / "www/index.html"
    html = page.read_text()
    blob = json.dumps(videos, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\!--")
    new = re.sub(r"<!--yt-data-->.*?<!--/yt-data-->", lambda m: f"<!--yt-data-->{blob}<!--/yt-data-->", html, count=1, flags=re.S)
    page.write_text(new)


if __name__ == "__main__":
    main()
