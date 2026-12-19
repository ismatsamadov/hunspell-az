# hunspell-az

A Hunspell spelling dictionary for Azerbaijani, for LibreOffice and other
programs that use Hunspell.  Work in progress.

There is no open Azerbaijani Hunspell dictionary today.  The only open word
list is the GNU Aspell Azerbaijani dictionary 0.02 (2004, GPL-2.0-or-later),
19,131 hand-checked word forms without suffix rules.  It covers 40.1% of the
30,223 most common word forms of the Azerbaijani Wikipedia (Snowball's
sample vocabulary), so on its own it would reject most correct text.

## Plan

1. A stem list with parts of speech, starting from the Aspell list and
   adding frequent stems from Wikipedia, each one checked.
2. Suffix rules written by a script: plural, possessive, case, the
   copula and the main verb forms, each in its vowel-harmony variants,
   giving the .aff and .dic files.
3. Tests: coverage of Wikipedia text, and samples of accepted words
   checked by hand for wrong forms.
4. Packaging for LibreOffice like the Ligurian dictionary (tdf#173648):
   az_AZ/ with the .aff, .dic, README, LICENSE, description.xml,
   dictionaries.xcu and META-INF/manifest.xml, plus Dictionary_az.mk,
   sent through Gerrit with a tdf ticket.

## Licence

GPL-2.0-or-later, as the Aspell word list it starts from.

## Sources

- sources/aspell-az-0.02: the GNU Aspell Azerbaijani dictionary 0.02 by
  Metin Amiroff, Kevin P. Scannell and Orkhan Jafarov, decoded with
  tools/decode_aspell.py.
- sources/snowball-voc.txt: Snowball's Azerbaijani sample vocabulary,
  used only to measure coverage.
