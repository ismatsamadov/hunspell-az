"""Count the word forms in the articles of an Azerbaijani Wikipedia dump.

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
import xml.etree.ElementTree as ET
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clean_wiki import clean  # noqa: E402

WORD = re.compile("[A-Za-zÇçƏəĞğİıÖöŞşÜü]+")
REDIRECT = re.compile(r"^\s*#[\w-]+\s*:?\s*\[\[")
ENDERS = ".!?\n*#|:;…"
OPENERS = " \t\"'«“„‘([{"


def lower_az(word):
    return word.replace("I", "ı").replace("İ", "i").lower()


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
        text = clean(raw)
        seen = set()
        for m in WORD.finditer(text):
            tok = m.group(0)
            w = lower_az(tok)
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
