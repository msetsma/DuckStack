"""Characterization of the GUI compile paths beyond single scripts.

Covers what only shows up in how the GUI drives the compiler:
per-key flags, the per-compile import dict copy (B2, fixed), the phantom release
script (B48), stale error lines (B28), empty headers and the header editor.
Goldens live in tests/fixtures/compiler/save_path/.
"""

import dsvm_preprocessor
import pytest
from compiler.compiler_goldens import COMPILER_FIXTURES, assert_golden
from compiler.compiler_harness import (
    DEFAULT_STDLIB_LINES,
    SAVE_ERROR_MESSAGE,
    KeyFlags,
    check_syntax_compile,
    compile_save_listing,
    describe_result,
    header_editor_compile,
    read_header_lines,
    save_compile_key,
    save_compile_one,
)


GOLDENS_DIR = COMPILER_FIXTURES / 'save_path'
HEADER_LINES = read_header_lines(COMPILER_FIXTURES / 'user_header.txt')
STDLIB_KEY_SCRIPT = 'USE_STDLIB\nMEMSET(0xF100, 0, 4)\n'
STDLIB_RELEASE_SCRIPT = 'USE_STDLIB\nMEMSET(0xF200, 7, 8)\n'
GLOBAL_HEADER = ['VAR g = 1', 'FUN read_g()', '    RETURN g', 'END_FUN']


def test_key_flags_prepend_lines() -> None:
    flag_sets = {
        'none': KeyFlags(),
        'allow_abort': KeyFlags(allow_abort=True),
        'dont_repeat': KeyFlags(dont_repeat=True),
        'both': KeyFlags(allow_abort=True, dont_repeat=True),
    }
    data = {name: save_compile_one('STRING x\n', HEADER_LINES, flags) for name, flags in flag_sets.items()}
    assert_golden(GOLDENS_DIR / 'key_flags.json', data)


def test_flags_shift_error_lines() -> None:
    script = 'STRING ok\nx = 1\n'
    data = {
        'check_syntax': describe_result(check_syntax_compile(script, HEADER_LINES)),
        'save_both_flags': save_compile_one(script, HEADER_LINES, KeyFlags(allow_abort=True, dont_repeat=True)),
    }
    assert_golden(GOLDENS_DIR / 'flags_shift_error_lines.json', data)


def test_save_strips_leading_whitespace_of_first_line_only() -> None:
    script = '  \tSTRING first\n  \tSTRING second\n'
    data = {
        'check_syntax': describe_result(check_syntax_compile(script, HEADER_LINES)),
        'save': save_compile_one(script, HEADER_LINES),
    }
    assert_golden(GOLDENS_DIR / 'leading_whitespace.json', data)


def test_save_strips_only_spaces_and_tabs_from_the_first_line() -> None:
    script = 'XF()\nFUN XF()\nSTRING a\nEND_FUN\n'
    saved = save_compile_one(script, HEADER_LINES)
    assert saved['is_success'] is True
    assert saved == describe_result(check_syntax_compile(script, HEADER_LINES))


def test_null_byte_reports_error_line_zero() -> None:
    result = compile_save_listing('VAR $x = 1\x00', KeyFlags(), {})
    assert result.is_success is False
    assert result.error_comment == 'source code string cannot contain null bytes'
    assert result.error_line_number_starting_from_1 == 0


def test_b2_release_compiles_with_its_own_import_dict() -> None:
    data = {
        'stdlib_memset': save_compile_key(STDLIB_KEY_SCRIPT, STDLIB_KEY_SCRIPT, HEADER_LINES),
        'header_global': save_compile_key('USE_UH\nread_g()\n', 'USE_UH\nread_g()\n', GLOBAL_HEADER),
    }
    assert_golden(GOLDENS_DIR / 'b2_shared_import_dict.json', data)
    for outcome in data.values():
        release = outcome['release']
        assert isinstance(release, dict)
        assert release.get('is_success') is True
        assert release == outcome['press']


