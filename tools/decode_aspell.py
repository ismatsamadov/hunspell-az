"""Decode an Aspell "prezip" word list (.cwl) to one word per line.

Each word is stored as a byte giving how many bytes it shares with the
previous word, followed by the rest of the word.  The file starts with a
format byte (2) and ends with 0xff.  The Azerbaijani list is UTF-8.

Usage: python3 decode_aspell.py az.cwl > words.txt
"""
import sys

data = open(sys.argv[1], "rb").read()
if data[0] != 2:
    sys.exit("not a prezip word list")
i, prev = 1, b""
out = []
while i < len(data) and data[i] != 0xFF:
    keep = data[i]
    i += 1
    j = i
    while j < len(data) and 32 <= data[j] != 0xFF:
        j += 1
    if j == i:  # a lone control byte before the end marker
        i = j
        continue
    word = prev[:keep] + data[i:j]
    out.append(word.decode("utf-8"))
    prev, i = word, j
sys.stdout.write("\n".join(out) + "\n")
