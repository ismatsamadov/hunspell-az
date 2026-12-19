"""Measure how much of real text the dictionary accepts, and how many
misspellings slip through.

The affix rules built by build.py are single suffixes with no strip and no
condition, so a form is accepted when it is a dictionary word (without the
NEEDAFFIX flag) or a dictionary stem plus one of its flags' suffixes.  That
is checked here directly, which is much faster than a Hunspell library.

Usage: python3 evaluate.py az_AZ.aff az_AZ.dic work/freq.tsv [sources/snowball-voc.txt]
"""
import random
import sys
from collections import defaultdict

AZ = set("abcçdeəfgğhxıijkqlmnoöprsştuüvyz")


def lower_az(word):
    return word.replace("I", "ı").replace("İ", "i").lower()


def load(aff, dic):
    sfx = defaultdict(set)
    need = None
    for line in open(aff, encoding="utf-8"):
        p = line.split()
        if len(p) == 2 and p[0] == "NEEDAFFIX":
            need = p[1]
        if len(p) == 5 and p[0] == "SFX":
            sfx[p[1]].add(p[3])
    stems = defaultdict(list)  # lower-cased stem -> [(proper, flags)]
    for i, line in enumerate(open(dic, encoding="utf-8")):
        if i == 0:
            continue
        w, _, f = line.rstrip("\n").partition("/")
        flags = [f[j:j + 2] for j in range(0, len(f), 2)]
        stems[lower_az(w)].append((w[0].isupper(), flags))
    return sfx, need, stems


def make_checker(sfx, need, stems):
    maxlen = max(len(e) for es in sfx.values() for e in es)

    def ok(form, proper_ok):
        for i in range(max(1, len(form) - maxlen), len(form) + 1):
            for proper, flags in stems.get(form[:i], ()):
                if proper and not proper_ok:
                    continue
                e = form[i:]
                if not e:
                    if need not in flags:
                        return True
                elif any(e in sfx[f] for f in flags if f != need):
                    return True
        return False
    return ok


def main(aff, dic, freq_path, voc=None):
    sfx, need, stems = load(aff, dic)
    ok = make_checker(sfx, need, stems)
    rows = []
    for line in open(freq_path, encoding="utf-8"):
        if line.startswith("#"):
            continue
        w, n, d, cap, low, caps = line.rstrip("\n").split("\t")
        if set(w) <= AZ:
            # a form counts as a proper name when it is almost never lower case
            rows.append((w, int(n), int(d), int(n) - int(low)))
    total = sum(n for _, n, _, _ in rows)
    acc = 0
    rejected = []
    for w, n, d, cap in rows:
        if ok(w, proper_ok=cap >= 0.5 * n):
            acc += n
        else:
            rejected.append((n, w))
    print(f"tokens accepted: {100 * acc / total:.2f}% of {total:,}")
    # the same without English words in plain Latin letters (reference titles)
    try:
        english = {l.strip().lower() for l in open("/usr/share/dict/words", encoding="utf-8", errors="ignore")}
    except OSError:
        english = set()
    if english:
        az_rows = [r for r in rows if not (r[0] in english and r[0].isascii()) and r[0] != "nbsp"]
        az_total = sum(n for _, n, _, _ in az_rows)
        az_acc = sum(n for w, n, d, cap in az_rows if ok(w, cap >= 0.5 * n))
        print(f"tokens accepted, English words left out: {100 * az_acc / az_total:.2f}% of {az_total:,}")
    top = rows[:20000]
    print(f"top 20,000 forms accepted: {100 * sum(1 for w, n, d, c in top if ok(w, c >= 0.5 * n)) / len(top):.2f}%")
    if voc:
        vw = [l.strip() for l in open(voc, encoding="utf-8") if l.strip() and set(l.strip()) <= AZ]
        print(f"Snowball voc accepted: {100 * sum(1 for w in vw if ok(w, True)) / len(vw):.2f}% of {len(vw):,}")
    rejected.sort(reverse=True)
    print("most frequent rejected:", " ".join(f"{w}:{n}" for n, w in rejected[:60]))
    # misspellings: drop one Azerbaijani diacritic from a frequent accepted form
    plain = {"ə": "e", "ı": "i", "ö": "o", "ü": "u", "ş": "s", "ç": "c", "ğ": "g"}
    known = {w for w, *_ in rows}
    random.seed(7)
    trials = slipped = 0
    examples = []
    for w, n, d, cap in rows[:50000]:
        idx = [i for i, ch in enumerate(w) if ch in plain]
        if not idx or cap >= 0.5 * n or not ok(w, False):
            continue
        i = random.choice(idx)
        bad = w[:i] + plain[w[i]] + w[i + 1:]
        if bad in known:  # a real word or a common variant
            continue
        trials += 1
        if ok(bad, False):
            slipped += 1
            if len(examples) < 15:
                examples.append(f"{bad}<-{w}")
    print(f"one-diacritic misspellings accepted: {slipped}/{trials} ({100 * slipped / max(trials, 1):.2f}%)",
          " ".join(examples))


if __name__ == "__main__":
    main(*sys.argv[1:5])
