Azerbaijani hyphenation patterns

Version: 1.2 (2026-12-20)
Source: https://github.com/ismatsamadov/hunspell-az (tools/hyphenation.py)

Azerbaijani words are hyphenated by syllables, and every syllable has one
vowel.  A consonant before a vowel begins a syllable, so of the consonants
between two vowels only the last goes to the next line (ki-tab, mək-təb,
dost-luq, kont-rol), and two vowels side by side are split (mü-əl-lim).  No
break falls among the consonants a word begins with (knyaz, struk-tur), and
a syllable of one letter is never left at the end of a line or carried over
(LEFTHYPHENMIN and RIGHTHYPHENMIN 2: ai-lə).

The patterns are written by a script from these rules and folded the way
libhyphen's substrings.pl does it (the output is the same), UTF-8.

Copyright (c) 2026 Ismat Samadov
Licence: MIT; see LICENSE_hyph_az_AZ.txt.
