"""Golden-file helpers for the compiler characterization tests.

Set `DUCKYPAD_REGEN_GOLDENS=1` to rewrite the goldens instead of asserting.
Regenerate only when a fix changes output on purpose, then review the diff: every
changed golden must be a deliberate change recorded in FORK_CHANGES.md.
"""

import json
import os
from pathlib import Path


__all__ = ['COMPILER_FIXTURES', 'assert_golden', 'regen_enabled']

COMPILER_FIXTURES = Path(__file__).resolve().parents[1] / 'fixtures' / 'compiler'
REGEN_ENV = 'DUCKYPAD_REGEN_GOLDENS'


def regen_enabled() -> bool:
    """True when goldens should be rewritten instead of checked."""
    return os.environ.get(REGEN_ENV) == '1'


def _encode(data: object) -> bytes:
    text = json.dumps(data, indent=2, sort_keys=True, ensure_ascii=True)
    return (text + '\n').encode('ascii')


def assert_golden(path: Path, data: object) -> None:
    """Compare `data` with the JSON golden at `path`, or rewrite it in regen mode."""
    if regen_enabled():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(_encode(data))
        return
    assert path.is_file(), f'missing golden {path.name}; run with {REGEN_ENV}=1'
    expected = json.loads(path.read_bytes().decode('ascii'))
    assert json.loads(_encode(data).decode('ascii')) == expected