@pytest.mark.parametrize(
    ('press', 'release', 'header'),
    [
        (STDLIB_KEY_SCRIPT, STDLIB_RELEASE_SCRIPT, HEADER_LINES),
        ('USE_UH\nread_g()\n', 'USE_UH\nSTRING $g\nread_g()\n', GLOBAL_HEADER),
    ],
    ids=['stdlib', 'user_header'],
)
def test_b2_release_compile_equals_compiling_it_alone(press: str, release: str, header: list[str]) -> None:
    key = save_compile_key(press, release, header)
    assert key['press'] == save_compile_one(press, header)
    alone = save_compile_one(release, header)
    assert alone['is_success'] is True
    assert key['release'] == alone


def test_b28_stale_error_line_after_previous_compile() -> None:
    recursive = 'DEFINE A B\nDEFINE B A\nVAR x = A\n'
    fresh = describe_result(check_syntax_compile(recursive, HEADER_LINES))
    previous = describe_result(check_syntax_compile('STRING a\nSTRING b\nSTRING c\nnope = 1\n', HEADER_LINES))
    stale = describe_result(check_syntax_compile(recursive, HEADER_LINES))
    data = {'fresh_process': fresh, 'previous_compile': previous, 'after_previous_compile': stale}
    assert stale == fresh
    assert_golden(GOLDENS_DIR / 'b28_stale_error_line.json', data)


def test_b28_error_before_preprocessing_ends_reports_line_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    """The generic error path: the line is this compile's own, never the one of the compile before it."""
    previous = check_syntax_compile('STRING a\nSTRING b\nSTRING c\nnope = 1\n', HEADER_LINES)
    assert previous.error_line_number_starting_from_1 == 4

    def broken(*_args: object, **_kwargs: object) -> None:
        raise ValueError('broken preprocessor')

    monkeypatch.setattr(dsvm_preprocessor, 'run_all', broken)
    result = compile_save_listing('STRING a\n', KeyFlags(), {})
    assert result.is_success is False
    assert result.error_comment == 'broken preprocessor'
    assert result.error_line_number_starting_from_1 == 0


def test_empty_and_comment_only_headers() -> None:
    script = 'USE_UH\nSTRING after\n'
    data = {
        'empty_header': describe_result(check_syntax_compile(script, [])),
        'comment_only_header': describe_result(check_syntax_compile(script, ['REM nothing here', '// still nothing'])),
    }
    assert_golden(GOLDENS_DIR / 'header_edge_cases.json', data)


BROKEN_HEADER = ['IF 1']


@pytest.mark.parametrize('broken', ['header', 'stdlib'])
def test_broken_import_does_not_break_other_scripts(broken: str) -> None:
    header = BROKEN_HEADER if broken == 'header' else HEADER_LINES
    stdlib = BROKEN_HEADER if broken == 'stdlib' else DEFAULT_STDLIB_LINES
    assert check_syntax_compile('STRING x\n', header, stdlib).is_success is True
    assert save_compile_one('STRING x\n', header, stdlib_lines=stdlib)['is_success'] is True


@pytest.mark.parametrize(('broken', 'script'), [('header', 'USE_UH\nSTRING x\n'), ('stdlib', 'USE_STDLIB\nSTRING x\n')])
def test_broken_import_is_reported_by_scripts_that_use_it(broken: str, script: str) -> None:
    header = BROKEN_HEADER if broken == 'header' else HEADER_LINES
    stdlib = BROKEN_HEADER if broken == 'stdlib' else DEFAULT_STDLIB_LINES
    live = check_syntax_compile(script, header, stdlib)
    assert live.is_success is False
    assert live.error_line_number_starting_from_1 < 0
    saved = save_compile_one(script, header, stdlib_lines=stdlib)
    assert saved['is_success'] is False
    assert saved['gui_message'] == SAVE_ERROR_MESSAGE


def test_header_editor_compile() -> None:
    data = {
        'fixture_header': describe_result(header_editor_compile(HEADER_LINES)),
        'global_header': describe_result(header_editor_compile(GLOBAL_HEADER)),
        'header_using_stdlib': describe_result(header_editor_compile(['USE_STDLIB'])),
    }
    assert_golden(GOLDENS_DIR / 'header_editor.json', data)
