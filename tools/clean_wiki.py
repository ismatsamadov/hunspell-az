"""Strip wiki markup from MediaWiki article text, keeping the prose."""
import re

COMMENT = re.compile(r"<!--.*?-->", re.S)
REF = re.compile(r"<ref[^>/]*/>|<ref[^>]*>.*?</ref>", re.S | re.I)
SKIP_TAGS = re.compile(
    r"<(math|code|syntaxhighlight|source|pre|nowiki|gallery|timeline|score|chem|hiero|graph|mapframe)\b[^>]*>.*?</\1\s*>",
    re.S | re.I,
)
TAG = re.compile(r"<[^>]+>")
TEMPLATE = re.compile(r"\{\{[^{}]*\}\}")
TABLE = re.compile(r"\{\|[^{}]*?\|\}", re.S)
MEDIA = re.compile(
    r"\[\[\s*(?:file|image|fayl|şəkil|category|kateqoriya|media)\s*:[^\[\]]*(?:\[\[[^\[\]]*\]\][^\[\]]*)*\]\]",
    re.I,
)
INTERWIKI = re.compile(r"\[\[[a-z\-]{2,12}:[^\[\]]*\]\]")
LINK = re.compile(r"\[\[(?:[^\[\]|]*\|)?([^\[\]]*)\]\]")
EXTLINK = re.compile(r"\[(?:https?:)?//[^\s\]]+\s*([^\]]*)\]")
URL = re.compile(r"https?://\S+")
HEADING = re.compile(r"^=+\s*(.*?)\s*=+\s*$", re.M)
# bold and italics; removed, not spaced, so ''Coğrafiya''nın stays one word
EMPHASIS = re.compile(r"'{2,}")


def strip_nested(pattern, text):
    while True:
        new = pattern.sub(" ", text)
        if new == text:
            return text
        text = new


def clean(text):
    text = COMMENT.sub(" ", text)
    text = SKIP_TAGS.sub(" ", text)
    text = REF.sub(" ", text)
    text = strip_nested(TEMPLATE, text)
    text = strip_nested(TABLE, text)
    text = TAG.sub(" ", text)
    text = MEDIA.sub(" ", text)
    text = INTERWIKI.sub(" ", text)
    text = LINK.sub(r"\1", text)
    text = EXTLINK.sub(r"\1", text)
    text = URL.sub(" ", text)
    text = HEADING.sub(r"\1", text)
    text = EMPHASIS.sub("", text)
    return text


