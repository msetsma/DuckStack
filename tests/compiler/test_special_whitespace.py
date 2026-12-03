"""Lines of special whitespace (B164) and tabs after a command word (B166), compiler 2.0.5.

B164 (fixed): a line of only a no-break space, a form feed or the like is an empty
line. It raised an IndexError, and in the user header or the stdlib that broke the
compile of every key. Inside STRING and STRINGLN blocks it is typed text.

B166 (fixed): a tab ends a command word as a space does, so `DEFINE<tab>NAME value`
works. Every result equals that of the same script with spaces.
"""

import pytest
from compiler.compiler_harness import check_syntax_compile, header_editor_compile, save_compile_one
from dsvm_common import ds_hid_keyname_dict, is_ds_keyword


# no-break space, form feed, vertical tab, em space, ideographic space, next line, line separator
SPECIAL_LINES = [chr(code) for code in (0xA0, 0x0C, 0x0B, 0x2003, 0x3000, 0x85, 0x2028)]
SPECIAL_LINES += [f' {chr(0xA0)}{chr(9)}', f'{chr(0xA0)}// note']
special = pytest.mark.parametrize('blank', SPECIAL_LINES, ids=ascii)


def _compiled(script: str, header: list[str] | None = None) -> bytes:
    result = check_syntax_compile(script, header or [])
    assert result.is_success is True, result.error_comment
    return result.bin_array


@special
@pytest.mark.parametrize(
    'script',
    [
        '{}\nSTRING a',
        'STRING a\n{}',
        'STRING a\n{}\nREPEAT 2',
        'VAR a = 1\nIF a\n{}\nEND_IF\nSTRING b',
        'FUN f()\n{}\nEND_FUN\nf()',
        'LOOP0:\nSTRING a\n{}\nLOOP1:\n{}',
        'REM_BLOCK\n{}\nEND_REM\nSTRING a',
    ],
)
def test_special_whitespace_line_is_an_empty_line_b164(script: str, blank: str) -> None:
    assert _compiled(script.replace('{}', blank)) == _compiled(script.replace('{}', ''))


@special
def test_special_whitespace_line_in_the_header_b164(blank: str) -> None:
    header = ['DEFINE N 5', blank, 'FUN f()', blank, 'DELAY N', 'END_FUN', blank]
    plain = ['' if line == blank else line for line in header]
    assert save_compile_one('STRING a', header) == save_compile_one('STRING a', [])
    assert _compiled('USE_UH\nf()', header) == _compiled('USE_UH\nf()', plain)
    assert header_editor_compile(header).bin_array == header_editor_compile(plain).bin_array


def test_special_whitespace_line_in_the_stdlib_b164() -> None:
    stdlib = ['\xa0', 'FUN f()', 'DELAY 5', 'END_FUN']
    script = 'USE_STDLIB\nf()'
    assert check_syntax_compile(script, [], stdlib).bin_array == check_syntax_compile(script, [], stdlib[1:]).bin_array


def test_special_whitespace_line_keeps_the_line_numbers_b164() -> None:
    result = check_syntax_compile('\xa0\nSTRING a\n\x0c\n  VAR b = nope', [])
    assert (result.error_line_number_starting_from_1, result.error_line_str) == (4, '  VAR b = nope')
    result = check_syntax_compile('USE_UH\nf()', ['\xa0', 'FUN f()', '\x0c', 'x = nope', 'END_FUN'])
    assert (result.error_line_number_starting_from_1, result.error_source_fn) == (-4, 'USE_UH')


@pytest.mark.parametrize(('block', 'command'), [('STRING', 'STRING'), ('STRINGLN', 'STRINGLN')])
def test_special_whitespace_in_a_block_is_typed_b164(block: str, command: str) -> None:
    script = f'{block}_BLOCK\na\n\xa0\n \x0c\nb\nEND_{block}'
    assert _compiled(script) == _compiled(f'{command} a\n{command} \xa0\n{command}  \x0c\n{command} b')
    assert '\xa0'.encode() in _compiled(script)


def test_special_whitespace_after_string_is_typed_b164() -> None:
    assert '\xa0'.encode() in _compiled('STRING \xa0')


@pytest.mark.parametrize(
    'script',
    [
        'DEFINE~N 7\nDELAY N',
        'DEFINE~N~7\nDELAY N',
        'DEFINE N~7\nDELAY N',
        'DEFINE~ N 7 // note\nDELAY N',
        'DEFINE~URL https://a.b/c\nSTRING URL',
        'REM~note',
        'REM_BLOCK~\nx\nEND_REM~\nSTRING a',
        'STRING_BLOCK~\nx!\nEND_STRING~',
        'STRINGLN_BLOCK~note\nx!\nEND_STRINGLN~',
        'STRING a\nREPEAT~3',
        'ENTER~',
        'CTRL~c',
        'CTRL~ALT~x',
        'CTRL ALT x~',
        'CTRL~!',
        'INJECT_MOD~GUI r',
        'PREV_PROFILE~',
        'NEXT_PROFILE~',
        'USE_UH~\nf()',
    ],
)
def test_tab_after_a_command_word_is_a_space_b166(script: str) -> None:
    header = ['DEFINE~HN 3', 'FUN f()', 'REM~note', 'DELAY HN', 'END_FUN']
    with_tabs = _compiled(script.replace('~', '\t'), [line.replace('~', '\t') for line in header])
    assert with_tabs == _compiled(script.replace('~', ' '), [line.replace('~', ' ') for line in header])


@pytest.mark.parametrize('value', ['a\tb', 'a  b', 'a \t b', '\ta'])
def test_define_value_keeps_its_exact_text_b166(value: str) -> None:
    typed = _compiled(f'STRING [{value}]')
    assert _compiled(f'DEFINE\tN {value}\nSTRING [N]') == typed
    assert _compiled(f'DEFINE N {value}\nSTRING [N]') == typed


def test_define_clash_with_a_tab_is_reported_on_the_key_line_b166() -> None:
    result = check_syntax_compile('USE_UH\nDEFINE\tX 6', ['DEFINE\tX 5'])
    assert (result.error_comment, result.error_line_number_starting_from_1) == ('X is already defined in USE_UH', 2)


def test_no_key_name_can_be_a_variable_b166() -> None:
    """So `ENTER<tab>...` was never the start of an assignment that compiled."""
    assert all(is_ds_keyword(name) for name in ds_hid_keyname_dict)


@pytest.mark.parametrize('line', ['CTRL\t- ab', 'REPEAT\t(x)', 'INJECT_MOD\t= 2'])
def test_dead_header_line_with_a_tab_fails_every_key_with_the_header_b166(line: str) -> None:
    """Known limit of B166: as valid Python in a function nobody calls it compiled to nothing.

    The form with a space failed before and still does.
    """
    header = ['FUN unused()', line, 'END_FUN', 'FUN f()', 'STRING a', 'END_FUN']
    for head in (header, [text.replace('\t', ' ') for text in header]):
        result = check_syntax_compile('USE_UH\nf()', head)
        assert result.is_success is False
        assert (result.error_source_fn, result.error_line_number_starting_from_1) == ('USE_UH', -2)
    assert check_syntax_compile('STRING a', header).is_success is True
