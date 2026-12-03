"""The character whitelists for key combos and variable names (`dsvm_common`).

`valid_combo_chars` is what `parse_combo` accepts for a combo word that is not a
key name (`CTRL s`, `CTRL -`); `valid_var_chars` is what `is_valid_var_name`
accepts in a VAR/FUN/DEFINE name. A character missing from either set makes
ordinary scripts fail to compile, so Save refuses the profile.
"""

import string

import dsvm_common
import pytest
from compiler.compiler_harness import save_compile_one


COMBO_CHARS = frozenset(chr(code) for code in range(0x21, 0x7F)) - frozenset(string.ascii_uppercase)


def test_valid_combo_chars() -> None:
    assert dsvm_common.valid_combo_chars == COMBO_CHARS


def test_valid_var_chars() -> None:
    assert dsvm_common.english_alphabets == frozenset(string.ascii_letters)
    assert dsvm_common.valid_var_chars == frozenset(string.ascii_letters + string.digits + '_')


@pytest.mark.parametrize('char', sorted(COMBO_CHARS))
def test_combo_with_each_char_compiles(char: str) -> None:
    assert save_compile_one(f'CTRL {char}\n', [])['is_success'] is True


def test_combo_with_exclamation_mark_presses_it() -> None:
    outcome = save_compile_one('CTRL !\n', [])
    assert outcome['is_success'] is True
    assert outcome['dsb_hex'] == 'ff0200010102410121014101210142010102420b'


def test_combo_with_exclamation_mark_in_a_longer_word_still_fails() -> None:
    outcome = save_compile_one('CTRL a!\n', [])
    assert outcome['is_success'] is False
    assert outcome['error_comment'] == 'Invalid combo character'


def test_exclamation_mark_outside_combos_is_still_not() -> None:
    negated = save_compile_one('VAR a = 0\nIF !a THEN\nSTRING x\nEND_IF\n', [])
    spelled = save_compile_one('VAR a = 0\nIF not a THEN\nSTRING x\nEND_IF\n', [])
    assert negated['is_success'] is True
    assert negated == spelled


# B61: kept on purpose (owner decision 2026-12-02)
def test_combo_upper_case_letter_is_checked_lowered_but_sent_as_typed() -> None:
    upper = save_compile_one('CTRL S\n', [])
    assert upper['is_success'] is True
    assert upper != save_compile_one('CTRL s\n', [])
    assert upper['dsb_hex'] == 'ff0200010102410153014101530142010102420b'


def test_variable_using_every_name_char_compiles() -> None:
    name = string.ascii_letters + string.digits + '_'
    assert save_compile_one(f'VAR ${name} = 1\nSTRING ${name}\n', [])['is_success'] is True
