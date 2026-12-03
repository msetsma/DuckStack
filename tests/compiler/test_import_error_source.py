"""B32/B51: compile errors name the source of their line, and a key DEFINE that
clashes with an imported DEFINE is reported on the key's own line.

`compile_result.error_source_fn` is `main` for the script, the import name
(`USE_UH`, `USE_STDLIB`) for an imported line. No `.dsb` output changes: every
case here either failed to compile before the fix or compiles the same.
"""

import pytest
from compiler.compiler_harness import check_syntax_compile, save_compile_one
from dsvm_common import DSVM_DEFAULT_FN, compile_result


HEADER = ('DEFINE X 5', 'FUN show()', '    STRING X', 'END_FUN')
NO_STDLIB: tuple[str, ...] = ()
BROKEN_STDLIB = ('FUN BAD(n)', '    RETURN n + _NOT_RESERVED', 'END_FUN')


def _check(script: str, header: tuple[str, ...] = HEADER, stdlib: tuple[str, ...] = NO_STDLIB) -> compile_result:
    return check_syntax_compile(script, header, stdlib)


@pytest.mark.parametrize(('script', 'line'), [('USE_UH\nDEFINE X 6\nSTRING X', 2), ('DEFINE X 6\nUSE_UH\nSTRING X', 1)])
def test_key_define_clash_is_reported_on_the_key_line_b51(script: str, line: int) -> None:
    result = _check(script)
    assert result.is_success is False
    assert result.error_comment == 'X is already defined in USE_UH'
    assert result.error_line_number_starting_from_1 == line
    assert result.error_line_str == 'DEFINE X 6'
    assert result.error_source_fn == DSVM_DEFAULT_FN


def test_save_path_reports_the_key_line_too_b51() -> None:
    described = save_compile_one('USE_UH\nDEFINE X 6\nSTRING X', list(HEADER), stdlib_lines=NO_STDLIB)
    assert described['error_comment'] == 'X is already defined in USE_UH'
    assert described['error_line'] == 2


def test_key_define_with_the_same_value_still_compiles() -> None:
    assert _check('DEFINE X 5\nUSE_UH\nSTRING X').is_success is True


def test_header_define_still_reaches_scripts_that_use_the_header() -> None:
    with_header = _check('USE_UH\nSTRING X')
    literal = _check('STRING 5', header=())
    assert with_header.bin_array == literal.bin_array


def test_header_define_does_not_reach_scripts_without_use_uh() -> None:
    assert _check('STRING X').bin_array == _check('STRING X', header=()).bin_array


def test_clash_between_two_imports_stays_on_the_import_line() -> None:
    result = _check('USE_UH\nUSE_STDLIB', header=('DEFINE Y 5',), stdlib=('DEFINE Y 7',))
    assert result.error_comment == 'Y is already defined'
    assert result.error_line_number_starting_from_1 == -1
    assert result.error_source_fn == 'USE_STDLIB'


@pytest.mark.parametrize('tag', ['USE_UH', 'USE_STDLIB'])
def test_unclosed_block_in_an_import_names_that_import_b32(tag: str) -> None:
    broken = ('FUN g()', 'IF 1', 'END_FUN')
    header, stdlib = (broken, NO_STDLIB) if tag == 'USE_UH' else ((), broken)
    result = _check(f'{tag}\ng()', header=header, stdlib=stdlib)
    assert result.error_comment == 'Missing END_IF'
    assert result.error_line_number_starting_from_1 == -2
    assert result.error_source_fn == tag


def test_python_syntax_error_in_header_names_the_header_b32() -> None:
    result = _check('USE_UH\nf()', header=('FUN f()', 'VAR k = 1 +', 'END_FUN'))
    assert result.error_comment == 'Unknown command or invalid syntax'
    assert result.error_line_number_starting_from_1 < 0
    assert result.error_source_fn == 'USE_UH'


def test_codegen_error_in_stdlib_names_the_stdlib_b32() -> None:
    result = _check('USE_UH\nUSE_STDLIB\nVAR q = BAD(-3)', stdlib=BROKEN_STDLIB)
    assert result.error_comment == 'Unknown symbol "_NOT_RESERVED" in function "BAD()"'
    assert result.error_line_number_starting_from_1 < 0
    assert result.error_source_fn == 'USE_STDLIB'


def test_script_error_names_the_script() -> None:
    result = _check('USE_UH\nVAR a = 1\na = $$')
    assert result.error_line_number_starting_from_1 == 3
    assert result.error_source_fn == DSVM_DEFAULT_FN


def test_clash_between_two_imports_is_not_moved_onto_an_agreeing_script_line() -> None:
    result = _check('USE_UH\nUSE_STDLIB\nDEFINE Y 5', header=('DEFINE Y 5',), stdlib=('DEFINE Y 7',))
    assert result.error_comment == 'Y is already defined'
    assert result.error_line_number_starting_from_1 < 0
    assert result.error_source_fn == 'USE_STDLIB'


@pytest.mark.parametrize('tag', ['USE_UH', 'USE_STDLIB'])
def test_combo_error_in_an_import_names_that_import_b32(tag: str) -> None:
    broken = ('FUN f()', 'CTRL ZZZ', 'END_FUN')
    header, stdlib = (broken, NO_STDLIB) if tag == 'USE_UH' else ((), broken)
    result = _check(f'{tag}\nf()\nSTRING hi', header=header, stdlib=stdlib)
    assert result.error_comment == 'Invalid combo character'
    assert result.error_line_number_starting_from_1 == -2
    assert result.error_source_fn == tag


@pytest.mark.parametrize('script', ['USE_STDLIB\nUSE_UH\ng()', 'USE_UH\nUSE_STDLIB\ng()'])
def test_unclosed_block_with_both_imports_is_unknown_not_guessed_b32(script: str) -> None:
    header = ('FUN g()', 'IF 1', 'END_FUN')
    stdlib = ('FUN h()', 'IF 1', 'END_IF', 'END_FUN')
    result = _check(script, header=header, stdlib=stdlib)
    assert result.error_comment == 'Missing END_IF'
    assert result.error_source_fn == ''
