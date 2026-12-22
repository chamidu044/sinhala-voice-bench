"""Word error rate, character error rate and the code-mixed "mixed error rate".

All three use the same idea: line up the reference (what was really said) with
the hypothesis (what the service heard), and count the smallest number of
substitutions (S), deletions (D) and insertions (I) needed to turn one into the
other. The error rate is (S + D + I) / number of reference units.

We implement the alignment ourselves (about 40 lines) instead of hiding it in a
library, so the per-word breakdown for code-mixed speech is easy to follow. The
tests check our numbers against the `jiwer` library.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from . import normalize_si
from .numbers import join_split_words
from .normalize_si import normalize, script_of


@dataclass
class Alignment:
    """Edit counts plus the aligned pairs (ref_token or None, hyp_token or None)."""

    hits: int = 0
    substitutions: int = 0
    deletions: int = 0
    insertions: int = 0
    pairs: list[tuple[str | None, str | None]] = field(default_factory=list)

    @property
    def errors(self) -> int:
        return self.substitutions + self.deletions + self.insertions

    @property
    def ref_len(self) -> int:
        return self.hits + self.substitutions + self.deletions


def align(ref: Sequence[str], hyp: Sequence[str]) -> Alignment:
    """Levenshtein alignment with a backtrace. Ties prefer hit/substitution, then deletion."""
    n, m = len(ref), len(hyp)
    # cost[i][j] = edits to turn ref[:i] into hyp[:j]
    cost = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        cost[i][0] = i
    for j in range(1, m + 1):
        cost[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            same = ref[i - 1] == hyp[j - 1]
            cost[i][j] = min(
                cost[i - 1][j - 1] + (0 if same else 1),
                cost[i - 1][j] + 1,  # deletion
                cost[i][j - 1] + 1,  # insertion
            )

    out = Alignment()
    i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and cost[i][j] == cost[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1]):
            if ref[i - 1] == hyp[j - 1]:
                out.hits += 1
            else:
                out.substitutions += 1
            out.pairs.append((ref[i - 1], hyp[j - 1]))
            i, j = i - 1, j - 1
        elif i > 0 and cost[i][j] == cost[i - 1][j] + 1:
            out.deletions += 1
            out.pairs.append((ref[i - 1], None))
            i -= 1
        else:
            out.insertions += 1
            out.pairs.append((None, hyp[j - 1]))
            j -= 1
    out.pairs.reverse()
    return out


def _rate(alignments: Iterable[Alignment]) -> float:
    errors = ref_len = 0
    for a in alignments:
        errors += a.errors
        ref_len += a.ref_len
    return errors / ref_len if ref_len else 0.0


def _join_if_v2(ref: list[str], hyp: list[str]) -> list[str]:
    return join_split_words(ref, hyp) if normalize_si.SCORING_RULES >= 2 else hyp


def word_alignment(ref: str, hyp: str) -> Alignment:
    ref_tokens = normalize(ref).split()
    return align(ref_tokens, _join_if_v2(ref_tokens, normalize(hyp).split()))


def char_alignment(ref: str, hyp: str) -> Alignment:
    # Characters are Unicode code points of the normalised text, spaces included.
    # Note: a Sinhala vowel sign counts as its own character here.
    return align(list(normalize(ref)), list(normalize(hyp)))


def wer(refs: Sequence[str], hyps: Sequence[str]) -> float:
    """Corpus-level WER: total errors over total reference words (not an average of per-clip WERs)."""
    return _rate(word_alignment(r, h) for r, h in zip(refs, hyps, strict=True))


def cer(refs: Sequence[str], hyps: Sequence[str]) -> float:
    return _rate(char_alignment(r, h) for r, h in zip(refs, hyps, strict=True))


# --- Code-mixed speech -------------------------------------------------------


class Lexicon:
    """Maps different spellings of the same word to one canonical form.

    In code-mixed speech an English word such as "order" may come back from a
    service as "order" (Latin script) or as "ඕඩර්" (Sinhala script). Both are
    reasonable, so neither should count as an error. The lexicon file lists
    these variants. See data/lexicon/code_mixed.tsv.
    """

    def __init__(self, mapping: dict[str, str] | None = None):
        self.mapping = {normalize(k): normalize(v) for k, v in (mapping or {}).items()}

    @classmethod
    def from_tsv(cls, path: str | Path) -> Lexicon:
        mapping: dict[str, str] = {}
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            variant, canonical = line.split("\t")[:2]
            mapping[variant] = canonical
        return cls(mapping)

    def apply(self, tokens: Iterable[str]) -> list[str]:
        return [self.mapping.get(t, t) for t in tokens]


@dataclass
class MixedResult:
    rate: float
    errors_by_script: dict[str, int]
    words_by_script: dict[str, int]

    def script_rate(self, script: str) -> float:
        words = self.words_by_script.get(script, 0)
        return self.errors_by_script.get(script, 0) / words if words else 0.0


def mixed_error_rate(refs: Sequence[str], hyps: Sequence[str], lexicon: Lexicon) -> MixedResult:
    """WER after spelling variants are folded together, plus errors split by the script of the reference word.

    Substitutions and deletions are charged to the script of the reference word
    (so you can see whether a service struggles more with the English or the
    Sinhala parts). Insertions have no reference word and are counted as 'inserted'.
    """
    errors: dict[str, int] = {"si": 0, "latin": 0, "other": 0, "inserted": 0}
    words: dict[str, int] = {"si": 0, "latin": 0, "other": 0}
    alignments = []
    for ref, hyp in zip(refs, hyps, strict=True):
        ref_raw = normalize(ref).split()
        ref_tokens = lexicon.apply(ref_raw)
        hyp_tokens = _join_if_v2(ref_tokens, lexicon.apply(normalize(hyp).split()))
        a = align(ref_tokens, hyp_tokens)
        alignments.append(a)
        # Script is judged on the reference as written by the transcriber.
        scripts = iter(script_of(t) for t in ref_raw)
        for r, h in a.pairs:
            if r is None:
                errors["inserted"] += 1
                continue
            s = next(scripts)
            words[s] += 1
            if h != r:
                errors[s] += 1
    return MixedResult(rate=_rate(alignments), errors_by_script=errors, words_by_script=words)
