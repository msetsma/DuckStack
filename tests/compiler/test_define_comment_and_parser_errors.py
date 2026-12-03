"""DEFINE comment cutting (B59) and errors only Python's parser catches (B64).

B59 (fixed): a DEFINE line's trailing comment starts at its first `//`, in
every pass, so `DEFINE X a//b//c` defines X as `a` instead of failing with
"X is already defined". The `//` of `://` starts no comment (B30, fixed).

B64 (fixed): a line the preprocessor lets through but whose transpiled Python
does not parse reports "Unknown command or invalid syntax" instead of Python's
"invalid syntax", and its `error_line_str` has no trailing newline. Since
compiler 2.0.3 `error_line_str` is the user's own line, for these errors and for
codegen errors, in the script and in an import (it was the transpiled Python
line, or for a codegen error in an import an unrelated line of the script).
"""

import pytest
from compiler.compiler_harness import check_syntax_compile, save_compile_one


UNKNOWN_COMMAND = 'Unknown command or invalid syntax'


def test_define_value_with_two_comments_compiles() -> None:
    two_comments = save_compile_one('DEFINE X a//b//c\nSTRING X\n', [])
    assert two_comments['is_success'] is True
    assert two_comments == save_compile_one('DEFINE X a\nSTRING X\n', [])


def test_define_value_with_one_comment_is_unchanged() -> None:
    one_comment = save_compile_one('DEFINE X a // note\nSTRING X\n', [])
    assert one_comment == save_compile_one('DEFINE X a\nSTRING X\n', [])


@pytest.mark.parametrize(
    ('define', 'typed'),
    [
        ('https://a.b/c', 'https://a.b/c'),
        ('https://a.b/c // note', 'https://a.b/c'),
        ('https://a.b//c', 'https://a.b'),
        ('file:///c//note', 'file:///c'),
        ('a:// note', 'a:// note'),
        ('a: // note', 'a:'),
        ('5//note', '5'),
        ('5 // http://a.b', '5'),
    ],
)
def test_url_in_define_is_no_comment(define: str, typed: str) -> None:
    plain = save_compile_one(f'STRING {typed}\n', [])
    assert save_compile_one(f'DEFINE VALUE {define}\nSTRING VALUE\n', []) == plain
    assert save_compile_one('USE_UH\nSTRING VALUE\n', [f'DEFINE VALUE {define}']) == plain


def test_url_in_another_line_is_still_cut() -> None:
    assert save_compile_one('DELAY 5 // see http://a.b\n', []) == save_compile_one('DELAY 5\n', [])
    assert save_compile_one('DELAY 5 ://x\n', [])['is_success'] is False


def test_define_redefined_after_comment_cut_still_clashes() -> None:
    outcome = save_compile_one('DEFINE X a//b\nDEFINE X b//a\nSTRING X\n', [])
    assert outcome['is_success'] is False
    assert outcome['error_comment'] == 'X is already defined'


def test_define_with_two_comments_in_header_imports_the_cut_value() -> None:
    script = 'USE_UH\nSTRING HDR_X\n'
    outcome = save_compile_one(script, ['DEFINE HDR_X a//b//c'])
    assert outcome == save_compile_one(script, ['DEFINE HDR_X a'])


@pytest.mark.parametrize(
    ('script', 'line', 'line_str'),
    [
        ('STRING a\nXLOOP0:\nSTRING b\n', 2, 'XLOOP0:'),
        ('string lowercase is a name\n', 1, 'string lowercase is a name'),
        ('MOUSE_MOVE 1 , 2\n', 1, 'MOUSE_MOVE 1 , 2'),
    ],
)
def test_parser_only_error_names_the_problem(script: str, line: int, line_str: str) -> None:
    result = check_syntax_compile(script, [])
    assert result.is_success is False
    assert result.error_comment == UNKNOWN_COMMAND
    assert result.error_line_number_starting_from_1 == line
    assert result.error_line_str == line_str
    saved = save_compile_one(script, [])
    assert saved['error_comment'] == UNKNOWN_COMMAND
    assert saved['error_line_str'] == line_str


def test_other_parser_messages_are_kept_without_newline() -> None:
    result = check_syntax_compile('VAR a = (1 +\n', [])
    assert result.is_success is False
    assert result.error_comment == "'(' was never closed"
    assert result.error_line_str == 'VAR a = (1 +'


@pytest.mark.parametrize(
    ('script', 'line'),
    [
        ('DEFINE N 1 , 2\nIF 1 THEN\n   MOUSE_MOVE N // go\nEND_IF', 3),
        ('STRING a\nIF a b THEN\nSTRING x\nEND_IF', 2),
        ('LOOP0:\nSTRING a\nLOOP1:\n  MOUSE_MOVE 1 , 2', 4),
        ('STRING a\ntry:\nSTRING_BLOCK\n  typed\nEND_STRING', 4),
        ('try:\nSTRINGLN ' + 'x' * 600, 2),
        ('VAR a = 1\nIF nope THEN\nEND_IF', 2),
        ('DEFINE Q nope\nVAR a = 1\n  a = Q // note', 3),
    ],
)
def test_error_line_str_is_the_script_line(script: str, line: int) -> None:
    result = check_syntax_compile(script, [])
    assert result.is_success is False
    assert result.error_line_number_starting_from_1 == line
    assert result.error_line_str == script.split('\n')[line - 1]


@pytest.mark.parametrize(
    ('bad_line', 'comment'),
    [
        ('    VAR k = Q +', UNKNOWN_COMMAND),
        ('    MOUSE_MOVE Q , 2 // go', UNKNOWN_COMMAND),
        ('    $k = Q // note', 'Unknown symbol "k" in function "f()"'),
    ],
)
@pytest.mark.parametrize('tag', ['USE_UH', 'USE_STDLIB'])
def test_error_line_str_is_the_import_line(tag: str, bad_line: str, comment: str) -> None:
    source = ['DEFINE Q 7', 'FUNCTION f()', bad_line, 'END_FUNCTION']
    header, stdlib = (source, []) if tag == 'USE_UH' else ([], source)
    result = check_syntax_compile(f'{tag}\nf()\nSTRING tail1\nSTRING tail2', header, stdlib)
    assert result.error_comment == comment
    assert result.error_source_fn == tag
    assert result.error_line_number_starting_from_1 == -3
    assert result.error_line_str == bad_line


def test_generated_line_has_no_error_line_str() -> None:
    result = check_syntax_compile('@a\nUSE_UH', ['LOOP0:', 'STRING x'])
    assert result.is_success is False
    assert result.error_line_number_starting_from_1 == 0
    assert result.error_line_str == ''


def test_unmapped_parser_line_keeps_the_parser_text() -> None:
    result = check_syntax_compile('STRING a\nVAR b = 1\rx y z', [])
    assert result.error_line_number_starting_from_1 == 0
    assert result.error_line_str == 'x y z'
