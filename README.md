# hunspell-az

A Hunspell spelling dictionary and hyphenation patterns for Azerbaijani in
the Latin alphabet, for LibreOffice and other programs that use Hunspell
and libhyphen.

Until now there was no open Azerbaijani Hunspell dictionary.  The only open
word list was the GNU Aspell Azerbaijani dictionary 0.02 (2004), 19,131
word forms without suffix rules, which covers 40.1% of the 30,223 most
common word forms of the Azerbaijani Wikipedia.  Here a stem carries suffix
rules for its inflected forms, so the dictionary covers running text.

## Results

On the Azerbaijani Wikipedia (dump of 2026-12-01, 52 million words) the
dictionary:

- accepts 95.4% of the words, or 96.6% leaving out English words, which
  come mostly from the titles of cited works;
- accepts 97.2% of the 20,000 most common word forms and 95.7% of
  Snowball's Azerbaijani sample vocabulary;
- lets through 0.84% of misspellings made by dropping one diacritic from
  a common word (mektəb for məktəb).

Hunspell 1.7.6 agrees with tools/evaluate.py on a sample of 6,000 corpus
words.  In the tests its first suggestion for a word typed without
diacritics is the right word (tehsil: təhsil, hokumet: hökumət,
gelecekde: gələcəkdə).

## How it works

tools/az_morph.py writes the suffixes as templates with vowel harmony and
consonant softening (gələcək + əm = gələcəyəm), and lists the suffix
chains of nouns (plural, possessive, case, copula, -dakı and -ınkı) and of
verbs (tenses, moods, persons, participles with their noun suffixes,
converbs, the infinitive with its cases).

tools/build.py picks the stems.  Every word form of the corpus is credited
to its likeliest stem, the one seen most often on its own.  A noun needs
to be seen bare and with suffixes, more often for short stems; a verb needs
its infinitive and other forms, or many forms with endings only verbs take
that no known word explains (dərinləşir, dərinləşib, dərinləşmiş).  Stems that are only misspellings, typos,
inflected forms of a shorter stem or fragments of a suffix are dropped.
Nouns whose last syllable changes before a vowel get two stems (çörək,
çörəy-; fikir, fikr-), as do et and get (ed-, ged-) and verbs of more than
one syllable that end in t (yarat-, yarad-: yaratdı, yaradır, yaradılıb).  Names keep their
capital.  Abbreviations take the suffixes written after a hyphen
(BMT-nin, XIX-cu).

The .aff file uses two-letter flags: N1 to N8 for nouns by vowel class and
final letter, C and W for the two stems of a changing noun, V, D and E the
same for verbs, HY for suffixes after a hyphen, NS for words that are never
suggested and ZZ (NEEDAFFIX) for stems that never stand alone.

## Hyphenation

tools/hyphenation.py writes hyph_az_AZ.dic for libhyphen.  Words are
hyphenated by syllables, and every syllable has one vowel: of the
consonants between two vowels only the last goes to the next line (ki-tab,
mək-təb, dost-luq, kont-rol), two vowels side by side are split
(mü-əl-lim), no break falls among the consonants a word begins with
(knyaz, struk-tur), and no syllable of one letter is left at either end
(ai-lə).  The script checks its test words before it writes the file, and
folds the patterns the way libhyphen's substrings.pl does (the output is
the same).

## Building

The Wikipedia dump is not in the repository:
https://dumps.wikimedia.org/azwiki/20261201/azwiki-20261201-pages-articles.xml.bz2
(SHA-1 38dad04e23d80f5bdfdf69050a749e19f1c4bae0), saved in work/.

    python3 tools/wiki_freq.py work/azwiki-20261201-pages-articles.xml.bz2 work/freq.tsv
    python3 tools/build.py work/freq.tsv work/out
    python3 tools/evaluate.py work/out/az_AZ.aff work/out/az_AZ.dic work/freq.tsv sources/snowball-voc.txt
    python3 tools/check_hunspell.py work/out/az_AZ work/freq.tsv
    python3 tools/hyphenation.py work/out
    python3 tools/package.py work/out

Counting takes about two minutes and the build ten seconds.
`build.py --why kitab,fikr` says why each word is in or out, and
work/out/decisions.tsv has the same for every stem seen five times or
more.  check_hunspell.py needs the hunspell command.  package.py copies
the dictionary and the hyphenation patterns into libreoffice/az_AZ and
writes dist/az_AZ-1.2.oxt,
which installs in LibreOffice through Tools > Extensions.

## LibreOffice

libreoffice/ holds az_AZ/ and Dictionary_az.mk as they go into LibreOffice's
dictionaries repository, next to a line in Module_dictionaries.mk.  The
installer entries go into LibreOffice core, as for the Turkish dictionary.

## Licence

The dictionary is GPL-2.0-or-later, as the Aspell word list it builds on.
The hyphenation patterns are MIT (libreoffice/az_AZ/LICENSE_hyph_az_AZ.txt).

## Sources

- sources/aspell-az-0.02: the GNU Aspell Azerbaijani dictionary 0.02 by
  Metin Amiroff, Kevin P. Scannell and Orkhan Jafarov (GPL-2.0-or-later),
  decoded with tools/decode_aspell.py.
- sources/snowball-stop.txt: the Snowball Azerbaijani stop word list
  (BSD-3-Clause).
- sources/abbreviations.txt: units and abbreviations that take no
  suffixes in the corpus.
- sources/snowball-voc.txt: Snowball's Azerbaijani sample vocabulary, used
  only to measure coverage.
- Word forms counted in the Azerbaijani Wikipedia.
