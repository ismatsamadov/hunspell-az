"""Azerbaijani inflection for the Hunspell dictionary.

Suffixes are written as templates and realised against the word they are
added to:

    A    a or ə, by the last vowel (two-way harmony)
    I    ı, i, u or ü, by the last vowel (four-way harmony)
    Q    q after a back vowel, k after a front vowel
    (y)  y only after a vowel        (n), (s) likewise
    (I)  the four-way vowel only after a consonant

When a suffix ending in q or k (-acaq, -dıq, -maq ...) is followed by a
suffix that starts with a vowel, q becomes ğ and k becomes y
(gələcək + əm = gələcəyəm, gəldik + im = gəldiyim).
"""

VOWELS = set("aıoueəiöü")
BACK = set("aıou")
FOUR = {"a": "ı", "ı": "ı", "o": "u", "u": "u",
        "e": "i", "ə": "i", "i": "i", "ö": "ü", "ü": "ü"}
LETTERS = set("abcçdeəfgğhxıijkqlmnoöprsştuüvyz")

# Harmony classes: the last vowel decides both the two-way and the four-way vowel.
CLASS_OF = {"a": "a", "ı": "a", "o": "o", "u": "o",
            "e": "e", "ə": "e", "i": "e", "ö": "ö", "ü": "ö"}
# A short stand-in stem for each class, ending in a consonant or a vowel.
DUMMY = {("a", "C"): "tab", ("o", "C"): "tob", ("e", "C"): "təb", ("ö", "C"): "töb",
         ("a", "V"): "ta", ("o", "V"): "tu", ("e", "V"): "tə", ("ö", "V"): "tü"}


def last_vowel(word):
    for ch in reversed(word):
        if ch in VOWELS:
            return ch
    return None


def harmony_class(word):
    v = last_vowel(word)
    return CLASS_OF[v] if v else None


def word_class(word):
    """(harmony class, 'V' or 'C') of a stem, or None if it has no vowel."""
    h = harmony_class(word)
    if h is None:
        return None
    return h, ("V" if word[-1] in VOWELS else "C")


def realise(stem, morphemes):
    """Add suffix templates one by one; return the whole word."""
    word = stem
    soft_end = False  # does the word end in a q/k that softens before a vowel?
    for t in morphemes:
        out = ""
        i = 0
        while i < len(t):
            cur = word + out
            if t.startswith("(y)", i) or t.startswith("(n)", i) or t.startswith("(s)", i):
                if cur[-1] in VOWELS:
                    out += t[i + 1]
                i += 3
                continue
            if t.startswith("(I)", i):
                if cur[-1] not in VOWELS:
                    out += FOUR[last_vowel(cur) or "a"]
                i += 3
                continue
            ch = t[i]
            v = last_vowel(cur) or "a"
            if ch == "A":
                out += "a" if v in BACK else "ə"
            elif ch == "I":
                out += FOUR[v]
            elif ch == "Q":
                out += "q" if v in BACK else "k"
            else:
                out += ch
            i += 1
        if not out:
            continue
        if soft_end and out[0] in VOWELS:
            word = word[:-1] + {"q": "ğ", "k": "y"}[word[-1]]
        word += out
        soft_end = t.endswith("Q")
    return word


# ---------------------------------------------------------------- nominal

PLURAL = ["", "lAr"]
POSSESSIVE = ["", "(I)m", "(I)n", "(s)I", "(I)mIz", "(I)nIz"]
CASES = ["(n)In", "(y)A", "(n)I", "dA", "dAn", "(y)lA"]
CASES_AFTER_3SG = ["nIn", "nA", "nI", "ndA", "ndAn", "(y)lA"]
COPULA = ["(y)Am", "sAn", "dIr", "(y)IQ", "sInIz", "dIrlAr",
          "(y)dI", "(y)dIm", "(y)dIn", "(y)dIQ", "(y)dInIz", "(y)dIlAr",
          "(y)mIş", "(y)mIşAm", "(y)mIşsAn", "(y)mIşIQ", "(y)mIşsInIz", "(y)mIşlAr",
          "(y)sA", "(y)sAm", "(y)sAn", "(y)sAQ", "(y)sAnIz", "(y)sAlAr",
          "dIrmI", "mI", "mIdIr", "mIsAn", "mIsInIz"]


def nominal_chains(with_copula=True, with_ki=True):
    """Suffix sequences a noun (or a participle) can take."""
    chains = []
    for pl in PLURAL:
        for poss in POSSESSIVE:
            base = [m for m in (pl, poss) if m]
            chains.append(base)
            cases = CASES_AFTER_3SG if poss == "(s)I" else CASES
            for case in cases:
                chains.append(base + [case])
            if with_copula:
                for cop in COPULA:
                    chains.append(base + [cop])
                # gen, loc and abl also take the copula: mənimdir, evdədir, Bakıdandır
                for case in (cases[0], cases[3], cases[4]):
                    for cop in COPULA:
                        chains.append(base + [case, cop])
            if with_ki:
                # -dakı and -ınkı, which take plural and case again
                for ki in ([cases[3], "kI"], [cases[0], "kI"]):
                    chains.append(base + ki)
                    for pl2 in ("", "lAr"):
                        for case in CASES:
                            chains.append(base + ki + [m for m in (pl2, case) if m])
                        if pl2:
                            chains.append(base + ki + [pl2])
                        for cop in ("dIr", "dIrlAr"):
                            chains.append(base + ki + [m for m in (pl2, cop) if m])
    chains.append(["cA"])  # Azərbaycanca, uşaqca
    return chains


