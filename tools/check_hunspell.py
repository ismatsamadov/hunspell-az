"""Check the dictionary with the real Hunspell.

evaluate.py works out what the dictionary accepts by itself, which is fast
enough for the whole corpus.  This runs the hunspell command on a sample of
corpus words and on a list of words with known answers, and reports every
word where Hunspell and evaluate.py disagree.

Usage: python3 check_hunspell.py OUTDIR/az_AZ work/freq.tsv
"""
import os
import random
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from evaluate import AZ, load, make_checker  # noqa: E402

# word, should Hunspell accept it
PROBES = [
    ("kitablarımızda", True), ("gələcəyəm", True), ("gəldiyim", True), ("oxuyuram", True),
    ("evdəkiləri", True), ("verməliyəm", True), ("çörəyi", True), ("çörək", True),
    ("çörəy", False), ("fikri", True), ("fikir", True), ("fikr", False),
    ("edir", True), ("edilmişdir", True), ("ed", False), ("getdi", True), ("gedəcək", True),
    ("Bakı", True), ("Bakının", True), ("BAKI", True), ("BAKININ", True), ("naxçıvan", False),
    ("Azərbaycan", True), ("AZƏRBAYCAN", True), ("İstanbul", True), ("KİTAB", True),
    ("Kitab", True), ("QIZ", True), ("AMEA", True), ("XIX", True), ("BMT-nin", True),
    ("ABŞ-da", True), ("XIX-cu", True), ("km-dən", True), ("prof.", True), ("kitab.", True),
    ("nin", True), ("lar", True), ("sosial-iqtisadi", True),
    ("tehsil", False), ("kitabılar", False), ("etmisdir", False), ("edmək", False),
    ("azerbaycan", False), ("həyati", True), ("çəkilişidir", True),
    ("yaradır", True), ("yaradılıb", True), ("yaratdı", True), ("yaratır", False), ("yaratılıb", False),
    ("eşidir", True), ("eşitir", False), ("tutur", True), ("sürətlənib", True), ("dərinləşir", True),
    ("deyildir", True), ("ounur", False),
]


# misspelling, the first suggestion Hunspell must give
SUGGEST = [
    ("tehsil", "təhsil"), ("mekteb", "məktəb"), ("hokumet", "hökumət"), ("gelecekde", "gələcəkdə"),
    ("prezdent", "prezident"), ("yazilmisdir", "yazılmışdır"), ("kitabılar", "kitablar"),
]


def upper_first(word):
    return {"i": "İ", "ı": "I"}.get(word[0], word[0].upper()) + word[1:]


def upper_az(word):
    return "".join({"i": "İ", "ı": "I"}.get(ch, ch.upper()) for ch in word)


def hunspell_rejects(dic, words):
    """The words Hunspell rejects; one word a line, so -L lists exactly those."""
    env = dict(os.environ, LC_ALL="en_US.UTF-8")
    out = subprocess.run(["hunspell", "-d", dic, "-i", "utf-8", "-L"], input="\n".join(words) + "\n",
                         capture_output=True, text=True, env=env, check=True).stdout
    return set(out.split("\n")) - {""}


def main(dic, freq_path, size=6000):
    ok = make_checker(*load(dic + ".aff", dic + ".dic"))
    rows = []
    for line in open(freq_path, encoding="utf-8"):
        if line.startswith("#"):
            continue
        w, n, d, cap, low, caps = line.rstrip("\n").split("\t")
        if set(w) <= AZ:
            # written the way the corpus mostly writes it: AMEA, Bakı, kitab
            n, low, caps = int(n), int(low), int(caps)
            written = upper_az(w) if caps >= 0.5 * n else upper_first(w) if n - low >= 0.5 * n else w
            rows.append((written, w, n - low >= 0.5 * n))
    random.seed(3)
    sample = rows[:size // 2] + random.sample(rows[size // 2:], size // 2)
    rejected = hunspell_rejects(dic, [written for written, _, _ in sample])
    only_hunspell, only_ours = [], []
    for written, w, proper_ok in sample:
        theirs, ours = written not in rejected, ok(w, proper_ok)
        if theirs and not ours:
            only_hunspell.append(written)
        elif ours and not theirs:
            only_ours.append(written)
    agree = len(sample) - len(only_hunspell) - len(only_ours)
    print(f"Hunspell and evaluate.py agree on {agree} of {len(sample)} corpus words")
    if only_hunspell:
        print(f"  only Hunspell accepts {len(only_hunspell)}:", " ".join(only_hunspell[:30]))
    if only_ours:
        print(f"  only evaluate.py accepts {len(only_ours)}:", " ".join(only_ours[:30]))
    rejected = hunspell_rejects(dic, [w for w, _ in PROBES])
    wrong = [f"{w} ({'should pass' if want else 'should fail'})"
             for w, want in PROBES if (w not in rejected) != want]
    print(f"probe words right: {len(PROBES) - len(wrong)} of {len(PROBES)}", " ".join(wrong))
    # suggestions: the right word first, and no suffix split off (kitabı lar)
    env = dict(os.environ, LC_ALL="en_US.UTF-8")
    out = subprocess.run(["hunspell", "-d", dic, "-i", "utf-8", "-a"], input="\n".join(w for w, _ in SUGGEST) + "\n",
                         capture_output=True, text=True, env=env, check=True).stdout
    got = {}
    for line in out.split("\n"):
        if line.startswith("& "):
            head, _, sugs = line.partition(": ")
            got[head.split()[1]] = sugs.split(", ")
    bad = [f"{w} -> {got.get(w, ['-'])[0]} (want {want})" for w, want in SUGGEST if got.get(w, [""])[0] != want]
    split = [s for sugs in got.values() for s in sugs if " " in s and s.split()[-1] in ("lar", "lər", "ları", "nin", "nın")]
    print(f"suggestions right: {len(SUGGEST) - len(bad)} of {len(SUGGEST)}", " ".join(bad),
          f"split-off suffixes suggested: {split}" if split else "")
    return not wrong and not bad and not split


if __name__ == "__main__":
    sys.exit(0 if main(*sys.argv[1:3]) else 1)
