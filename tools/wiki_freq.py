"""Count the word forms in the articles of an Azerbaijani Wikipedia dump.

A suffix after a hyphen on a number or an abbreviation (2006-cı, BMT-nin) is
counted with its hyphen (-cı), apart from the words.

For every form, lower-cased the Azerbaijani way (I -> ı, İ -> i), write how
often it occurs, in how many articles, and how often it is capitalised in the
middle of a sentence (a sign of a proper name), how often it is written all
in lower case, and how often all in capitals (a sign of an abbreviation).

Usage: python3 wiki_freq.py DUMP.xml.bz2 OUT.tsv
"""
import bz2
import os
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clean_wiki import clean  # noqa: E402

# A word is a run of letters of any alphabet, with apostrophes inside it
# (old spellings such as mə'na).  Only words of Azerbaijani letters without an
# apostrophe are counted: a word with é or ñ is foreign, and cutting it at
# the foreign letter would leave fragments (Université -> universit).
WORD = re.compile(r"[^\W\d_]+(?:['’ʼ][^\W\d_]+)*")
AZ_WORD = re.compile("[A-Za-zÇçƏəĞğİıÖöŞşÜü]+")
# soft hyphens and zero-width characters inside words (Azə\u00adrbaycan)
INVISIBLE = re.compile("[\u00ad\u200b-\u200d\u2060\ufeff]")
REDIRECT = re.compile(r"^\s*#[\w-]+\s*:?\s*\[\[")
ENDERS = ".!?\n*#|:;…"
OPENERS = " \t\"'«“„‘([{"


def lower_az(word):
    return word.replace("I", "ı").replace("İ", "i").lower()


def suffix_after_hyphen(text, start, tok):
    """Is tok a suffix after a hyphen on a number or an abbreviation (2006-cı,
    BMT-nin)?  It belongs to that word, so it is counted as -cı, not as a word."""
    if start < 2 or text[start - 1] != "-" or not tok.islower():
        return False
    j = start - 2
    while j >= 0 and text[j].isalnum():
        j -= 1
    before = text[j + 1:start - 1]
    return before.isdigit() or (len(before) >= 2 and before.isupper())


count, docs, capmid, lower, caps = Counter(), Counter(), Counter(), Counter(), Counter()
pages = 0
with bz2.open(sys.argv[1], "rb") as f:
    for _, elem in ET.iterparse(f, events=("end",)):
        if not elem.tag.endswith("}page"):
            continue
        ns = elem.findtext("{*}ns")
        redirect = elem.find("{*}redirect") is not None
        raw = elem.findtext("{*}revision/{*}text") or ""
        elem.clear()
        if ns != "0" or redirect or REDIRECT.match(raw):
            continue
        pages += 1
        text = INVISIBLE.sub("", unicodedata.normalize("NFC", clean(raw)))
        seen = set()
        for m in WORD.finditer(text):
            tok = m.group(0)
            if not AZ_WORD.fullmatch(tok):
                continue
            w = lower_az(tok)
            if suffix_after_hyphen(text, m.start(), tok):
                w = "-" + w
            count[w] += 1
            seen.add(w)
            if tok == w:
                lower[w] += 1
            elif len(tok) > 1 and tok == tok.upper():
                caps[w] += 1
            if tok[0].isupper():
                j = m.start() - 1
                while j >= 0 and text[j] in OPENERS:
                    j -= 1
                if j >= 0 and text[j] not in ENDERS:
                    capmid[w] += 1
        docs.update(seen)
with open(sys.argv[2], "w", encoding="utf-8") as out:
    out.write(f"# pages={pages}\n")
    for w, n in count.most_common():
        if n < 2:
            break
        out.write(f"{w}\t{n}\t{docs[w]}\t{capmid[w]}\t{lower[w]}\t{caps[w]}\n")
print(f"pages={pages} forms={len(count)}", file=sys.stderr)
