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


def test_numbers_as_digits_or_words_score_the_same():
    from svbench.metrics.errors import wer

    pairs = [
        ("the number is four five two one", "the number is 452 1"),
        ("my address is forty two Galle Road", "my address is 42 Galle Road"),
        ("on the twenty third", "on the 23rd"),
        ("can he come after five", "can he come after 5:00"),
        ("මගේ ගිණුම් අංකය එක දෙක තුන හතර පහ හය", "මගේ ගිණුම් අංකය 123456"),
        ("උදේ දහයට", "උදේ 10:00 ට"),
        ("කොළඹ හතට", "කොළඹ 07ට"),
        ("රුපියල් පන්දහසක්", "රුපියල් 5000 ක්"),
    ]
    for ref, hyp in pairs:
        assert wer([ref], [hyp]) == 0.0, (ref, hyp)


def test_eka_meaning_the_is_not_a_number():
    from svbench.metrics.errors import wer

    # "order එක" means "the order"; writing "1" there is a real mistake.
    assert wer(["මගේ order එක"], ["මගේ order 1"]) > 0


def test_a_word_split_in_two_still_matches():
    from svbench.metrics.errors import wer

    assert wer(["මගේ කාඩ්පත නැති වුණා"], ["මගේ කාඩ් පත නැතිවුණා"]) == 0.0


def test_rules_1_keeps_the_old_scoring():
    from svbench.metrics import normalize_si
    from svbench.metrics.errors import wer

    normalize_si.SCORING_RULES = 1
    try:
        assert wer(["four five"], ["45"]) == 1.0
    finally:
        normalize_si.SCORING_RULES = 2
