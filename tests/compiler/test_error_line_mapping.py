"""Errors name the user's line, number and text (B161, B162, B163, B165; compiler 2.0.4).

B161: a number in one of Python's messages is a line of the transpiled text. It is
mapped to the script line, or cut where it could mislead. B162: an error only
`symtable` finds has a line, a text and a source. B163: a preprocessor error gives
the line as written in `error_line_str`; an unclosed block gives the line that opens
it. B165: an imported DEFINE has its own line number, it was always line 1.
"""

import dsvm_ds2py
import pytest
from compiler.compiler_harness import check_syntax_compile, header_editor_compile, save_compile_one


NO_LINES: tuple[str, ...] = ()
UNTERMINATED = 'unterminated string literal'
MISMATCH = "closing parenthesis ']' does not match opening parenthesis '('"
NO_BLOCK = "expected an indented block after 'while' statement"


@pytest.mark.parametrize(
    ('script', 'line', 'message'),
    [
        ("REM note\n\nVAR a = 'x", 3, f'{UNTERMINATED} (detected at line 3)'),
        ('DEFINE N 1\nCTRL c\nVAR a = (N +\na = 2 ]', 4, f'{MISMATCH} on line 3'),
        ('USE_UH\nREM note\nVAR a = (1 +\na = 2 ]', 4, f'{MISMATCH} on line 3'),
        ('CTRL ALT x\nwhile 1: # go\nSTRING a', 3, f'{NO_BLOCK} on line 2'),
    ],
)
def test_number_in_a_parser_message_is_the_script_line_b161(script: str, line: int, message: str) -> None:
    result = check_syntax_compile(script, ['DEFINE Q 1', 'FUN f()', 'STRING a', 'END_FUN'])
    assert (result.error_comment, result.error_line_number_starting_from_1) == (message, line)
    assert result.error_line_str == script.split('\n')[line - 1]


def test_number_is_cut_for_an_error_in_an_import_b161() -> None:
    result = check_syntax_compile('USE_UH\nf()', ['FUN f()', "VAR a = 'x", 'END_FUN'])
    assert (result.error_comment, result.error_line_number_starting_from_1) == (UNTERMINATED, -2)


def test_number_is_cut_when_it_names_an_import_line_b161() -> None:
    result = check_syntax_compile('USE_UH\nVAR b = 2 ]', ['VAR a = (1 +'])
    assert (result.error_comment, result.error_line_number_starting_from_1) == (MISMATCH, 2)


def test_number_is_cut_after_a_bare_cr_b161() -> None:
    result = check_syntax_compile('VAR b = 1\rb = 2\nVAR a = (1 +\na = 2 ]', NO_LINES)
    assert result.error_comment == MISMATCH


def test_several_numbers_are_cut_b161() -> None:
    assert dsvm_ds2py.map_line_reference('a on line 1 and b on line 2', '', None, {'ds2py_listing': []}) == 'a and b'


def test_header_editor_names_the_header_line_b161() -> None:
    result = header_editor_compile(['REM note', 'VAR a = (1 +', 'a = 2 ]'])
    assert (result.error_comment, result.error_line_number_starting_from_1) == (f'{MISMATCH} on line 2', 3)


@pytest.mark.parametrize(
    ('script', 'line', 'message'),
    [
        ('REM note\nnonlocal a', 2, 'nonlocal declaration not allowed at module level'),
        ('REM note\nFUN f(a)\n  global a\nEND_FUN', 3, "name 'a' is parameter and global"),
        ('REM note\nVAR a = 1\nglobal a', 3, "name 'a' is assigned to before global declaration"),
    ],
)
def test_symtable_error_has_a_line_b162(script: str, line: int, message: str) -> None:
    result = check_syntax_compile(script, NO_LINES)
    assert (result.is_success, result.error_comment, result.error_source_fn) == (False, message, 'main')
    assert result.error_line_number_starting_from_1 == line
    assert result.error_line_str == script.split('\n')[line - 1]
    assert save_compile_one(script, NO_LINES)['error_line'] == line


def test_symtable_error_in_the_header_names_the_header_b162() -> None:
    result = check_syntax_compile('USE_UH\nf(1)', ['REM note', 'FUN f(a)', '  global a', 'END_FUN'])
    assert (result.error_source_fn, result.error_line_number_starting_from_1) == ('USE_UH', -3)
    assert result.error_line_str == '  global a'


