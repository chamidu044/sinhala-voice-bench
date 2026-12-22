import unicodedata

from svbench.metrics.normalize_si import normalize, script_of


def test_zero_width_joiner_is_ignored():
    # "ශ්‍රී" (with ZWJ) and "ශ්රී" (without) look alike to a reader; they must score the same.
    assert normalize("ශ්‍රී ලංකා") == normalize("ශ්රී ලංකා")


def test_two_part_vowel_signs_are_unified():
    composed = "කො"  # ක + ො (U+0DDC)
    decomposed = "කො"  # ක + ෙ + ා
    assert normalize(composed) == normalize(decomposed)
    assert unicodedata.normalize("NFC", decomposed) == composed


def test_sinhala_digits_become_ascii():
    assert normalize("෧෨෩") == "123"


def test_punctuation_case_and_spaces():
    assert normalize("  Hello,   WORLD!  ") == "hello world"
    assert normalize("don't") == "dont"
    assert normalize("මගේ order එක තාම deliver වෙලා නෑ.") == "මගේ order එක තාම deliver වෙලා නෑ"


def test_sinhala_vowel_signs_are_kept():
    # Vowel signs are combining marks, not punctuation. Removing them would destroy the word.
    assert normalize("ගිණුමේ") == "ගිණුමේ"


def test_script_of():
    assert script_of("ගිණුම") == "si"
    assert script_of("order") == "latin"
    assert script_of("123") == "other"


def test_spelling_variants_are_treated_as_one_word():
    from svbench.metrics.normalize_si import normalize

    assert normalize("වේලාවක් ඕනේ.") == normalize("වෙලාවක් ඕනෙ")
    assert normalize("වේලාවට") == "වෙලාවට"
