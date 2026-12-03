"""Save compiles every key back to back in one process, with no state reset.

`compile_all_scripts` loops over all keys, so state left by one key must not
change the next key's `.dsb`. This compiles the whole corpus in sorted order
(and reversed) in one process and checks each Save result against the
per-script golden.
"""

import json
from collections.abc import Sequence

from compiler.compiler_goldens import COMPILER_FIXTURES
from compiler.compiler_harness import read_header_lines, read_script_text, save_compile_one


SCRIPTS_DIR = COMPILER_FIXTURES / 'scripts'
GOLDENS_DIR = COMPILER_FIXTURES / 'goldens'
HEADER_LINES = read_header_lines(COMPILER_FIXTURES / 'user_header.txt')
SCRIPT_NAMES = tuple(sorted(p.stem for p in SCRIPTS_DIR.glob('*.txt')))


def _mismatches(names: Sequence[str]) -> list[str]:
    bad = []
    for name in names:
        golden = json.loads((GOLDENS_DIR / f'{name}.json').read_bytes().decode('ascii'))
        outcome = save_compile_one(read_script_text(SCRIPTS_DIR / f'{name}.txt'), HEADER_LINES)
        if json.loads(json.dumps(outcome)) != golden['save']:
            bad.append(name)
    return bad


def test_save_sequence_matches_fresh_goldens() -> None:
    assert _mismatches(SCRIPT_NAMES) == []


def test_reversed_save_sequence_matches_fresh_goldens() -> None:
    assert _mismatches(tuple(reversed(SCRIPT_NAMES))) == []
