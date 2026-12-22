"""Score numbers written as digits and as words the same way (scoring rules v2).

Services disagree on how to write numbers. One writes "එක දෙක තුන", another
"123"; one writes "four five two one", another "4521" or "452 1". A reader sees
the same number, so v2 turns both sides into the same digit tokens before
words are compared. The rules are small on purpose:

* Number words become digits: Sinhala 1 to 10 (also with -ට "at" and -ක් "of"),
  English zero to ninety-nine and ordinals ("twenty third" -> "23rd").
* Sinhala "එක" is a number only next to another number word. On its own it
  usually means "the" (order එක), and writing "1" there is a real mistake.
* "10:00" counts as "10", "5,000" as "5000", "07" as "7".
* Digits in a row are joined: "4 5 2 1", "452 1" and "4521" are all "4521".

These rules were added after the first full results were in. See
docs/methodology.md, "Scoring rules v2".
"""

from __future__ import annotations

import re

SI_UNITS = {
    "එක": 1, "දෙක": 2, "තුන": 3, "හතර": 4, "පහ": 5,
    "හය": 6, "හත": 7, "අට": 8, "නවය": 9, "දහය": 10,
}
SI_WORDS: dict[str, list[str]] = {}
for _w, _n in SI_UNITS.items():
    if _w != "එක":
        SI_WORDS[_w] = [str(_n)]
        SI_WORDS[_w + "ක්"] = [str(_n)]  # දෙකක් "two (of)"
        SI_WORDS[_w + "ට"] = [str(_n), "ට"]  # දහයට "at ten"; not එකට, which usually means "to the"
SI_WORDS["පන්දහසක්"] = ["5000"]
SI_WORDS["පන්දහස"] = ["5000"]

EN_UNITS = {
    w: i
    for i, w in enumerate(
        "zero one two three four five six seven eight nine ten eleven twelve thirteen "
        "fourteen fifteen sixteen seventeen eighteen nineteen".split()
    )
}
EN_TENS = {w: 10 * i for i, w in enumerate("_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()) if i >= 2}
EN_ORDINALS = {
    w: i
    for i, w in enumerate(
        "_ first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth "
        "thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth".split()
    )
    if i >= 1
}
EN_TENS_ORDINALS = {w: 10 * i for i, w in enumerate("_ _ twentieth thirtieth".split()) if i >= 2}

_TIME_RE = re.compile(r"\b(\d{1,2}):00\b")
_GROUP_RE = re.compile(r"(?<=\d),(?=\d{2,3}\b)")
_DIGIT_THEN_SINHALA = re.compile(r"(\d)([\u0D80-\u0DFF])")
_DIGIT_THEN_LATIN = re.compile(r"(\d)(?!(?:st|nd|rd|th)\b)([a-z])")
_ORDINAL_RE = re.compile(r"^(\d+)(st|nd|rd|th)$")


def _suffix(n: int) -> str:
    if 10 <= n % 100 <= 20:
        return "th"
    return {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")


def before_punctuation(text: str) -> str:
    """Run on raw text, before punctuation turns ':' and ',' into spaces."""
    text = _TIME_RE.sub(r"\1", text)
    return _GROUP_RE.sub("", text)


def canonical_numbers(tokens: list[str]) -> list[str]:
    """Run on normalised tokens (lower case, punctuation already removed)."""
    split: list[str] = []
    for t in tokens:
        t = _DIGIT_THEN_LATIN.sub(r"\1 \2", _DIGIT_THEN_SINHALA.sub(r"\1 \2", t))
        split.extend(t.split())
    tokens = split

    out: list[str] = []
    i = 0
    while i < len(tokens):
        t = tokens[i]
        nxt = tokens[i + 1] if i + 1 < len(tokens) else None
        if t in EN_TENS and nxt in EN_UNITS and 1 <= EN_UNITS[nxt] <= 9:
            out.append(str(EN_TENS[t] + EN_UNITS[nxt]))
            i += 2
            continue
        if t in EN_TENS and nxt in EN_ORDINALS and EN_ORDINALS[nxt] <= 9:
            n = EN_TENS[t] + EN_ORDINALS[nxt]
            out.append(f"{n}{_suffix(n)}")
            i += 2
            continue
        if t in EN_UNITS:
            out.append(str(EN_UNITS[t]))
        elif t in EN_TENS:
            out.append(str(EN_TENS[t]))
        elif t in EN_ORDINALS:
            n = EN_ORDINALS[t]
            out.append(f"{n}{_suffix(n)}")
        elif t in EN_TENS_ORDINALS:
            n = EN_TENS_ORDINALS[t]
            out.append(f"{n}{_suffix(n)}")
        elif t == "එක":
            prev = tokens[i - 1] if i > 0 else None
            near_number = (prev in SI_UNITS and prev != "එක") or (nxt in SI_UNITS and nxt != "එක")
            out.append("1" if near_number else t)
        elif t in SI_WORDS:
            out.extend(SI_WORDS[t])
        else:
            out.append(t)
        i += 1

    cleaned: list[str] = []
    for t in out:
        if t.isdigit() and cleaned and cleaned[-1].isdigit():
            cleaned[-1] += t  # "4 5 2 1" and "452 1" -> "4521"
            continue
        if t == "ක්" and cleaned and cleaned[-1].isdigit():
            continue  # "5000 ක්" -> "5000"
        cleaned.append(t)
    final = []
    for t in cleaned:
        m = _ORDINAL_RE.match(t)
        if t.isdigit():
            t = t.lstrip("0") or "0"  # "07" -> "7"
        elif m:
            t = str(int(m.group(1))) + m.group(2)
        final.append(t)
    return final


def join_split_words(ref: list[str], hyp: list[str]) -> list[str]:
    """Treat a word written as one or as two pieces as the same word.

    "කාඩ් පත" against a reference "කාඩ්පත" becomes "කාඩ්පත", and "නැතිවුණා"
    against "නැති වුණා" becomes "නැති වුණා". Only joins or splits that exactly
    rebuild a word or word pair in this clip's reference are made.
    """
    ref_set = set(ref)
    pairs = {a + b: (a, b) for a, b in zip(ref, ref[1:])}
    out: list[str] = []
    i = 0
    while i < len(hyp):
        t = hyp[i]
        if i + 1 < len(hyp):
            joined = t + hyp[i + 1]
            if joined in ref_set and not (t in ref_set and hyp[i + 1] in ref_set):
                out.append(joined)
                i += 2
                continue
        if t not in ref_set and t in pairs:
            out.extend(pairs[t])
        else:
            out.append(t)
        i += 1
    return out
