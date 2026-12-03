"""Character operands of KEYDOWN and KEYUP (B27 and B130, fixed).

The operand is `type << 8 | code`, with type 1 for a character. A character up to
U+00FF is its own code (255 included, B27). The euro sign is 0x80, the code the
firmware gives it when STRING types it (`utf8ascii` in `keyboard.c`). Any other
character above U+00FF has no keymap slot and fails the compile (B130). Combos
(`CTRL x`) accept ASCII characters only, so they never reach this code.
"""

import pytest
from compiler.compiler_harness import check_syntax_compile, header_editor_compile, save_compile_one


OPCODES = {'KEYDOWN': 65, 'KEYUP': 66}
commands = pytest.mark.parametrize('command', sorted(OPCODES))


def _key_hex(command: str, code: int) -> str:
    return bytes([1, code, 1, OPCODES[command]]).hex()


@commands
def test_every_latin1_character_is_its_own_code(command: str) -> None:
    chars = [chr(code) for code in range(0x21, 0x100) if not chr(code).isspace()]
    script = '\n'.join(f'{command} {char}' for char in chars)
    expected = 'ff0200' + ''.join(_key_hex(command, ord(char)) for char in chars) + '0b'
    assert save_compile_one(script, [])['dsb_hex'] == expected


@commands
def test_euro_sign_is_the_firmware_code(command: str) -> None:
    assert save_compile_one(f'{command} \u20ac\n', [])['dsb_hex'] == f'ff0200{_key_hex(command, 0x80)}0b'


@commands
@pytest.mark.parametrize('char', ['\u0100', '\u0141', '\u20ab', '\u20ad', '\uffff', '\U0001f600'])
def test_other_character_fails_on_its_line(command: str, char: str) -> None:
    result = check_syntax_compile(f'STRING a\nIF 1\n{command} a\n{command} {char}\nEND_IF\n', [])
    assert result.is_success is False
    assert result.error_comment == f'Invalid Key: {char} (not a character the keymap can hold)'
    assert result.error_line_number_starting_from_1 == 4
    assert result.error_line_str == f'{command} {char}'


@commands
def test_header_error_names_the_header_line(command: str) -> None:
    header = ['FUN bad()', f'{command} \u0141', 'END_FUN']
    assert header_editor_compile(header).error_line_number_starting_from_1 == 2
    imported = check_syntax_compile('USE_UH\nbad()\n', header)
    assert (imported.is_success, imported.error_line_number_starting_from_1) == (False, -2)
    assert imported.error_source_fn == 'USE_UH'


def test_combo_still_rejects_the_euro_sign() -> None:
    assert save_compile_one('CTRL \u20ac\n', [])['error_comment'] == 'Invalid combo character'


def test_code_255_bytes_are_pinned() -> None:
    """B27: was code 0 (`0001`). The corpus script `B27_key_operand_mod_ff` now ends in an error, so the bytes are here."""
    assert save_compile_one('KEYDOWN \u00ff\nKEYUP \u00ff\n', [])['dsb_hex'] == 'ff020001ff014101ff01420b'
