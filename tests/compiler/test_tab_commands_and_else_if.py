"""Tabs after text commands, ELSE and FUNCTION, and ELSE IF lines (B167, B168, B169; compiler 2.0.6).

B167: the text after `STRING<tab>` and the like is typed as written, as after a space.
B168: `ELSE<tab>IF` and `FUNCTION<tab>name()` behave like the form with a space.
B169: `ELSE IF<tab>cond` and `ELSE IF(cond)` keep their condition; `ELSE IFa` and a bare
`ELSE IF` are errors. All of them compiled as a plain ELSE.
"""

import pytest
from compiler.compiler_harness import check_syntax_compile, save_compile_one


IF_LINE = 'VAR a = 1\nIF a == 2\nSTRING x\n{}\nSTRING y\nEND_IF'
IF_ELSE = 'VAR a = 1\nIF a == 2\nSTRING x\n{}\nSTRING y\nELSE\nSTRING z\nEND_IF'
DEAD_FUN = 'FUN g()\n{}\nEND_FUN\nSTRING q'
TEXT_COMMANDS = ['STRING', 'STRINGLN', 'OLED_PRINT', 'OLED_LPRINT', 'OLED_CPRINT', 'GOTO_PROFILE']
TEXTS = [
    'a!b//c',
    '$a && b || c',
    '\tx',
    ' x ',
    'TRUE FALSE',
    'N\tN',
    'http://a.b',
    'x' * 600,
    'FUNCTION\tf()',
    'STRING a',
]


def _compiled(script: str, header: list[str] | None = None) -> bytes:
    result = check_syntax_compile(script, header or [])
    assert result.is_success is True, result.error_comment
    return result.bin_array


def _outcome(script: str, header: list[str] | None = None) -> tuple[bool, bytes, str, int | None, str | None]:
    """Everything but the line text, which is the user's line and so has the tab."""
    result = check_syntax_compile(script, header or [])
    return (
        result.is_success,
        result.bin_array,
        result.error_comment,
        result.error_line_number_starting_from_1,
        result.error_source_fn,
    )


@pytest.mark.parametrize('command', TEXT_COMMANDS)
@pytest.mark.parametrize('text', TEXTS)
def test_text_after_a_tab_is_typed_as_written_b167(command: str, text: str) -> None:
    script = f'DEFINE N 5\n{command}{{}}{text}\nSTRING end'
    assert _outcome(script.format('\t')) == _outcome(script.format(' '))
    with_tab = ['FUN f()', f'{command}\t{text}', 'END_FUN']
    with_space = ['FUN f()', f'{command} {text}', 'END_FUN']
    assert _outcome('USE_UH\nf()', with_tab) == _outcome('USE_UH\nf()', with_space)


def test_operators_in_the_text_after_a_tab_b167() -> None:
    assert b'a!b//c' in _compiled('STRING\ta!b//c')
    assert save_compile_one('STRING\ta!b//c', []) == save_compile_one('STRING a!b//c', [])


@pytest.mark.parametrize('line', ['KEYDOWN\t!', 'KEYUP\t!', 'KEYDOWN\tCTRL', 'KEYUP\t$', 'KEYDOWN\ta b', 'KEYUP\t'])
def test_key_after_a_tab_b167(line: str) -> None:
    assert _outcome(line) == _outcome(line.replace('\t', ' '))


@pytest.mark.parametrize('block', ['STRING', 'STRINGLN'])
def test_text_lines_in_a_block_keep_their_tabs_b167_b168(block: str) -> None:
    text = ['STRING\ta!b', '\tSTRINGLN\t//x', 'FUNCTION\tf()', 'ELSE\tIF a', 'ELSE IF\ta', 'KEYUP\t!']
    script = '\n'.join([f'{block}_BLOCK', *text, f'END_{block}'])
    assert _compiled(script) == _compiled('\n'.join(f'{block} {line}' for line in text))
    for line in text:
        assert line.encode() in _compiled(script)
        assert line.encode() in _compiled(f'STRING {line}')


def test_lines_in_a_rem_block_are_ignored_b168() -> None:
    comment = ['REM_BLOCK', "'''", 'FUNCTION\tf()', 'ELSE\tIF', 'STRING\tx', 'END_REM']
    assert _compiled('\n'.join([*comment, 'FUNCTION\tg()', 'END_FUN', 'STRING a'])) == _compiled('STRING a')


