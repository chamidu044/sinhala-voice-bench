"""Text normalisation for scoring Sinhala, English and code-mixed transcripts.

Why this file matters
---------------------
Two transcripts can look identical on screen and still be different strings.
Sinhala is especially prone to this:

* Zero-width joiners (U+200D) are used for "touching" letters and for the
  yansaya / rakaransaya forms. One service may emit them and another may not,
  even though a reader sees the same word.
* Two-part vowel signs (for example ො) can be stored as one code point or as
  two (ෙ + ා). Unicode NFC folds these into a single form.
* Some systems output Sinhala Lith digits (෧ ෨ ...) instead of 0-9.

If we did not clean these up, a speech-to-text service would be penalised for
invisible differences. The rules below are deliberately small and documented,
so anyone can check that the scoring is fair. Change them only together with a
note in docs/methodology.md, because every score in results/ depends on them.
"""

from __future__ import annotations

import re
import unicodedata

from . import numbers

# Which scoring rules to use. 1 = as first published (Dec 2026, no number handling).
# 2 = numbers as digits or words score the same, and a word split in two still
# matches (see numbers.py). Set by `svbench report --rules`.
SCORING_RULES = 2

# Invisible characters that change the string but not what a reader sees.
_INVISIBLE = {
    "​",  # zero-width space
    "‌",  # zero-width non-joiner
    "‍",  # zero-width joiner (Sinhala conjuncts, yansaya, rakaransaya)
    "⁠",  # word joiner
    "﻿",  # byte order mark
}
_INVISIBLE_RE = re.compile("[" + "".join(_INVISIBLE) + "]")

# Sinhala Lith digits U+0DE6..U+0DEF -> ASCII 0..9
_SINHALA_DIGITS = {chr(0x0DE6 + i): str(i) for i in range(10)}

# Apostrophes inside English words are removed rather than split ("don't" -> "dont").
_APOSTROPHES_RE = re.compile(r"[’'`´]")
_WHITESPACE_RE = re.compile(r"\s+")

SINHALA_BLOCK = (0x0D80, 0x0DFF)

# Same word, two accepted spellings. Spoken Sinhala shortens some vowels that
# formal writing keeps long, and services pick either form. Each entry maps the
# start of a word to one chosen spelling, so inflected forms follow too
# (වේලාවක් -> වෙලාවක්). Keep this list short: add only pairs a native reader
# would call the same word spelt two ways, never two different words.
SPELLING_VARIANTS = {
    "වේලාව": "වෙලාව",  # time; spoken with a short e, written long
    "ඕනේ": "ඕනෙ",  # need; final vowel written long or short
}


def _is_punctuation_or_symbol(ch: str) -> bool:
    cat = unicodedata.category(ch)
    # P* = punctuation, S* = symbols. Sinhala vowel signs are Mn/Mc, so they are kept.
    return cat.startswith("P") or cat.startswith("S")


def normalize(text: str) -> str:
    """Normalise one transcript for scoring. Safe for Sinhala, English and mixed text."""
    if not text:
        return ""
    text = unicodedata.normalize("NFC", text)
    text = _INVISIBLE_RE.sub("", text)
    text = "".join(_SINHALA_DIGITS.get(ch, ch) for ch in text)
    if SCORING_RULES >= 2:
        text = numbers.before_punctuation(text)
    text = _APOSTROPHES_RE.sub("", text)
    text = "".join(" " if _is_punctuation_or_symbol(ch) else ch for ch in text)
    text = text.lower()  # only affects Latin letters; Sinhala has no case
    words = [_one_spelling(w) for w in text.split()]
    if SCORING_RULES >= 2:
        words = numbers.canonical_numbers(words)
    return " ".join(words)


def _one_spelling(word: str) -> str:
    for variant, chosen in SPELLING_VARIANTS.items():
        if word.startswith(variant):
            return chosen + word[len(variant) :]
    return word


def script_of(token: str) -> str:
    """Return 'si' if the token is mostly Sinhala script, 'latin' if mostly Latin, else 'other'."""
    si = latin = 0
    for ch in token:
        cp = ord(ch)
        if SINHALA_BLOCK[0] <= cp <= SINHALA_BLOCK[1]:
            si += 1
        elif ch.isascii() and ch.isalpha():
            latin += 1
    if si == 0 and latin == 0:
        return "other"
    return "si" if si >= latin else "latin"
