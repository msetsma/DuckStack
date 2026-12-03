"""Compiler purity (refactor step 3).

The compile state lives in each call (no module globals, B28), the compiler
copies the import dict it is given (B2 moved into the compiler), and a compile
writes nothing to stdout unless asked (`should_print`, B46). Bytecode output is
locked by the corpus goldens; these tests cover what the goldens cannot see.
"""

import copy

import dsvm_make_bytecode
import pytest
from compiler.compiler_goldens import COMPILER_FIXTURES
from compiler.compiler_harness import build_import_dict, read_header_lines
from dsvm_common import ds_line, make_list_of_ds_line_obj_from_str_listing


HEADER_LINES = read_header_lines(COMPILER_FIXTURES / 'user_header.txt')
OK_SCRIPT = 'VAR x = 1\nIF x == 1\n    STRING one\nEND_IF\nWHILE x < 3\n    x = x + 1\nEND_WHILE\n'
BAD_SCRIPT = 'STRING a\nnope = 1\n'


def _lines(script: str) -> list[object]:
    return make_list_of_ds_line_obj_from_str_listing(script.split('\n'))


def _fields(line: object) -> tuple[object, ...]:
    assert isinstance(line, ds_line)
    return (line.content, line.orig_lnum_sf1, line.indent_level)


def _snapshot(import_dict: dict[str, list[object]]) -> dict[str, list[tuple[object, ...]]]:
    return {key: [_fields(line) for line in lines] for key, lines in import_dict.items()}


def test_module_keeps_no_compile_state() -> None:
    assert not hasattr(dsvm_make_bytecode, 'global_context_dict')
    assert not hasattr(dsvm_make_bytecode, 'print_asm')


@pytest.mark.parametrize('script', [OK_SCRIPT, BAD_SCRIPT])
def test_compile_writes_nothing_to_stdout(script: str, capsys: pytest.CaptureFixture[str]) -> None:
    dsvm_make_bytecode.make_dsb_no_exception(
        _lines(script), import_name_to_line_obj_dict=build_import_dict(HEADER_LINES)
    )
    captured = capsys.readouterr()
    assert captured.out == ''


def test_compile_leaves_the_import_dict_unchanged() -> None:
    import_dict = build_import_dict(HEADER_LINES)
    before = _snapshot(import_dict)
    script = 'USE_UH\nUSE_STDLIB\nSTRING hi\n'
    first = dsvm_make_bytecode.make_dsb_with_exception(_lines(script), import_name_to_line_obj_dict=import_dict)
    assert _snapshot(import_dict) == before
    second = dsvm_make_bytecode.make_dsb_with_exception(_lines(script), import_name_to_line_obj_dict=import_dict)
    assert second.bin_array == first.bin_array


def test_same_dict_twice_equals_fresh_copies() -> None:
    """A script that splices the header in (USE_UH) must not change the dict for the next compile."""
    import_dict = build_import_dict(['VAR g = 1'])
    script = 'USE_UH\ng = g + 1\nSTRING done\n'
    shared = [
        dsvm_make_bytecode.make_dsb_no_exception(_lines(script), import_name_to_line_obj_dict=import_dict)
        for _ in range(2)
    ]
    fresh = dsvm_make_bytecode.make_dsb_no_exception(
        _lines(script), import_name_to_line_obj_dict=copy.deepcopy(build_import_dict(['VAR g = 1']))
    )
    assert fresh.is_success
    assert [r.bin_array for r in shared] == [fresh.bin_array, fresh.bin_array]


_ALIGNED_HEADER = [
    'REM a',
    'REM b',
    'FUN hf(n)',
    '    WHILE n > 1',
    '        n = n - 1',
    '    END_WHILE',
    '    RETURN n',
    'END_FUN',
]
_ALIGNED_SCRIPT = 'USE_UH\nUSE_STDLIB\nVAR a = 5\nWAITKEY(3)\na = hf(a)\n'


def test_header_and_stdlib_blocks_on_the_same_line_get_their_own_labels() -> None:
    """Moving the header block off the stdlib's line number changes no byte."""
    shifted_header = ['REM shift', *_ALIGNED_HEADER]
    aligned, shifted = (
        dsvm_make_bytecode.make_dsb_with_exception(
            _lines(_ALIGNED_SCRIPT), import_name_to_line_obj_dict=build_import_dict(header)
        )
        for header in (_ALIGNED_HEADER, shifted_header)
    )
    assert aligned.bin_array == shifted.bin_array