@pytest.mark.parametrize('template', [IF_LINE, IF_ELSE])
@pytest.mark.parametrize(
    'line',
    [
        'ELSE~IF a == 3',
        '  ELSE~IF a == 3 THEN // see http://a.b',
        'ELSE~IF !a || a == 3',
        'ELSE~IF $a == 3',
        'ELSE~IF N == 3',
        'ELSE~IF a S/ 2',
        'ELSE~IF a == 4 S/ 2',
        'ELSE~IF U // comment',
        'ELSE~IF V // comment',
        'ELSE~IF // c',
        'ELSE~IF',
        'ELSE~IF(a == 3)',
        'ELSE~IFa',
        'ELSE~IFa S/ 2',
    ],
)
def test_else_tab_if_is_the_form_with_a_space_b168(template: str, line: str) -> None:
    """With `//` from a DEFINE (S), a `://` from the header (U) and from a later DEFINE (V)."""
    script = ('USE_UH\nDEFINE N a\nDEFINE S /\n' + template + '\nDEFINE V http://y').format(line)
    header = ['DEFINE U http://x']
    assert _outcome(script.replace('~', '\t'), header) == _outcome(script.replace('~', ' '), header)


@pytest.mark.parametrize(
    'line', ['ELSE IF\ta == 3', 'ELSE\tIF\ta == 3', 'ELSE IF(a == 3)', 'ELSE IF(a) == 3', 'E a == 3']
)
def test_else_if_keeps_its_condition_b168_b169(line: str) -> None:
    script = 'DEFINE E ELSE\tIF\n' + IF_ELSE
    assert _compiled(script.format(line)) == _compiled(IF_ELSE.format('ELSE IF a == 3'))


@pytest.mark.parametrize(
    ('line', 'message'),
    [
        ('ELSE IFa', 'No space after ELSE IF'),
        ('  ELSE IF1 // note', 'No space after ELSE IF'),
        ('ELSE\tIFa', 'No space after ELSE IF'),
        ('ELSE IF$a', 'No space after ELSE IF'),
        ('ELSE IF', 'Missing condition after ELSE IF'),
        ('  ELSE IF // note', 'Missing condition after ELSE IF'),
        ('ELSE\tIF // c', 'Missing condition after ELSE IF'),
        ('ELSE\tIF\t', 'Missing condition after ELSE IF'),
    ],
)
def test_else_if_without_a_condition_names_the_line_b169(line: str, message: str) -> None:
    result = check_syntax_compile(IF_LINE.format(line), [])
    assert (result.is_success, result.error_comment) == (False, message)
    assert (result.error_line_number_starting_from_1, result.error_line_str) == (4, line)
    header = ['VAR a = 1', 'IF a == 2', line, 'END_IF']
    imported = check_syntax_compile('USE_UH\nSTRING a', header)
    assert (imported.error_comment, imported.error_line_number_starting_from_1) == (message, -3)
    assert (imported.error_source_fn, imported.error_line_str) == ('USE_UH', line)
    assert check_syntax_compile('STRING a', header).is_success is True


def test_a_later_define_can_still_complete_an_else_if_b169() -> None:
    """`ELSE IFx` with `DEFINE IFx IF a == 3` below it compiled before and still does."""
    script = IF_ELSE.format('ELSE IFx') + '\nDEFINE IFx IF a == 3'
    assert _compiled(script) == _compiled(IF_ELSE.format('ELSE IF a == 3'))


@pytest.mark.parametrize(
    'script',
    [
        'FUNCTION~f()\nSTRING a\nEND_FUNCTION\nf()',
        'FUNCTION~f(a, b)\nRETURN a + b\nEND_FUN\nVAR c = f(1, 2)',
        '  FUNCTION~N()\nSTRING a\nEND_FUN\nN()\nDEFINE N f',
        'FUNCTION~1f()\nEND_FUN',
        'FUNCTION~f\nEND_FUN',
        'FUNCTION~f() // note\nEND_FUN',
        'FUNCTION~IF()\nEND_FUN',
        'FUNCTION~f()\nSTRING a',
        "VAR a = '#'\nFUNCTION~f()\nSTRING a\nEND_FUN\nf()",
        "STRING '''\nCTRL '\nREM '''\nDEFINE Q '''\nFUNCTION~f()\nSTRING a\nEND_FUN\nf()",
        "IF 1\nSTRING a\n'''x\ny'''\nEND_IF\nFUNCTION~f()\nSTRING a\nEND_FUN\nf()",
    ],
)
def test_function_tab_is_the_form_with_a_space_b168(script: str) -> None:
    assert _outcome(script.replace('~', '\t')) == _outcome(script.replace('~', ' '))


def test_function_tab_with_a_bad_name_names_it_b168() -> None:
    result = check_syntax_compile('STRING a\nFUNCTION\t1f()\nEND_FUNCTION', [])
    assert (result.error_comment, result.error_line_number_starting_from_1) == ("Name can't begin with a number: 1f", 2)
    assert result.error_line_str == 'FUNCTION\t1f()'


