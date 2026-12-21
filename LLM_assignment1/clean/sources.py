"""Readers that turn each raw source into a stream of plain-text documents.

Every reader yields one str per document, with "\n" between paragraphs and no
markup. Normalisation and filtering happen later, in clean_sources.py.
"""
import bz2
import gzip
import html
import json
import lzma
import os
import re
import xml.etree.ElementTree as ET

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RAW = os.path.join(ROOT, "data", "raw")

# ---------------------------------------------------------------- wiki markup

COMMENT = re.compile(r"<!--.*?-->", re.S)
REF = re.compile(r"<ref[^>/]*/>|<ref[^>]*>.*?</ref>", re.S | re.I)
DROP_BLOCK = re.compile(r"<(gallery|math|syntaxhighlight|source|score|timeline|templatedata|graph|mapframe)[^>]*>.*?</\1>",
                        re.S | re.I)
TEMPLATE = re.compile(r"\{\{[^{}]*\}\}")
TABLE = re.compile(r"\{\|.*?\|\}", re.S)
# File / image / category links; captions may hold one level of nested links.
MEDIA_LINK = re.compile(
    r"\[\[\s*(?:file|image|category|media|فائل|تصویر|زمرہ|ملف|زمرة)\s*:[^\[\]]*(?:\[\[[^\[\]]*\]\][^\[\]]*)*\]\]",
    re.I)
PIPED_LINK = re.compile(r"\[\[[^\[\]|]*\|([^\[\]]*)\]\]")
LINK = re.compile(r"\[\[([^\[\]]*)\]\]")
EXT_LINK_TEXT = re.compile(r"\[(?:https?:)?//[^\s\]]+\s+([^\]]*)\]")
EXT_LINK = re.compile(r"\[(?:https?:)?//[^\]]*\]|https?://\S+")
HEADING = re.compile(r"^(=+)\s*(.*?)\s*\1\s*$", re.M)
TAG = re.compile(r"<[^>]+>")
QUOTES = re.compile(r"'{2,}")
MAGIC = re.compile(r"__[A-Z]+__")
LIST_MARK = re.compile(r"^[*#:;]+\s*", re.M)
# Sections after which a Wikipedia article holds only references and links.
END_SECTIONS = re.compile(
    r"^=+\s*(حوالہ جات|حوالے|حواشی|بیرونی روابط|بیرونی رابطے|مزید دیکھیے|مزید دیکھیں|مآخذ|کتابیات|"
    r"references|external links|see also)\s*=+\s*$", re.M | re.I)


def strip_wiki(text):
    """Turn wikitext into plain text."""
    end = END_SECTIONS.search(text)
    if end:
        text = text[:end.start()]
    text = COMMENT.sub("", text)
    text = REF.sub("", text)
    text = DROP_BLOCK.sub("", text)
    for _ in range(10):  # templates nest; remove innermost first
        text, n = TEMPLATE.subn("", text)
        if not n:
            break
    text = TABLE.sub("", text)
    text = MEDIA_LINK.sub("", text)
    text = PIPED_LINK.sub(r"\1", text)
    text = LINK.sub(r"\1", text)
    text = EXT_LINK_TEXT.sub(r"\1", text)
    text = EXT_LINK.sub("", text)
    text = HEADING.sub(r"\2", text)
    text = TAG.sub("", text)
    text = QUOTES.sub("", text)
    text = MAGIC.sub("", text)
    text = LIST_MARK.sub("", text)
    return html.unescape(text)


def wiki_dump(path, namespaces):
    """Yield the wikitext of every non-redirect page in the given namespaces."""
    with bz2.open(path, "rb") as f:
        ns = redirect = None
        for event, elem in ET.iterparse(f, events=("end",)):
            tag = elem.tag.rsplit("}", 1)[-1]
            if tag == "ns":
                ns = int(elem.text)
            elif tag == "redirect":
                redirect = True
            elif tag == "text":
                if ns in namespaces and not redirect and elem.text:
                    yield elem.text
            elif tag == "page":
                ns = redirect = None
                elem.clear()


# ---------------------------------------------------------------- readers

def wikipedia():
    return wiki_dump(os.path.join(RAW, "wikipedia", "urwiki-latest-pages-articles.xml.bz2"), {0})


def wikisource():
    # 0 = main (works), 104 = transcribed book pages
    return wiki_dump(os.path.join(RAW, "wikisource", "urwikisource-latest-pages-articles.xml.bz2"), {0, 104})


def voa():
    with open(os.path.join(RAW, "voa", "articles.jsonl"), encoding="utf-8") as f:
        for line in f:
            try:
                a = json.loads(line)
            except ValueError:
                continue  # half-written last line
            yield a["title"] + "\n" + a["text"]


def cc100():
    """CC-100 separates documents with a blank line."""
    with lzma.open(os.path.join(RAW, "cc100", "ur.txt.xz"), "rt", encoding="utf-8", errors="replace") as f:
        doc = []
        for line in f:
            if line.strip():
                doc.append(line)
            elif doc:
                yield "".join(doc)
                doc = []
        if doc:
            yield "".join(doc)


UFAL_DOC_LINES = 30
UFAL_SPACE_BEFORE = re.compile(r" +([۔،؟!؛:,.)\]])")
UFAL_SPACE_AFTER = re.compile(r"([(\[]) +")


def ufal():
    """UFAL is shuffled single sentences, tokenised with spaces around punctuation.

    There are no document boundaries, so every UFAL_DOC_LINES consecutive
    sentences form one pseudo-document; the spaces are removed before punctuation.
    """
    with gzip.open(os.path.join(RAW, "ufal", "urdu-plain-text-corpus.gz"), "rt", encoding="utf-8",
                   errors="replace") as f:
        doc = []
        for line in f:
            line = UFAL_SPACE_AFTER.sub(r"\1", UFAL_SPACE_BEFORE.sub(r"\1", line.strip()))
            if line:
                doc.append(line)
            if len(doc) == UFAL_DOC_LINES:
                yield "\n".join(doc)
                doc = []
        if doc:
            yield "\n".join(doc)


# name -> (reader, needs wiki markup stripping)
SOURCES = {
    "voa": (voa, False),
    "wikisource": (wikisource, True),
    "wikipedia": (wikipedia, True),
    "ufal": (ufal, False),
    "cc100": (cc100, False),
}
