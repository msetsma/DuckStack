"""Compile scripts the way the duckyPad Configurator does, without the Configurator.

The Configurator (`msetsma/duckyPad-Configurator`) is the consumer of this package. It has
three call sequences, and these helpers repeat them with the compiler's public entry points:

- `check_syntax_compile`: the live syntax check. Raw `script.split('\\n')`, `make_dsb_no_exception`.
- `save_compile_one` / `save_compile_key`: Save. Spaces and tabs are stripped before the first
  line, the key's flag lines go in front as line 0 (`save_line_objs`), and the goldens record
  the outcome of the raising `make_dsb_with_exception`.
- `header_editor_compile`: the user-header editor. No imports, unused functions are kept.

The import dict is `{'USE_UH': header lines, 'USE_STDLIB': stdlib lines}`, preprocessed once.
The stdlib is the fixture `default_stdlib.txt`, the Configurator's built-in fallback.
"""

import copy
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import dsvm_make_bytecode
import dsvm_preprocessor
from compiler.compiler_goldens import COMPILER_FIXTURES
from dsvm_common import compile_result, ds_line, make_list_of_ds_line_obj_from_str_listing


__all__ = [
    'DEFAULT_STDLIB_LINES',
    'STDLIB_SOURCE',
    'USER_HEADER_SOURCE',
    'KeyFlags',
    'build_import_dict',
    'check_syntax_compile',
    'compile_save_listing',
    'describe_exception',
    'describe_result',
    'header_editor_compile',
    'read_header_lines',
    'read_script_text',
    'save_compile_key',
    'save_compile_one',
    'save_line_objs',
]

USER_HEADER_SOURCE = 'USE_UH'
STDLIB_SOURCE = 'USE_STDLIB'
SAVE_ERROR_MESSAGE = 'Compile failed'
_OBJECT_ADDRESS = re.compile(r' at 0x[0-9A-Fa-f]+')
# Python < 3.14 prints '<ast.IfExp object at 0x..>', 3.14 prints 'IfExp(test=...)'.
_AST_NODE_MESSAGE = re.compile(r'^(Unknown AST Node|Unsupported leaf node): (?:<ast\.)?(\w+).*$', re.DOTALL)

COMPILER_ERRORS = (
    ValueError,
    NameError,
    TypeError,
    KeyError,
    IndexError,
    AttributeError,
    RecursionError,
    OverflowError,
    ZeroDivisionError,
)

JsonValue = str | int | bool | None | list['JsonValue'] | dict[str, 'JsonValue']
JsonDict = dict[str, JsonValue]


@dataclass(frozen=True)
class KeyFlags:
    """The two per-key flags `make_final_script` reads (config.txt `ab`/`dr`)."""

    allow_abort: bool = False
    dont_repeat: bool = False


NO_FLAGS = KeyFlags()


def read_script_text(path: Path) -> str:
    """Read a script as the Configurator does (UTF-8, universal newlines)."""
    raw = path.read_bytes().decode('utf-8')
    return raw.replace('\r\n', '\n').replace('\r', '\n')


def read_header_lines(path: Path) -> list[str]:
    """Read a header file as the Configurator does (one entry per file line)."""
    lines = read_script_text(path).split('\n')
    if lines and lines[-1] == '':
        lines = lines[:-1]
    return lines


DEFAULT_STDLIB_LINES: tuple[str, ...] = tuple(read_header_lines(COMPILER_FIXTURES / 'default_stdlib.txt'))


def build_import_dict(
    header_lines: Sequence[str], stdlib_lines: Sequence[str] = DEFAULT_STDLIB_LINES
) -> dict[str, list[object]]:
    """Preprocess the user header and the stdlib for `USE_UH` / `USE_STDLIB`."""
    sources = {USER_HEADER_SOURCE: list(header_lines), STDLIB_SOURCE: list(stdlib_lines)}
    return dict(dsvm_preprocessor.preprocess_import_str_dict(sources))


def save_line_objs(script: str, flags: KeyFlags) -> list[ds_line]:
    """The lines Save compiles: the flag lines as line 0, then the script counted from 1.

    The compiler numbers the lines it makes itself 0 too, so every line number it
    reports, also one inside a message (B161), is a line of the user's script.
    """
    flag_lines = [
        ds_line(line, 0, orig_content='')
        for line, is_set in (('$_ALLOW_ABORT = 1', flags.allow_abort), ('$_DONT_REPEAT = 1', flags.dont_repeat))
        if is_set
    ]
    return [*flag_lines, *make_list_of_ds_line_obj_from_str_listing(script.lstrip(' \t').split('\n'))]


