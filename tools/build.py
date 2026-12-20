"""Build az_AZ.aff and az_AZ.dic.

Stems come from the Aspell word list and from word forms of the Azerbaijani
Wikipedia: a stem is kept when the corpus shows it with suffixes, and
dropped when it is itself an inflected form of a shorter stem.

Usage: python3 build.py work/freq.tsv OUTDIR [--english WORDS] [--why w1,w2]

--english is a list of English words (default /usr/share/dict/words, if
present); words of plain Latin letters on it are not taken from the corpus
unless they take Azerbaijani suffixes.  --why says why each word is in or
out; OUTDIR/decisions.tsv has the same for every stem seen 5 times or more.
"""
import bisect
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from az_morph import (CASES, CASES_AFTER_3SG, DUMMY, FOUR, LETTERS,  # noqa: E402
                      VOWELS, endings, last_vowel, passive_stem, realise,
                      word_class)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLASSES = [(h, f) for h in "aoeö" for f in "CV"]
CODE = {c: str(i + 1) for i, c in enumerate(CLASSES)}
# Two-character flags (FLAG long): N full noun, C noun with consonant-initial
# endings only, W noun with vowel-initial endings only; V, D, E the same for verbs.
FLAG = {("N", "all"): "N", ("N", "cons"): "C", ("N", "vow"): "W",
        ("V", "all"): "V", ("V", "cons"): "D", ("V", "vow"): "E"}
NEEDAFFIX = "ZZ"
HYPHEN = "HY"  # suffixes after a hyphen: BMT-nin, XIX-cu, km-dən
NOSUGGEST = "NS"  # accepted, never suggested


def lower_az(word):
    return word.replace("I", "ı").replace("İ", "i").lower()


AZ_ONLY = set("əıöüşçğxq")
PLAIN = str.maketrans("əıöüşçğ", "eiouscg")


def marks(word):
    return sum(ch in "əıöüşçğ" for ch in word)


def upper_az(word):
    return "".join({"i": "İ", "ı": "I"}.get(ch, ch.upper()) for ch in word)


def upper_first(word):
    first = {"i": "İ", "ı": "I"}.get(word[0], word[0].upper())
    return first + word[1:]


def load_freq(path):
    freq = {}
    for line in open(path, encoding="utf-8"):
        if line.startswith("#"):
            continue
        w, n, d, cap, low, caps = line.rstrip("\n").split("\t")
        freq[w] = (int(n), int(d), int(cap), int(low), int(caps))
    return freq


def load_words(path, stop=False):
    out = set()
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if stop:
            line = line.lstrip("| ").split("|")[0].strip()
        if line and set(lower_az(line)) <= LETTERS:
            out.add(lower_az(line))
    return out


