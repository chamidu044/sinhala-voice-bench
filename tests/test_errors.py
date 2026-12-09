import jiwer
import pytest

from svbench.metrics.errors import Lexicon, align, cer, mixed_error_rate, wer
from svbench.metrics.normalize_si import normalize

PAIRS = [
    ("the cat sat on the mat", "the cat sat on mat"),
    ("hello world", "hello there world"),
    ("මගේ ගිණුමේ ශේෂය", "මගේ ගිණුම ශේෂය"),
    ("one two three", "four five"),
    ("same", "same"),
]


def test_align_counts():
    a = align("a b c d".split(), "a x c".split())
    assert (a.hits, a.substitutions, a.deletions, a.insertions) == (2, 1, 1, 0)
    assert a.errors == 2 and a.ref_len == 4


@pytest.mark.parametrize("ref,hyp", PAIRS)
def test_wer_matches_jiwer_per_pair(ref, hyp):
    assert wer([ref], [hyp]) == pytest.approx(jiwer.wer(normalize(ref), normalize(hyp)))


def test_corpus_wer_matches_jiwer():
    refs = [normalize(r) for r, _ in PAIRS]
    hyps = [normalize(h) for _, h in PAIRS]
    assert wer([r for r, _ in PAIRS], [h for _, h in PAIRS]) == pytest.approx(jiwer.wer(refs, hyps))


def test_corpus_cer_matches_jiwer():
    refs = [normalize(r) for r, _ in PAIRS]
    hyps = [normalize(h) for _, h in PAIRS]
    assert cer([r for r, _ in PAIRS], [h for _, h in PAIRS]) == pytest.approx(jiwer.cer(refs, hyps))


def test_mixed_error_rate_accepts_sinhala_script_english_words():
    lex = Lexicon({"ඕඩර්": "order", "ඩිලිවර්": "deliver"})
    ref = "මගේ order එක තාම deliver වෙලා නෑ"
    hyp = "මගේ ඕඩර් එක තාම ඩිලිවර් වෙලා නෑ"
    # Plain WER punishes the script choice twice...
    assert wer([ref], [hyp]) == pytest.approx(2 / 7)
    # ...mixed error rate does not.
    assert mixed_error_rate([ref], [hyp], lex).rate == 0.0


def test_mixed_error_breakdown_by_script():
    lex = Lexicon()
    ref = "මගේ order එක තාම deliver වෙලා නෑ"
    hyp = "මගේ ordering එක තාම deliver නෑ"  # one English word wrong, one Sinhala word dropped
    m = mixed_error_rate([ref], [hyp], lex)
    assert m.words_by_script == {"si": 5, "latin": 2, "other": 0}
    assert m.errors_by_script["latin"] == 1
    assert m.errors_by_script["si"] == 1
    assert m.script_rate("latin") == pytest.approx(0.5)
    assert m.rate == pytest.approx(2 / 7)


def test_lexicon_from_tsv(tmp_path):
    p = tmp_path / "lex.tsv"
    p.write_text("# comment\nඕඩර්\torder\n\n", encoding="utf-8")
    assert Lexicon.from_tsv(p).apply(["ඕඩර්", "එක"]) == ["order", "එක"]


def test_repo_lexicon_loads():
    lex = Lexicon.from_tsv("data/lexicon/code_mixed.tsv")
    assert lex.mapping["ඕඩර්"] == "order"