def compile_save_listing(script: str, flags: KeyFlags, import_dict: Mapping[str, list[object]]) -> compile_result:
    """Compile one script like Save; a compiler exception comes back as a failed result."""
    fresh_imports = copy.deepcopy(dict(import_dict))
    return dsvm_make_bytecode.make_dsb_no_exception(
        save_line_objs(script, flags), import_name_to_line_obj_dict=fresh_imports
    )


def check_syntax_compile(
    script: str, header_lines: Sequence[str], stdlib_lines: Sequence[str] = DEFAULT_STDLIB_LINES
) -> compile_result:
    """Compile one script like the live syntax check."""
    line_objs = make_list_of_ds_line_obj_from_str_listing(script.split('\n'))
    import_dict = build_import_dict(header_lines, stdlib_lines)
    return dsvm_make_bytecode.make_dsb_no_exception(line_objs, import_name_to_line_obj_dict=import_dict)


def _save_compile_with_dict(script: str, flags: KeyFlags, import_dict: Mapping[str, list[object]]) -> JsonDict:
    line_objs = save_line_objs(script, flags)
    try:
        result = dsvm_make_bytecode.make_dsb_with_exception(line_objs, import_name_to_line_obj_dict=dict(import_dict))
    except COMPILER_ERRORS as exc:
        return describe_exception(exc)
    described = describe_result(result)
    if not result.is_success:
        described['gui_message'] = SAVE_ERROR_MESSAGE
        return described
    production = compile_save_listing(script, flags, import_dict)
    assert production.is_success, production.error_comment
    assert production.bin_array == result.bin_array
    return described


def save_compile_one(
    script: str,
    header_lines: Sequence[str],
    flags: KeyFlags = NO_FLAGS,
    stdlib_lines: Sequence[str] = DEFAULT_STDLIB_LINES,
) -> JsonDict:
    """Compile one on-press script like Save (fresh import dict)."""
    import_dict = build_import_dict(header_lines, stdlib_lines)
    return _save_compile_with_dict(script, flags, import_dict)


def save_compile_key(press: str, release: str, header_lines: Sequence[str], flags: KeyFlags = NO_FLAGS) -> JsonDict:
    """Compile a key's press and release scripts from one import dict, copied per compile (B2)."""
    import_dict = build_import_dict(header_lines)
    press_outcome = _save_compile_with_dict(press, flags, import_dict)
    outcome: JsonDict = {'press': press_outcome, 'release': None}
    if press_outcome.get('is_success') is not True:
        return outcome
    if release.strip():
        outcome['release'] = _save_compile_with_dict(release, flags, import_dict)
    return outcome


def header_editor_compile(header_lines: Sequence[str]) -> compile_result:
    """Compile the user header like the header editor (no imports, keep functions)."""
    line_objs = make_list_of_ds_line_obj_from_str_listing(list(header_lines), source_fn=USER_HEADER_SOURCE)
    return dsvm_make_bytecode.make_dsb_no_exception(line_objs, remove_unused_func=False)


def _normalize(text: str) -> str:
    text = _AST_NODE_MESSAGE.sub(r'\1: <ast.\2>', text)
    return _OBJECT_ADDRESS.sub(' at 0x?', text)


def _json_text(value: object) -> str | None:
    if value is None:
        return None
    return _normalize(value if isinstance(value, str) else repr(value))


def describe_result(result: compile_result) -> JsonDict:
    """Turn a `compile_result` into deterministic JSON-ready data."""
    if result.is_success:
        return {'is_success': True, 'dsb_size': len(result.bin_array), 'dsb_hex': bytes(result.bin_array).hex()}
    line = result.error_line_number_starting_from_1
    return {
        'is_success': False,
        'error_comment': _json_text(result.error_comment),
        'error_line': line if isinstance(line, int) or line is None else repr(line),
        'error_line_str': _json_text(result.error_line_str),
    }


def describe_exception(exc: BaseException) -> JsonDict:
    """Describe an exception the GUI would show as `str(e)`."""
    return {'exception': type(exc).__name__, 'message': _normalize(str(exc))}
