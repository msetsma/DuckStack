"""duckyScript keywords and key names are not valid variable names (`dsvm_common.is_ds_keyword`).

A name is reserved when it is a Python keyword, a `kw_*` command constant
(`STRING`, `DELAY`, `PUTS`) or a HID key name (`F1`). `VAR $<reserved> = ...`
fails with 'Invalid Variable Name: <name>' instead of compiling a variable that
shadows a command.
"""

import dsvm_common
import pytest
from compiler.compiler_harness import save_compile_one


RESERVED_NAMES = ('STRING', 'DELAY', 'PUTS', 'F1', 'ENTER')


def test_command_keywords_are_in_ds_kw_set() -> None:
    assert {'STRING', 'DELAY', 'PUTS'} <= dsvm_common.ds_kw_set


@pytest.mark.parametrize('name', RESERVED_NAMES)
def test_reserved_name_is_a_keyword(name: str) -> None:
    assert dsvm_common.is_ds_keyword(name) is True


def test_plain_name_is_not_a_keyword() -> None:
    assert dsvm_common.is_ds_keyword('my_count') is False


@pytest.mark.parametrize('name', RESERVED_NAMES)
def test_reserved_variable_name_fails_to_compile(name: str) -> None:
    outcome = save_compile_one(f'VAR ${name} = 1\n', [])
    assert outcome['is_success'] is False
    assert outcome['error_comment'] == f'Invalid Variable Name: {name}'
