"""Build the compact JSON feed polled by TRMNL."""

import html
from html.parser import HTMLParser
import json
import time
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

import requests


FEED_URL = "https://techzei.com/feed/"
CONTENT = "{http://purl.org/rss/1.0/modules/content/}encoded"
MAX_FEED_BYTES = 2_000_000
MAX_RESULT_BYTES = 90_000


class ArticleText(HTMLParser):
    """Keep actual paragraphs; discard styles, scripts, captions and tables."""

    OMIT = {"script", "style", "noscript", "svg", "figure", "table"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hidden = []
        self.paragraph = None
        self.paragraphs = []
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag in self.OMIT:
            self.hidden.append(tag)
        if self.hidden:
            return
        if tag == "p":
            self.finish_paragraph()
            self.paragraph = []
        elif tag == "br":
            self.handle_data(" ")

    def handle_endtag(self, tag):
        if self.hidden:
            if tag == self.hidden[-1]:
                self.hidden.pop()
            return
        if tag == "p":
            self.finish_paragraph()
        if tag in {"p", "div", "h1", "h2", "h3", "li"}:
            self.text.append(" ")

    def handle_data(self, value):
        if not self.hidden:
            self.text.append(value)
            if self.paragraph is not None:
                self.paragraph.append(value)

    def finish_paragraph(self):
        if self.paragraph is not None:
            value = clean("".join(self.paragraph))
            if value:
                self.paragraphs.append(value)
            self.paragraph = None


def clean(value):
    return " ".join(value.replace("₹", "Rs ").split())


def article_text(markup):
    parser = ArticleText()
    parser.feed(markup or "")
    parser.close()
    parser.finish_paragraph()
    return parser.paragraphs, clean("".join(parser.text))


def truncate(value, limit):
    # Same visible limits and ellipsis as the original Liquid layouts.
    return value if len(value) <= limit else value[:limit - 3] + "..."


def parse_feed(raw):
    if len(raw) > MAX_FEED_BYTES:
        raise ValueError("Techzei RSS exceeds the Serverless download budget")
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ValueError("Unexpected XML declarations in Techzei RSS")
    root = ET.fromstring(raw)
    if root.tag != "rss" or root.find("channel") is None:
        raise ValueError("Expected a Techzei RSS channel")

    items = []
    for node in root.findall("./channel/item")[:5]:
        title = clean(html.unescape(node.findtext("title") or ""))
        link = (node.findtext("link") or "").strip()
        url = urlsplit(link)
        if not title or len(link) > 2048 or url.scheme not in {"http", "https"} or not url.netloc:
            raise ValueError("Techzei RSS contains an invalid article title or link")
        item = {
            "title": truncate(title, 500),
            "link": link,
            "pubDate": (node.findtext("pubDate") or "").strip()[:128],
        }
        if not items:
            paragraphs, _ = article_text(node.findtext(CONTENT) or "")
            if not paragraphs:
                paragraphs, fallback = article_text(node.findtext("description") or "")
                if not paragraphs and fallback:
                    paragraphs = [fallback]
            item["paragraphs"] = [truncate(p, limit) for p, limit in zip(paragraphs, (280, 185))]
        items.append(item)

    if not items:
        raise ValueError("Techzei RSS has no articles; refusing to replace the last good screen")
    result = {"items": items}
    # Measure conservatively, including JSON Unicode escapes, before returning.
    if len(json.dumps(result, ensure_ascii=True).encode("utf-8")) >= MAX_RESULT_BYTES:
        raise ValueError("Trimmed Techzei data exceeds the 90 KB safety budget")
    return result


def fetch_feed():
    started = time.monotonic()
    headers = {
        "User-Agent": "Techzei-TRMNL/1.1 (+https://github.com/Techzei/techzei-trmnl-dashboard)",
        "Accept": "application/rss+xml, application/xml;q=0.9, text/xml;q=0.8",
    }
    with requests.get(FEED_URL, headers=headers, timeout=(1, 2), stream=True) as response:
        response.raise_for_status()
        chunks = []
        size = 0
        for chunk in response.iter_content(chunk_size=16384):
            size += len(chunk)
            if size > MAX_FEED_BYTES or time.monotonic() - started > 3.8:
                raise ValueError("Techzei RSS exceeded the download/time budget")
            chunks.append(chunk)
    return parse_feed(b"".join(chunks))


if __name__ == "__main__":
    from pathlib import Path
    target = Path(__file__).resolve().parents[1] / "data/latest.json"
    result = fetch_feed()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(result['items'])} articles to {target}")
