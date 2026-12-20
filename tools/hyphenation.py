"""Write the Azerbaijani hyphenation patterns for LibreOffice (hyph_az_AZ.dic).

Azerbaijani words are hyphenated by syllables, and every syllable has one
vowel.  A consonant before a vowel begins a syllable, so of the consonants
between two vowels only the last goes to the next line (ki-tab, mək-təb,
dost-luq, kont-rol), and two vowels side by side are split (mü-əl-lim).  No
break falls among the consonants a word begins with (knyaz, struk-tur), and
a syllable of one letter is never left at the end of a line or carried over
(ai-lə, not a-i-lə).

The patterns are Liang's, as TeX and libhyphen use them.  libhyphen needs
every pattern that another one contains folded into it, which its
substrings.pl does; substrings() below does the same.  The test words are
hyphenated with the patterns before the file is written.

Usage: python3 hyphenation.py OUTDIR
"""
import os
import sys

VOWELS = "aıoueəiöü"
CONSONANTS = "bcçdfgğhjklmnpqrsştvwxyz"
LEFT, RIGHT = 2, 2

# word, its hyphenation
TESTS = [
    "ki-tab", "mək-təb", "dost-luq", "azər-bay-can", "ai-lə", "mü-əl-lim", "uni-ver-si-tet",
    "kont-rol", "proq-ram", "knyaz", "struk-tur", "inst-ruk-tor", "sa-at", "ra-dio", "ata",
    "kas-sa", "əl-lər", "gə-lə-cə-yəm", "çö-rə-yi", "da-ğı", "tə-əs-süf", "po-e-zi-ya",
    "te-atr", "mə-də-niy-yət", "ba-kı", "şərq", "hə-yat", "is-tan-bul", "eks-pert", "spektr",
    "ab-zas", "qram-ma-ti-ka", "ki-tab-lar", "azər-bay-can-lı-la-rın",
]


def patterns():
    pats = [f"1{c}{v}" for c in CONSONANTS for v in VOWELS]   # ki-tab, mək-təb
    pats += [f"{v}1{w}" for v in VOWELS for w in VOWELS]     # mü-əl-lim
    pats += [f".{c}{d}2" for c in CONSONANTS for d in CONSONANTS]  # knyaz, struk-tur
    return pats


def split(pat):
    """'.kn2' -> ('.kn', [0, 0, 0, 2]): the letters, and the value before
    each letter and after the last."""
    letters, values = "", [0]
    for ch in pat:
        if ch.isdigit():
            values[-1] = int(ch)
        else:
            letters += ch
            values.append(0)
    return letters, values


def join(letters, values):
    return "".join((str(v) if v else "") + ch for v, ch in zip(values, letters)) + (str(values[-1]) if values[-1] else "")


def substrings(pats):
    """libhyphen's substrings.pl: for every pattern, and every prefix of it
    that ends where a pattern inside it ends, a pattern with the values of
    all the patterns inside that prefix."""
    table = dict(split(p) for p in pats)
    out = {}
    for letters in table:
        for i in range(len(letters)):
            for j in range(1, len(letters) - i + 1):
                sub = letters[i:i + j]
                if sub not in table:
                    continue
                new = letters[:i + j]
                values = out.setdefault(new, [0] * (len(new) + 1))
                # every place the inner pattern occurs in the prefix
                for k in range(len(new) - len(sub) + 1):
                    if new[k:k + len(sub)] == sub:
                        for n, v in enumerate(table[sub]):
                            values[k + n] = max(values[k + n], v)
    return [join(letters, values) for letters, values in out.items()]


def hyphenate(word, pats):
    table = dict(split(p) for p in pats)
    w = f".{word}."
    points = [0] * (len(w) + 1)
    for i in range(len(w)):
        for j in range(i + 1, len(w) + 1):
            values = table.get(w[i:j])
            if values:
                for n, v in enumerate(values):
                    points[i + n] = max(points[i + n], v)
    out = ""
    for m, ch in enumerate(word):
        if LEFT <= m <= len(word) - RIGHT and points[m + 1] % 2:
            out += "-"
        out += ch
    return out


def main(outdir):
    pats = substrings(patterns())
    wrong = [(t, hyphenate(t.replace("-", ""), pats)) for t in TESTS]
    wrong = [f"{got} (want {want})" for want, got in wrong if got != want]
    print(f"test words right: {len(TESTS) - len(wrong)} of {len(TESTS)}", " ".join(wrong))
    if wrong:
        return False
    with open(os.path.join(outdir, "hyph_az_AZ.dic"), "w", encoding="utf-8") as out:
        out.write(f"UTF-8\nLEFTHYPHENMIN {LEFT}\nRIGHTHYPHENMIN {RIGHT}\n")
        out.write("% Azerbaijani hyphenation patterns, written by tools/hyphenation.py\n")
        out.write("% https://github.com/ismatsamadov/hunspell-az\n")
        out.write("\n".join(pats) + "\n")
    print(f"{len(pats)} patterns written")
    return True


if __name__ == "__main__":
    sys.exit(0 if main(*sys.argv[1:2]) else 1)
