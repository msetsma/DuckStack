"""Compiler side of the `.dsb` size limit (B38).

The compiler rejects an image only when `len > MAX_BIN_SIZE`
(`dsvm_make_bytecode.compile_to_bin`), so an image of exactly MAX_BIN_SIZE
bytes compiles. The Pro firmware (`load_dsb`) refuses it, so Save keeps the
stricter `len >= MAX_BIN_SIZE` (covered by the
Configurator's own tests). The golden still lists B38: the compiler itself is unchanged.
"""

import hashlib

from compiler.compiler_goldens import COMPILER_FIXTURES, assert_golden
from compiler.compiler_harness import save_compile_one
from dsvm_common import MAX_BIN_SIZE


FILLER_LINES = 296
TAIL_FOR_EXACT_LIMIT = 218
EXPECTED_LIMIT = 60911
GOLDEN_PATH = COMPILER_FIXTURES / 'save_path' / 'b38_exact_size_limit.json'


def _script(tail: int) -> str:
    lines = [f'STRING {index:04d}' + 'x' * 196 for index in range(FILLER_LINES)]
    lines.append('STRING last' + 'y' * tail)
    return '\n'.join(lines) + '\n'


def test_max_bin_size_value() -> None:
    assert MAX_BIN_SIZE == EXPECTED_LIMIT


def test_b38_image_of_exactly_max_bin_size_compiles() -> None:
    outcome = save_compile_one(_script(TAIL_FOR_EXACT_LIMIT), [])
    assert outcome['is_success'] is True
    assert outcome['dsb_size'] == MAX_BIN_SIZE
    digest = hashlib.sha256(bytes.fromhex(str(outcome['dsb_hex']))).hexdigest()
    assert_golden(GOLDEN_PATH, {'dsb_size': outcome['dsb_size'], 'dsb_sha256': digest, 'known_bugs': ['B38']})


def test_one_byte_over_max_bin_size_fails() -> None:
    outcome = save_compile_one(_script(TAIL_FOR_EXACT_LIMIT + 1), [])
    assert outcome == {
        'exception': 'ValueError',
        'message': f'Bin size too large!\nThis: {MAX_BIN_SIZE + 1}, Max: {MAX_BIN_SIZE}',
    }


def test_one_byte_under_max_bin_size_compiles() -> None:
    outcome = save_compile_one(_script(TAIL_FOR_EXACT_LIMIT - 1), [])
    assert outcome['dsb_size'] == MAX_BIN_SIZE - 1
