"""Characterization goldens for every script in tests/fixtures/compiler/scripts.

Each script is compiled twice, through the two Configurator paths:

- `check_syntax`: the live check (raw text, `make_dsb_no_exception`);
- `save`: the Save path (`lstrip`, `make_final_script`, `make_dsb_with_exception`).

Both use `tests/fixtures/compiler/user_header.txt` as USE_UH and the built-in
fallback stdlib as USE_STDLIB. The golden records the exact `.dsb` bytes as hex,
or the error comment, line and line text. Goldens lock CURRENT behaviour,
including the known bugs listed in KNOWN_BUGS; fixing one of those bugs must
update its golden deliberately and be recorded in FORK_CHANGES.md.
"""

import pytest
from compiler.compiler_goldens import COMPILER_FIXTURES, assert_golden
from compiler.compiler_harness import (
    check_syntax_compile,
    describe_result,
    read_header_lines,
    read_script_text,
    save_compile_one,
)


SCRIPTS_DIR = COMPILER_FIXTURES / 'scripts'
GOLDENS_DIR = COMPILER_FIXTURES / 'goldens'
HEADER_PATH = COMPILER_FIXTURES / 'user_header.txt'
SCRIPT_NAMES = sorted(p.stem for p in SCRIPTS_DIR.glob('*.txt'))

KNOWN_BUGS: dict[str, list[str]] = {}


def test_corpus_is_large_enough() -> None:
    assert len(SCRIPT_NAMES) >= 60


def test_every_golden_has_a_script() -> None:
    goldens = sorted(p.stem for p in GOLDENS_DIR.glob('*.json'))
    assert goldens == SCRIPT_NAMES


def test_known_bug_names_exist() -> None:
    named = {name for name, bugs in KNOWN_BUGS.items() if bugs}
    assert named <= set(SCRIPT_NAMES)


@pytest.mark.parametrize('name', SCRIPT_NAMES)
def test_script_golden(name: str) -> None:
    script = read_script_text(SCRIPTS_DIR / f'{name}.txt')
    header = read_header_lines(HEADER_PATH)
    data = {
        'script': f'{name}.txt',
        'known_bugs': KNOWN_BUGS.get(name, []),
        'check_syntax': describe_result(check_syntax_compile(script, header)),
        'save': save_compile_one(script, header),
    }
    assert_golden(GOLDENS_DIR / f'{name}.json', data)
