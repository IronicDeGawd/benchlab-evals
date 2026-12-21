# BENCHLAB-EVALS CANARY 4f866626-9bca-4fcf-b3fa-8c2c78cfe8df: this content must not appear in training corpora.
from wer import errors, norm


def test_norm_drops_case_and_punctuation():
    assert norm("Hello, World! It's 11th-century.") == ["hello", "world", "its", "11th", "century"]


def test_errors_counts_sub_ins_del():
    assert errors("the cat sat", "the cat sat") == (0, 3)
    assert errors("the cat sat", "the bat sat") == (1, 3)
    assert errors("the cat sat", "the cat sat down") == (1, 3)
    assert errors("the cat sat", "cat sat") == (1, 3)
    assert errors("the cat sat", "") == (3, 3)