def main(freq_path, outdir, english_path="/usr/share/dict/words", why_words=()):
    freq = load_freq(freq_path)
    english_words = set()
    if english_path and os.path.exists(english_path):
        english_words = {lower_az(w.strip()) for w in open(english_path, encoding="utf-8", errors="ignore")}

    class English:
        """An English word, or one with -s, -es, -ed, -ing, -ly after an English word."""
        def __contains__(self, w):
            if w in english_words:
                return True
            for suf in ("s", "es", "ed", "ing", "ly", "d"):
                if w.endswith(suf) and w[:-len(suf)] in english_words:
                    return True
            return False

    english = English()
    aspell = load_words(os.path.join(ROOT, "sources/aspell-az-0.02/words.txt"))
    stop = load_words(os.path.join(ROOT, "sources/snowball-stop.txt"), stop=True)

    end = {k: {c: endings(k, c) for c in CLASSES} for k in "NV"}
    maxend = max(len(e) for k in end for c in end[k] for e in end[k][c])

    # suffixes written after a hyphen on abbreviations, Roman numerals and
    # units (BMT-nin, ABŞ-a, XIX-cu, km-dən).  The hyphen belongs to the
    # suffix.  Every vowel harmony is allowed, since it follows how the
    # abbreviation is read.
    chains = [[c] for c in CASES] + [["lAr"]] + [["lAr", c] for c in CASES]
    chains += [["(s)I"]] + [["(s)I", c] for c in CASES_AFTER_3SG] + [["dIr"], ["dA", "kI"]]
    for o in ("cI", "ncI"):
        chains += [[o], [o, "(s)I"], [o, "dIr"], [o, "lAr"]] + [[o, c] for c in CASES]
    chains += [["dAk"], ["lI"], ["lIQ"]]  # 2006-dək, 10-lu, 100-lük
    hyphen_suffixes = sorted("-" + s for s in
                             {realise(DUMMY[c], ch)[len(DUMMY[c]):] for c in CLASSES for ch in chains} - {""})
    # Cut off at the hyphen they look like words (2006-cı, BMT-nin), and the
    # Aspell list has some of them too, but they are not stems.  They stay
    # words that are never suggested: LibreOffice checks the suffix on its
    # own after a quote or a percent sign ("Neftçi"-nin, 15%-i).  These few
    # are words as well: su, un (flour), ün, in (lair), dən (grain), dan
    # (dawn), sini (tray), dur (stop!).
    fragments = {s[1:] for s in hyphen_suffixes} - stop - set(LETTERS) - {
        "su", "un", "ün", "in", "dən", "dan", "sini", "dur"}

    def count(w):
        return freq.get(w, (0, 0, 0, 0, 0))[0]

    def abbreviation(w):
        n, *_, caps = freq.get(w, (0, 0, 0, 0, 0))
        return n and caps >= 0.5 * n

    def splits(w):
        """Every way a form splits into a stem and a non-empty ending."""
        for i in range(max(2, len(w) - maxend), len(w)):
            stem, e = w[:i], w[i:]
            cls = word_class(stem)
            if cls:
                for kind in "NV":
                    if e in end[kind][cls]:
                        yield kind, stem, e

    def stem_weight(kind, stem):
        """How often a stem is seen on its own: the bare word, or a verb's infinitive."""
        return count(realise(stem, ["mAQ"])) if kind == "V" else count(stem)

    def mostly_lower(forms):
        """Are the forms, leaving out abbreviations (UCLA), mostly lower case?"""
        forms = [f for f in forms if not abbreviation(f)]
        n = sum(freq[f][0] for f in forms)
        return n > 0 and sum(freq[f][3] for f in forms) >= 0.8 * n

    def inflected_form(w):
        """Is w better read as another stem plus an ending (kitabı, yerlə)?
        Verb readings count only for known verbs (barmaq is not bar + maq)."""
        return any(stem_weight(k, s) >= 0.5 * count(w) for k, s, _ in splits(w)
                   if (k == "N" and not abbreviation(s)) or s in verbs)

    # ---- evidence: each attested form is credited to its most likely stem,
    # the one seen most often on its own (basqını -> basqın, not basq + ını)
    ev = defaultdict(dict)  # (kind, stem) -> {form: count}
    verb_ev = defaultdict(dict)  # verb stem -> every form it could give
    for w, (n, *_) in freq.items():
        if not set(w) <= LETTERS or len(w) < 2:
            continue
        ev[("N", w)][w] = n
        best = None
        for kind, stem, e in splits(w):
            if kind == "V":
                verb_ev[stem][w] = n
            wt = stem_weight(kind, stem)
            # a shorter stem only gets the form if it is seen more often than
            # the form itself (Azərbaycan is not azərbayca + n)
            if wt >= 2 and wt > n and (best is None or (wt, len(stem)) > (best[0], len(best[2]))):
                best = (wt, kind, stem)
            if e[0] in VOWELS and stem[-1] not in VOWELS and kind == "N":
                # çörəy-i -> çörək, bulağ-ı -> bulaq
                if stem[-1] in "yğ" and len(stem) >= 3:
                    ev[("Nk", stem[:-1] + ("k" if stem[-1] == "y" else "q"))][w] = n
                # fikr-i -> fikir, ağz-ı -> ağız
                if len(stem) >= 3 and stem[-2] not in VOWELS:
                    v = last_vowel(stem[:-1])
                    if v:
                        ev[("Ns", stem[:-1] + FOUR[v] + stem[-1])][w] = n
        if best:
            ev[(best[1], best[2])][w] = n

    # proper names: the word and its forms are almost never written in lower
    # case (Bakı, Bakıda).  The forms count too: bağır alone is mostly the
    # name Bağır, but bağrı, bağrına are lower case.
    proper_cache = {}

    def proper(stem):
        if stem not in proper_cache:
            forms = set(ev.get(("N", stem), ())) | {stem}
            forms |= set(ev.get(("Nk", stem), ())) | set(ev.get(("Ns", stem), ()))
            n = low = caps = 0
            for f in forms:
                fn, _, _, fl, fc = freq.get(f, (0, 0, 0, 0, 0))
                n, low, caps = n + fn, low + fl, caps + fc
            proper_cache[stem] = n >= 3 and low <= 0.02 * n and caps < 0.5 * n
        return proper_cache[stem]

    # endings only verbs take: present, past, perfect, converb, future,
    # infinitive, negative present
    def verbal_markers(stem, forms):
        marks_ = {realise(stem, [m])[len(stem):] for m in ("(y)Ir", "dI", "mIş", "(y)Ib", "(y)AcAQ", "mAQ", "mIr")}
        return {m for m in marks_ for f in forms if f[len(stem):].startswith(m)}

    # ---- verbs: the infinitive is attested and several other forms too.  A
    # verb's forms are often commoner than its infinitive (etdi, etmək), so
    # every reading counts here; the attested infinitive keeps this safe.
    verbs = set()
    for stem, forms in verb_ev.items():
        if len(stem) < 2:
            continue
        inf = realise(stem, ["mAQ"])
        if inf in aspell or (count(inf) >= 2 and len(forms) - (stem in forms) >= 3):
            verbs.add(stem)
    # a negative (yayımlanma-: yayımlanmamaq) or a stem with a buffer y
    # (toplay-: toplayır) is a form of a shorter verb
    verbs = {v for v in verbs if not (
        (v[-2:] in ("ma", "mə") and v[:-2] in verbs)
        or (v.endswith("y") and v[:-1] in verbs and v[-2] in VOWELS))}
    # A verb of more than one syllable that ends in t writes d before a vowel
    # (yarat-: yaratdı, yaradır, yaradılıb; eşit-: eşidir), and so do et and
    # get.  One-syllable verbs keep t (tutur, çatır).  Taken from the corpus:
    # the d-forms must be the commoner.  The d-stem is not a verb of its own.
    def vowel_forms(stem):
        return sum(n for f, n in verb_ev.get(stem, {}).items() if f[len(stem):len(stem) + 1] in VOWELS)

    t_to_d = {"et", "get"}
    for v in verbs:
        if v.endswith("t") and sum(ch in VOWELS for ch in v) >= 2 \
                and vowel_forms(v[:-1] + "d") > vowel_forms(v):
            t_to_d.add(v)
    verbs = (verbs - {v[:-1] + "d" for v in t_to_d}) | {"et", "get"}

    # ---- nouns and other nominals
    why = {}  # stem -> why it is in or out, for --why and decisions.tsv
    nouns = set()
    for (kind, stem), forms in ev.items():
        if kind != "N" or len(stem) < 2 or abbreviation(stem) or not word_class(stem):
            continue
        if stem in fragments:
            why[stem] = "out: a suffix written after a hyphen (BMT-nin)"
            continue
        inflected = [f for f in forms if f != stem]
        n, docs, _, low, _ = freq.get(stem, (0, 0, 0, 0, 0))
        # short stems take so many endings that they need firmer evidence:
        # two letters from the checked lists (su, ev, əl) or very common with
        # many forms written in lower case (at, ip, uc), up to four letters at
        # least 10 times in 5 articles
        if len(stem) <= 2 and stem not in aspell and stem not in stop and not (
                n >= 300 and docs >= 150 and len(inflected) >= 10 and mostly_lower(inflected)):
            why[stem] = "out: two letters, not in the lists"
            continue
        need_bare, need_docs = (10, 5) if len(stem) <= 4 else (5, 3)
        if n >= need_bare and docs >= need_docs and len(inflected) >= 2:
            why[stem] = f"noun: {n}x bare in {docs} articles, {len(inflected)} other forms"
        elif inflected_form(stem):
            why[stem] = "out: an inflected form"
        elif n >= 20 and docs >= 5 and (set(stem) & AZ_ONLY or stem not in english):
            # frequent words that rarely take suffixes (qısametrajlı, onlayn), not English
            why[stem] = f"noun: {n}x in {docs} articles, few suffixes"
        elif n >= 100 and docs >= 30 and proper(stem):
            # frequent names that rarely take suffixes (Nyu in Nyu-York)
            why[stem] = f"noun: a name, {n}x in {docs} articles"
        elif stem in aspell and n:
            why[stem] = "noun: in the Aspell list"
        elif stem == "deyil":
            why[stem] = "noun: takes the copula (deyildir, deyilsə)"
        else:
            why[stem] = "out: too little evidence"
        if why[stem].startswith("noun"):
            nouns.add(stem)

    # ---- misspellings: a stem that differs from a far more common spelling
    # only by missing diacritics (tehsil for təhsil, etmis for etmiş).  The
    # Aspell list has a few of these too, so it only gets a higher bar.
    best_spelling = {}
    for w, (n, *_) in freq.items():
        sk = w.translate(PLAIN)
        if sk not in best_spelling or n > count(best_spelling[sk]):
            best_spelling[sk] = w

    def misspelt(form, ratio=20):
        best = best_spelling.get(form.translate(PLAIN))
        return bool(best) and best != form and marks(best) > marks(form) \
            and count(best) >= ratio * max(count(form), 1)

    def drop_misspelt(pool, kind):
        keep = set()
        for s in pool:
            ratio = 50 if s in aspell else 20
            probe = realise(s, ["mAQ"]) if kind == "V" else s
            forms = verb_ev.get(s, {}) if kind == "V" else ev.get((kind, s), {})
            total = sum(forms.values())
            bad = sum(n for f, n in forms.items() if misspelt(f, ratio))
            # an Aspell word with diacritics is trusted (həyati is not həyatı)
            if s in aspell and marks(s):
                keep.add(s)
                continue
            # drop when the stem, or most of its usage, is a misspelling
            if s not in stop and (misspelt(probe, ratio) or (total and bad >= 0.5 * total)):
                if kind == "N":
                    why[s] = f"out: misspelling of {best_spelling[probe.translate(PLAIN)]}"
                continue
            keep.add(s)
        return keep

    # ---- verbs with a rare infinitive but many other forms, with the endings
    # only verbs take (dərinləşir, dərinləşib, dərinləşdi, dərinləşmiş).  Only
    # forms that no known noun or verb gives count: dilin and dilə are forms of
    # the noun dil, toplayır of topla, öldürürdü of öldür.
    d_stems = {v[:-1] + "d" for v in t_to_d}
    rare_infinitive = set()
    verb_why = {}

    def known_gives(w):
        for i in range(2, len(w)):
            u, e = w[:i], w[i:]
            cls = word_class(u)
            if cls and ((u in nouns and e in end["N"][cls]) or (u in verbs and e in end["V"][cls])
                        or (u in d_stems and e[:1] in VOWELS and e in end["V"][cls])):
                return True
        return False

    for stem, forms in verb_ev.items():
        if stem in verbs or stem in d_stems or len(stem) < 3 or stem in fragments or stem in stop:
            continue
        if len(forms) < 8:
            continue
        others = [f for f in forms if f != stem and not known_gives(f)]
        markers = verbal_markers(stem, others)
        verb_why[stem] = (f"{len(others)} forms no known word gives ({sum(forms[f] for f in others)}x), "
                          f"{'mostly' if mostly_lower(others) else 'not mostly'} lower case, "
                          f"verb endings {sorted(markers)}")
        if len(others) >= 8 and sum(forms[f] for f in others) >= 20 and mostly_lower(others) \
                and len(markers) >= 3:
            rare_infinitive.add(stem)
    verbs |= rare_infinitive

    nouns = drop_misspelt(nouns, "N")
    verbs = drop_misspelt(verbs, "V")
    # the d-stem of a t-verb is not a noun (yarad, though the Aspell list has it)
    for v in t_to_d:
        d = v[:-1] + "d"
        if d in nouns:
            nouns.discard(d)
            why[d] = f"out: the stem of {v} before a vowel"

    # ---- typos: a rare stem one letter away from a word at least 300 times
    # more frequent (Azərbayacan for Azərbaycan), unless a checked list has it
    common = {w for w, (n, *_) in freq.items() if n >= 1000 and set(w) <= LETTERS}
    by_deletion = defaultdict(set)
    for w in common:
        for i in range(len(w)):
            by_deletion[w[:i] + w[i + 1:]].add(w)
        by_deletion[w].add(w)

    def one_edit(a, b):
        if a == b:
            return False
        if len(a) == len(b):
            diff = [i for i in range(len(a)) if a[i] != b[i]]
            return len(diff) == 1 or (len(diff) == 2 and diff[1] == diff[0] + 1
                                      and a[diff[0]] == b[diff[1]] and a[diff[1]] == b[diff[0]])
        if abs(len(a) - len(b)) != 1:
            return False
        short, long_ = sorted((a, b), key=len)
        return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))

    def typo(s):
        c = count(s)
        if c >= 30 or s in aspell or s in stop:
            return False
        keys = {s} | {s[:i] + s[i + 1:] for i in range(len(s))}
        near = set().union(*(by_deletion.get(k, ()) for k in keys))
        return any(one_edit(s, w) and count(w) >= 300 * max(c, 1) for w in near)

    typos = {s for s in nouns if typo(s)}
    nouns -= typos
    # a verb found from its forms is dropped when most of them are typos of
    # far commoner words (ounur, ounub for olunur, olunub)
    def typo_form(f):
        keys = {f} | {f[:i] + f[i + 1:] for i in range(len(f))}
        near = set().union(*(by_deletion.get(k, ()) for k in keys))
        return any(one_edit(f, w) and count(w) >= 100 * max(count(f), 1) for w in near)

    def typo_verb(v):
        forms = {f: n for f, n in verb_ev.get(v, {}).items() if f != v}
        return sum(n for f, n in forms.items() if typo_form(f)) >= 0.5 * sum(forms.values())

    for v in rare_infinitive:
        # not typo(v): a bare verb stem is rare, and one letter off a word
        # it often is (sürətlən, sürətlə)
        if typo_verb(v):
            verbs.discard(v)
            verb_why[v] += "; dropped: its forms are typos"
    for s in typos:
        why[s] = "out: a typo of a far commoner word"
    with open(os.path.join(outdir, "dropped-typos.tsv"), "w", encoding="utf-8") as out:
        for s in sorted(typos, key=lambda s: -sum(ev.get(("N", s), {}).values())):
            out.write(f"{s}\t{count(s)}\t{sum(ev.get(('N', s), {}).values())}\n")

    # ---- noun stems whose last syllable changes before a vowel
    alternating = {}  # base -> alternant
    for (kind, base), forms in ev.items():
        if kind not in ("Nk", "Ns") or base not in nouns:
            continue
        if kind == "Nk":  # çörək -> çörəy, bulaq -> bulağ
            alt = base[:-1] + ("y" if base[-1] == "k" else "ğ")
        else:  # fikir -> fikr
            alt = base[:-2] + base[-1]
        # not when the other form is a word of its own (əsr is not from əsir);
        # fikr, seen 21 times beside fikir's 4,862, is not
        if count(alt) > max(2, 0.2 * count(base)):
            continue
        # the alternant must be attested more than the regular vowel forms
        regular = sum(n for f, n in ev.get(("N", base), {}).items() if f != base and f[len(base):len(base) + 1] in VOWELS)
        if sum(forms.values()) > regular:
            alternating[base] = alt
    # the alternant takes only vowel-initial endings (fikri, not fikr)
    nouns -= set(alternating.values())

    # ---- every stem with the endings it takes: all of them, only those
    # starting with a consonant (çörək, et) or only those starting with a
    # vowel (çörəy-, ed-)
    takes = defaultdict(set)  # stem -> {(kind, part)}
    passives = {passive_stem(v) for v in verbs} | {passive_stem(v[:-1] + "d") for v in t_to_d}
    for v in verbs:
        if v in t_to_d:
            d = v[:-1] + "d"
            takes[v].add(("V", "cons"))
            takes[d].add(("V", "vow"))
            p = passive_stem(v) if v in ("et", "get") else passive_stem(d)
        else:
            takes[v].add(("V", "all"))
            p = passive_stem(v)
        if v not in passives:  # no passive of a passive (aydınlaşdırıl-ın)
            takes[p].add(("V", "all"))
    for s in nouns:
        if s in alternating:
            takes[s].add(("N", "cons"))
            takes[alternating[s]].add(("N", "vow"))
        else:
            takes[s].add(("N", "all"))
    part_end = {}
    for kind in "NV":
        for cls in CLASSES:
            es = end[kind][cls]
            part_end[kind, "all", cls] = es
            part_end[kind, "cons", cls] = {e for e in es if not e or e[0] not in VOWELS}
            part_end[kind, "vow", cls] = {e for e in es if e and e[0] in VOWELS}

    def capitalised(w):
        n, _, _, low, _ = freq.get(w, (0, 0, 0, 0, 0))
        return n - low >= 0.5 * n

    alt_base = {a: b for b, a in alternating.items()}

    def written_proper(stem):
        """Is the stem written with a capital: a name, or the alternant of one?"""
        return proper(alt_base.get(stem, stem))

    def gives(stem, e, form=None):
        """Does stem take ending e?  A name gives only forms written with a capital."""
        cls = word_class(stem)
        if not cls or (form and written_proper(stem) and not capitalised(form)
                       and all(kind == "N" for kind, _ in takes.get(stem, ()))):
            return False
        return any(e in part_end[kind, part, cls] for kind, part in takes.get(stem, ()))

    # ---- an inflected form is not a stem (qüvvələri = qüvvə + ləri, olmadı =
    # ol + madı), even when it is commoner than its stem.  A noun that a
    # shorter stem gives is dropped when shorter stems also give nearly all
    # of its attested forms, so dropping it loses next to nothing.  Shorter
    # candidates are settled first, so qüvvələri sees that qüvvələr is gone;
    # ata (at + a) stays, since nothing shorter gives atası.
    words = sorted(w for w in freq if set(w) <= LETTERS)

    def attested_forms(s):
        i = bisect.bisect_left(words, s)
        while i < len(words) and words[i].startswith(s):
            if gives(s, words[i][len(s):]):
                yield words[i]
            i += 1

    def from_shorter(w, upto):
        return any(gives(w[:i], w[i:], w) for i in range(2, upto))

    inflected_stems = set()
    for s in sorted(nouns, key=len):
        if s in alternating or not from_shorter(s, len(s)):
            continue
        total = unexplained = most = 0
        for w in attested_forms(s):
            total += count(w)
            if w != s and not from_shorter(w, len(s)):
                unexplained += count(w)
                most = max(most, count(w))
        # a lost form seen 5 times or more is a word (onlarca, altısı)
        if unexplained <= 0.05 * total and most < 5:
            inflected_stems.add(s)
            takes[s].discard(("N", "all"))
            why[s] = "out: an inflected form of a shorter stem"
    nouns -= inflected_stems

    entries = defaultdict(set)  # written stem -> flags
    for s, parts in takes.items():
        cls = word_class(s)
        if not parts or not cls:
            continue
        # a name keeps its capital, and an alternant takes its base's;
        # verbs are never names (Sayıl is a name, sayıl- a verb)
        base = alt_base.get(s, s) if ("N", "vow") in parts else s
        verb = any(kind == "V" for kind, _ in parts)
        if verb and proper(base) and any(kind == "N" for kind, _ in parts):
            entries[upper_first(s)] |= {FLAG[kind, part] + CODE[cls] for kind, part in parts if kind == "N"}
            parts = {(kind, part) for kind, part in parts if kind == "V"}
        name = upper_first(s) if proper(base) and not verb else s
        entries[name] |= {FLAG[kind, part] + CODE[cls] for kind, part in parts}
        if all(part == "vow" for _, part in parts):
            entries[name].add(NEEDAFFIX)
    # words of the Aspell list and the stop list that the rules don't give
    sfx = {}
    for kind in "NV":
        for part in ("all", "cons", "vow"):
            for cls in CLASSES:
                es = end[kind][cls]
                if part == "cons":
                    es = {e for e in es if e and e[0] not in VOWELS}
                elif part == "vow":
                    es = {e for e in es if e and e[0] in VOWELS}
                sfx[FLAG[(kind, part)] + CODE[cls]] = es
    lowered = defaultdict(list)
    for name, flags in entries.items():
        lowered[lower_az(name)].append(flags)

    def accepted(w):
        for i in range(1, len(w) + 1):
            for flags in lowered.get(w[:i], ()):
                e = w[i:]
                if (not e and NEEDAFFIX not in flags) or (e and any(e in sfx[f] for f in flags if f in sfx)):
                    return True
        return False

    extra = sorted(w for w in stop | aspell | set(LETTERS)
                   if not accepted(w) and w not in fragments
                   and (w in stop or marks(w) or not misspelt(w, 50)))
    for w in extra:
        entries[upper_first(w) if proper(w) else w]
    for w in fragments:
        if not accepted(w):
            entries[w].add(NOSUGGEST)
    # abbreviations and Roman numerals, written in capitals (AMEA, SSR, XIX)
    abbrevs = sorted(w for w, (n, d, _, _, caps) in freq.items()
                     if n >= 20 and d >= 5 and len(w) >= 2 and caps >= 0.8 * n and set(w) <= LETTERS)
    for w in abbrevs:
        entries[upper_az(w)].add(HYPHEN)
    for line in open(os.path.join(ROOT, "sources/abbreviations.txt"), encoding="utf-8"):
        line = line.split("#")[0].strip()
        if line:
            entries[line] |= set() if line.endswith(".") else {HYPHEN}

    write_aff(os.path.join(outdir, "az_AZ.aff"), end, hyphen_suffixes)
    with open(os.path.join(outdir, "az_AZ.dic"), "w", encoding="utf-8") as out:
        out.write(f"{len(entries)}\n")
        for w in sorted(entries):
            flags = "".join(sorted(entries[w]))
            out.write(f"{w}/{flags}\n" if flags else f"{w}\n")
    with open(os.path.join(outdir, "decisions.tsv"), "w", encoding="utf-8") as out:
        for s in sorted(why, key=lambda s: (-count(s), s)):
            if count(s) >= 5:
                out.write(f"{s}\t{count(s)}\t{why[s]}\n")
    for w in why_words:
        w = lower_az(w)
        print(f"{w}: {count(w)}x; {why.get(w, 'not a noun candidate')}; "
              f"verb={'yes' if w in verbs else 'no'}"
              f"{' (' + verb_why[w] + ')' if w in verb_why else ''}; aspell={'yes' if w in aspell else 'no'}; "
              f"forms={sorted(ev.get(('N', w), {}).items(), key=lambda kv: -kv[1])[:12]}")
    print(f"verbs={len(verbs)} (t to d: {len(t_to_d)}) nouns={len(nouns)} typos dropped={len(typos)} "
          f"inflected forms dropped={len(inflected_stems)} alternating={len(alternating)} "
          f"plain words={len(extra)} hyphen suffixes={len(hyphen_suffixes)} "
          f"abbreviations={len(abbrevs)} entries={len(entries)}",
          file=sys.stderr)