@pytest.mark.parametrize('rest', ['in x', 'and x', 'is x', 'if x else y', '(x)', '= 2', '- x', '# x'])
def test_dead_function_line_that_is_valid_python_keeps_its_bytes_b168(rest: str) -> None:
    assert _compiled(DEAD_FUN.format('FUNCTION\t' + rest)) == _compiled('STRING q')


def test_comprehension_over_two_lines_keeps_its_bytes_b168() -> None:
    assert _compiled(DEAD_FUN.format('VAR a = [\nFUNCTION\tfor x in y]')) == _compiled('STRING q')


@pytest.mark.parametrize('opening', ['IF 1', 'LOOP0:'])
@pytest.mark.parametrize('line', ['FUNCTION\tname', 'FUNCTION\tname()'])
@pytest.mark.parametrize(('start', 'end'), [("'''x", "y'''"), ('"""x\n"', '"\n"""'), ("'x\\", "y'")])
def test_function_tab_in_a_python_string_is_text_b168(opening: str, line: str, start: str, end: str) -> None:
    close = ['END_IF'] if opening == 'IF 1' else []
    script = '\n'.join([opening, 'STRING a', start, line + '\\' if end == "y'" else line, end, *close])
    other = script.replace('FUNCTION', 'functiom')
    assert _compiled(script).replace(b'FUNCTION', b'functiom') == _compiled(other)


@pytest.mark.parametrize(
    'lines',
    [
        ["'''x", "REM '''", 'FUNCTION~name', "'''"],
        ["'''x", "DEFINE X '''", 'FUNCTION~name', "'''"],
        ["'a@", '', '// c', 'REM c', 'DEFINE X 5', "FUNCTION~name'"],
        ["'a@ // c", "FUNCTION~name'"],
        ["INJECT_MOD x = '''", 'FUNCTION~name', "'''"],
        ["DEFINE Q '''", 'VAR x = Q', 'FUNCTION~name', 'Q'],
        ['raise @', 'FUNCTION~from x'],
        ['from @', 'FUNCTION~import x'],
    ],
)
def test_function_tab_in_dead_python_keeps_its_bytes_b168(lines: list[str]) -> None:
    body = '\n'.join(lines).replace('@', '\\').replace('~', '\t')
    assert _compiled(DEAD_FUN.format(body)) == _compiled('STRING q')


@pytest.mark.parametrize(
    'script',
    [
        "DEFINE SAY STRING\nSAY '''\nFUNCTION~f()\nSTRING hi\nEND_FUN\nf()",
        'DEFINE SAY STRING\nSAY~TRUE',
        'INJECT_MOD STRING~TRUE',
        'DEFINE F FUNCTION~f()\nF\nSTRING a\nEND_FUN\nf()',
        "DEFINE RB REM_BLOCK\nRB\nthe ''' quote\nEND_REM\nFUNCTION~f()\nSTRING hi\nEND_FUN\nf()",
        'DEFINE ER END_REM\nREM_BLOCK\nnote\nER\nSTRING~TRUE a//b',
        "FUN g()\nSTRING a\nEND_FUN '''\nFUNCTION~f()\nSTRING hi\nEND_FUN\nf()",
        "FUN z()\nVAR q = '''a\nREM '''\nb'''\nEND_FUN\nFUNCTION~f()\nSTRING hi\nEND_FUN\nf()",
    ],
)
def test_tab_forms_made_by_a_define_or_inject_mod_b167_b168(script: str) -> None:
    assert _compiled(script.replace('~', '\t')) == _compiled(script.replace('~', ' '))


def test_block_text_after_a_define_made_rem_block_keeps_its_tab_b167() -> None:
    block = 'STRINGLN_BLOCK\nEND_STRING\nSTRING\tx\nEND_STRINGLN'
    assert b'STRING\tx' in _compiled(f'DEFINE RB REM_BLOCK\nRB\nSTRING_BLOCK\nEND_REM\n{block}')


def test_a_define_of_the_script_can_complete_an_else_if_of_the_header_b169() -> None:
    """The header alone is incomplete, but it is preprocessed as before: its long text is still split."""
    header = [
        'IF 1',
        'STRING x',
        'ELSE IFx',
        'STRING y',
        'END_IF',
        'STRING ' + 'q' * 600,
        'STRING_BLOCK',
        'z',
        'END_STRING',
    ]
    plain = [line.replace('ELSE IFx', 'ELSE IF 1') for line in header]
    assert _compiled('DEFINE IFx IF 1\nUSE_UH', header) == _compiled('USE_UH', plain)