@pytest.mark.parametrize(
    ('script', 'line'),
    [
        ('STRING a\n  FUNCTION 1f()', 2),
        ('DEFINE N 5\n  VAR N = 1 // note', 2),
        ('DEFINE A B\nDEFINE B A\n  VAR x = A // note', 3),
        ('  GOTO_PROFILE  ', 1),
        ('  CTRL ZZZ // note', 1),
        ('DEFINE N x\n  REPEAT N', 2),
        ('STRING a\n  REPEAT x // note', 2),
        ('STRING_BLOCK\n  text\n  END_STRINGLN', None),
        ('LOOP0:\nSTRING a\n  END_IF // note', 3),
    ],
)
def test_preprocessor_error_gives_the_script_line_b163(script: str, line: int | None) -> None:
    result = check_syntax_compile(script, NO_LINES)
    assert result.is_success is False
    number = result.error_line_number_starting_from_1
    assert line in {None, number}
    assert result.error_line_str == script.split('\n')[number - 1]


@pytest.mark.parametrize(
    ('opening', 'missing'),
    [
        ('  IF N THEN // note', 'END_IF'),
        ('  FUNCTION f(a)', 'END_FUN'),
        ('  WHILE N // note', 'END_WHILE'),
        ('  REM_BLOCK', 'END_REM'),
        ('  STRING_BLOCK', 'END_STRING'),
        ('  STRINGLN_BLOCK', 'END_STRINGLN'),
    ],
)
def test_unclosed_block_gives_the_line_that_opens_it_b163(opening: str, missing: str) -> None:
    lines = ['DEFINE N 1', opening, 'STRING a']
    result = check_syntax_compile('\n'.join(lines), NO_LINES)
    assert (result.error_comment, result.error_line_number_starting_from_1) == (f'Missing {missing}', 2)
    assert (result.error_line_str, result.error_source_fn) == (opening, 'main')
    imported = check_syntax_compile('USE_UH\nSTRING b', lines)
    assert (imported.error_comment, imported.error_line_number_starting_from_1) == (f'Missing {missing}', -2)
    assert (imported.error_line_str, imported.error_source_fn) == (opening, 'USE_UH')


def test_unclosed_block_on_a_line_number_of_both_imports_has_no_text_b163() -> None:
    broken = ['FUN g()', 'IF 1', 'END_FUN']
    result = check_syntax_compile('USE_UH\nUSE_STDLIB', broken, ['FUN h()', 'IF 2', 'END_IF', 'END_FUN'])
    assert (result.error_comment, result.error_line_number_starting_from_1) == ('Missing END_IF', -2)
    assert (result.error_line_str, result.error_source_fn) == ('', '')


def test_imported_define_is_reported_on_its_own_line_b165() -> None:
    define = '  DEFINE Y 7 // note'
    result = check_syntax_compile('USE_UH\nUSE_STDLIB', ['DEFINE Y 5'], ['STRING a', 'REM note', define])
    assert (result.error_comment, result.error_source_fn) == ('Y is already defined', 'USE_STDLIB')
    assert (result.error_line_number_starting_from_1, result.error_line_str) == (-3, define)


def test_unclosed_block_is_not_blamed_on_an_imported_define_b165() -> None:
    """A DEFINE opens no block, so one on the same line number of the other import is ignored."""
    header = ['REM my header', 'DEFINE SPEED 5']
    result = check_syntax_compile('USE_UH\nUSE_STDLIB\nSTRING x', header, ['REM lib', '  FUN helper()', 'STRING a'])
    assert (result.error_comment, result.error_line_number_starting_from_1) == ('Missing END_FUN', -2)
    assert (result.error_source_fn, result.error_line_str) == ('USE_STDLIB', '  FUN helper()')


def test_unclosed_block_next_to_an_ordinary_line_of_the_other_import_has_no_source_b163() -> None:
    """Known limit: the block tables hold only the number, and two imports can share it."""
    header = ['REM my header', 'VAR speed = 5']
    result = check_syntax_compile('USE_UH\nUSE_STDLIB\nSTRING x', header, ['REM lib', 'FUN helper()', 'STRING a'])
    assert (result.error_comment, result.error_line_number_starting_from_1) == ('Missing END_FUN', -2)
    assert (result.error_source_fn, result.error_line_str) == ('', '')