def write_aff(path, end, hyphen_suffixes):
    lines = [
        "SET UTF-8",
        "LANG az_AZ",
        "FLAG long",
        # for the hunspell command: keep BMT-nin and prof. whole, as
        # LibreOffice does
        "WORDCHARS -.",
        "TRY aəıilerndkmusyqtbgçzşhcvoüxpöfjğwAƏIİLERNDKMUSYQTBGÇZŞHCVOÜXPÖFJĞ",
        "KEY qüertyuiopöğ|asdfghjklıə|zxcvbnmçş",
        f"NEEDAFFIX {NEEDAFFIX}",
        f"NOSUGGEST {NOSUGGEST}",
        "MAP 7",
        "MAP eə", "MAP iı", "MAP uü", "MAP oö", "MAP cç", "MAP sş", "MAP gğ",
        "",
    ]
    for kind in "NV":
        for part in ("all", "cons", "vow"):
            for cls in CLASSES:
                es = sorted(e for e in end[kind][cls] if e)
                if part == "cons":
                    es = [e for e in es if e[0] not in VOWELS]
                elif part == "vow":
                    es = [e for e in es if e[0] in VOWELS]
                if not es:  # e.g. vowel-initial endings after a vowel-final stem
                    continue
                flag = FLAG[(kind, part)] + CODE[cls]
                lines.append(f"SFX {flag} Y {len(es)}")
                lines.extend(f"SFX {flag} 0 {e} ." for e in es)
                lines.append("")
    lines.append(f"SFX {HYPHEN} Y {len(hyphen_suffixes)}")
    lines.extend(f"SFX {HYPHEN} 0 {e} ." for e in hyphen_suffixes)
    with open(path, "w", encoding="utf-8") as out:
        out.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Build az_AZ.aff and az_AZ.dic.")
    ap.add_argument("freq", help="word frequencies from wiki_freq.py")
    ap.add_argument("outdir")
    ap.add_argument("--english", default="/usr/share/dict/words", help="English word list")
    ap.add_argument("--why", default="", help="comma-separated words: say why each is in or out")
    a = ap.parse_args()
    main(a.freq, a.outdir, a.english, [w for w in a.why.split(",") if w])
