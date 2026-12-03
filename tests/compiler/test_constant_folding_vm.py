"""Constant folding equals the VM (B24, fixed).

`_vm` is a transcription of the `binop_*` functions of the firmware's `ds_vm.c`
(duckyPad 46dffb33, duckyPad-Pro a2d6c4ea; DuckStack's `ds_c_vm/main.c` has the same)
on 32-bit operands. Where the VM stops with an error (x / 0) or C leaves the result
to the CPU (a shift outside 0..31, INT32_MIN / -1) there is nothing to fold, and the
opcode must stay for the device. The folded and the unfolded bytecode were also run
against each other in that C VM when the fix was made (msetsma/DuckStack#5).
"""

import ast
import itertools
import time

import pytest
from compiler.compiler_harness import save_compile_one
from dsvm_optimizer import optimize_ast


MASK = 0xFFFFFFFF
INT32_MIN = -0x80000000
WORD_BITS = 32
VALUES = (0, 1, 2, 3, 7, 31, 32, 33, 255, 65535, 65536, 46341, 0x7FFFFFFF, 0x80000000, 0x80000001, MASK)
# Literals wider than 32 bits: the VM holds only their low 32 bits.
WIDE_VALUES = (1 << 32, (1 << 32) + 1, (1 << 53) + 1, 10**30)
OPERATORS = ('+', '-', '*', '/', '%', '**', '<<', '>>', '|', '&', '^', '<', '<=', '>', '>=', '==', '!=', 'and', 'or')


def _signed(value: int) -> int:
    value &= MASK
    return value - (1 << WORD_BITS) if value > MASK // 2 else value


def _divide(a: int, b: int) -> tuple[int, int] | None:
    """C quotient and remainder (truncated), None where the VM has none."""
    if b == 0 or (a, b) == (INT32_MIN, -1):
        return None
    quotient = abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)
    return quotient, a - b * quotient


def _arithmetic(operator: str, a: int, b: int) -> int | None:
    if operator in ('/', '%'):
        result = _divide(a, b)
        return None if result is None else result[operator == '%']
    if operator in ('<<', '>>'):
        if not 0 <= b < WORD_BITS:
            return None
        return a * 2**b if operator == '<<' else a // 2**b
    if operator == '**':
        return 0 if b < 0 else pow(a, b, 1 << WORD_BITS)
    return {'+': a + b, '-': a - b, '*': a * b, '|': a | b, '&': a & b, '^': a ^ b}[operator]


def _vm(operator: str, a: int, b: int) -> int | None:
    """The 32-bit pattern the VM pushes for `a operator b`, None if it is not defined."""
    a, b = _signed(a), _signed(b)
    tests = {'<': a < b, '<=': a <= b, '>': a > b, '>=': a >= b, '==': a == b, '!=': a != b}
    tests |= {'and': a != 0 and b != 0, 'or': a != 0 or b != 0}
    if operator in tests:
        return int(tests[operator])
    result = _arithmetic(operator, a, b)
    return None if result is None else result & MASK


def _fold(expression: str) -> int | None:
    """The 32-bit pattern the optimizer folds to, None if it leaves the operation."""
    statement = optimize_ast(ast.parse(f'x = {expression}'), remove_unused_func=False).body[0]
    assert isinstance(statement, ast.Assign)
    if not isinstance(statement.value, ast.Constant):
        return None
    assert isinstance(statement.value.value, int)
    return statement.value.value & MASK


@pytest.mark.parametrize('operator', OPERATORS)
def test_fold_equals_the_vm(operator: str) -> None:
    pairs = list(itertools.product(VALUES + WIDE_VALUES, repeat=2))
    expected = {pair: _vm(operator, *pair) for pair in pairs}
    assert {(a, b): _fold(f'{a} {operator} {b}') for a, b in pairs} == expected


def test_nested_folds_wrap_at_every_step() -> None:
    assert _fold('(65536 * 65536) == 0') == 1
    assert _fold('(2147483647 + 1) < 0') == 1
    assert _fold('(0xFFFFFFFF + 1) or 0') == 0
    assert _fold('(0 - 7) / 2') == -3 & MASK


def test_nul_character_is_false_like_its_code() -> None:
    assert _fold(r"'\0' or 0") == 0
    assert _fold("'a' and 1") == 1


def test_huge_power_does_not_stall() -> None:
    started = time.perf_counter()
    assert _fold('3 ** 2000000000') == pow(3, 2000000000, 1 << WORD_BITS)
    assert _fold('9 ** 9 ** 9 ** 9') is not None
    assert time.perf_counter() - started < 1


def test_undefined_operation_stays_for_the_device() -> None:
    """`1 << 40` folded to 0; a negative count built by a fold failed the compile."""
    assert save_compile_one('VAR x = 1 << 40\n', [])['dsb_hex'] == 'ff020013280d2c0400f00b'
    assert save_compile_one('VAR x = 1 << (0 - 1)\n', [])['dsb_hex'] == 'ff020012ffffffff0d2c0400f00b'
