"""Constant `%` folding (B7, fixed in step 2).

`dsvm_optimizer.c_style_mod` folds `a % b` with integers and truncates
toward zero like C's `%` on the VM's signed 32-bit values: the result takes the
sign of the dividend. Python's own `%` floors instead (`-7 % 3 == 2`), so these
tests pin the C-style result.

The VM cannot be run here, so the non-folded path is checked by its bytecode:
the same expression through a variable compiles to `MOD` (opcode 42), which the
firmware evaluates at runtime. A negative constant only reaches the folder
through an earlier fold (`0 - 7`); a literal `-7` is `PUSH 7; USUB` and is not folded.
"""

import pytest
from compiler.compiler_harness import save_compile_one
from dsvm_common import OP_ADD, OP_MOD


CASES: tuple[tuple[int, int, int], ...] = ((7, 3, 1), (8, 4, 0), (2, 5, 2), (-7, 3, -1), (7, -3, 1), (-7, -3, -1))
MOD_HEX = f'{OP_MOD.code:02x}'


def _expr(value: int) -> str:
    """A duckyScript expression for `value` that the optimizer folds to a constant."""
    return f'(0 - {-value})' if value < 0 else str(value)


def _dsb_hex(script: str) -> str:
    outcome = save_compile_one(script, [])
    assert outcome.get('is_success') is True, outcome
    dsb_hex = outcome['dsb_hex']
    assert isinstance(dsb_hex, str)
    return dsb_hex


def _c_mod(a: int, b: int) -> int:
    """C99 `%`: truncated division, remainder has the dividend's sign."""
    quotient = abs(a) // abs(b)
    if (a < 0) != (b < 0):
        quotient = -quotient
    return a - b * quotient


@pytest.mark.parametrize(('a', 'b', 'expected'), CASES)
def test_expected_values_are_c_style(a: int, b: int, expected: int) -> None:
    assert _c_mod(a, b) == expected


@pytest.mark.parametrize(('a', 'b', 'expected'), CASES)
def test_constant_modulo_folds_to_c_style_value(a: int, b: int, expected: int) -> None:
    folded = _dsb_hex(f'VAR x = {_expr(a)} % {_expr(b)}\n')
    literal = _dsb_hex(f'VAR x = {_expr(expected)}\n')
    assert folded == literal
    assert MOD_HEX not in folded


def test_runtime_modulo_path_uses_mod_opcode() -> None:
    """`a % 3` through a variable is never folded: it compiles like `a + 3` with MOD in ADD's place.

    The operands do not matter (only a constant left side folds), so one case is enough.
    """
    runtime = bytes.fromhex(_dsb_hex('VAR a = 7\nVAR x = a % 3\n'))
    added = bytes.fromhex(_dsb_hex('VAR a = 7\nVAR x = a + 3\n'))
    diffs = [(r, s) for r, s in zip(runtime, added, strict=True) if r != s]
    assert diffs == [(OP_MOD.code, OP_ADD.code)]


def test_constant_modulo_by_zero_is_left_to_runtime() -> None:
    assert MOD_HEX in _dsb_hex('VAR x = 7 % 0\n')