# ---------------------------------------------------------------- verbal

PRESENT_PERSONS = ["Am", "sAn", "", "IQ", "sInIz", "lAr"]
PAST_PERSONS = ["m", "n", "", "Q", "nIz", "lAr"]
COPULA_PERSONS = ["(y)Am", "sAn", "", "(y)IQ", "sInIz", "lAr"]


def verbal_chains():
    chains = []

    def finite(stem_part, persons, extra=()):
        for p in persons:
            chains.append([*stem_part, p] if p else list(stem_part))
        for e in extra:
            chains.append([*stem_part, e])

    for neg in (False, True):
        m = ["mA"] if neg else []
        # past definite: gəldi, gəlmədi
        finite(m + ["dI"], PAST_PERSONS, ["dIlAr", "dImI", "dInmI"])
        # present: gəlir, gəlmir; past continuous: gəlirdi
        pres = ["mIr"] if neg else ["(y)Ir"]
        finite(pres, PRESENT_PERSONS, ["dIr", "mI", "lArmI"])
        finite(pres + ["dI"], PAST_PERSONS)
        # perfect: gəlmiş, gəlmişdir, gəlmişdi
        finite(m + ["mIş"], PRESENT_PERSONS, ["dIr", "dIrlAr"])
        finite(m + ["mIş", "dI"], PAST_PERSONS)
        # -ıb: gəlib, gəlibdir, gəlməyib
        finite(m + ["(y)Ib"], ["", "dIr", "dIrlAr", "lAr", "sAn", "sInIz", "dI"])
        # future: gələcək, gəlməyəcək
        finite(m + ["(y)AcAQ"], PRESENT_PERSONS, ["dIr", "dIrlAr"])
        finite(m + ["(y)AcAQ", "dI"], PAST_PERSONS)
        # necessitative: gəlməli
        finite(m + ["mAlI"], COPULA_PERSONS, ["dIr", "dIrlAr", "(y)dI", "(y)dIm", "(y)dIQ", "(y)dIlAr"])
        # conditional: gəlsə
        finite(m + ["sA"], PAST_PERSONS, ["(y)dI", "(y)dIm", "(y)dIQ", "(y)dIlAr"])
        # optative: gələm, gələk, gələlim
        finite(m + ["(y)A"], ["m", "sAn", "", "Q", "sInIz", "lAr", "lIm"])
        # imperative: gəlsin, gəlin, gəlməyin
        for imp in ("sIn", "sInlAr", "(y)In", "(y)InIz", "(y)Im"):
            chains.append(m + [imp])
        # participles with their nominal suffixes: gələn, gəldiyi, gələcəyi,
        # tanınmışları
        for part in ("(y)An", "dIQ", "(y)AcAQ", "mA", "(y)Iş", "mIş"):
            if neg and part in ("mA", "(y)Iş"):
                continue
            for ch in nominal_chains(with_copula=False, with_ki=False):
                chains.append(m + [part] + ch)
            # and the copula: gələndir, çəkilişidir, yaşayanlardır
            for ch in ([], ["lAr"], ["(s)I"], ["lAr", "(s)I"]):
                for cop in ("dIr", "dIrlAr"):
                    chains.append(m + [part] + ch + [cop])
        # converbs
        for cv in ("(y)ArAQ", "(y)ArkAn", "(y)IncA", "dIQcA", "dIQdA", "dIQdAn", "dAn"):
            chains.append(m + [cv])
    # aorist: gələr, gəlməz
    finite(["(y)Ar"], PRESENT_PERSONS, ["dI", "dIm", "dIn", "dIQ", "dInIz", "dIlAr", "mI"])
    for e in ("mAz", "mAzsAn", "mAzsInIz", "mAzlAr", "mArAm", "mArIQ", "mAzdI", "mAzdIlAr"):
        chains.append([e])
    # infinitive and its cases: gəlmək, gəlməyə, gəlməkdən
    chains.append(["mAQ"])
    for case in CASES + ["dIr", "dA", "dAdIr", "lA"]:
        chains.append(["mAQ", case])
    # the bare stem is the imperative
    chains.append([])
    return chains


def passive_stem(verb):
    """yaz -> yazıl, gəl -> gəlin, oxu -> oxun, et -> edil."""
    if verb in ("et", "get"):
        return verb[:-1] + "dil"
    if verb[-1] in VOWELS:
        return verb + "n"
    if verb[-1] == "l":
        return verb + realise(verb, ["In"])[len(verb):]
    return verb + realise(verb, ["Il"])[len(verb):]


def endings(kind, cls):
    """All endings for a word class, realised on a stand-in stem."""
    stem = DUMMY[cls]
    chains = nominal_chains() if kind == "N" else verbal_chains()
    out = set()
    for ch in chains:
        w = realise(stem, ch)
        out.add(w[len(stem):])
    return out
