"""Spaces inside command arguments (B31, fixed).

A line that compiles with one argument per space keeps that reading. Any other line is
grouped into exactly the expected number of expressions, if there is only one way.
"""

import time

import pytest
from compiler.compiler_harness import JsonDict, check_syntax_compile, save_compile_one


DECLARATIONS = 'VAR x = 3\nVAR y = 4\nFUN f(a, b)\nRETURN a + b\nEND_FUN\n'


def _compile(line: str) -> JsonDict:
    return save_compile_one(f'{DECLARATIONS}{line}\n', [])


@pytest.mark.parametrize(
    ('spaced', 'compact'),
    [
        ('DELAY 10 + 5', 'DELAY 10+5'),
        ('DELAY f(5, 5)', 'DELAY f(5,5)'),
        ('DELAY (10 -5)', 'DELAY (10-5)'),
        ('DELAY !x', 'DELAY (not(x))'),
        ('DELAY x && y', 'DELAY (x)and(y)'),
        ('MOUSE_MOVE 1  2', 'MOUSE_MOVE 1 2'),
        ('MOUSE_MOVE 1\t2', 'MOUSE_MOVE 1 2'),
        ('MOUSE_MOVE 10 - 5 3', 'MOUSE_MOVE 10-5 3'),
        ('MOUSE_MOVE 10 + 5 -3', 'MOUSE_MOVE 10+5 -3'),
        ('MOUSE_WHEEL -5 + 3', 'MOUSE_WHEEL -5+3'),
        ('OLED_LINE x (y + 1) x (y + 5)', 'OLED_LINE x (y+1) x (y+5)'),
        ("POKE8 x ' '", 'POKE8 x 32'),
    ],
)
def test_spaced_line_equals_the_compact_one(spaced: str, compact: str) -> None:
    outcome = _compile(spaced)
    assert outcome['is_success'] is True
    assert outcome == _compile(compact)


@pytest.mark.parametrize(
    ('line', 'compact'), [('MOUSE_MOVE 10 -5', 'MOUSE_MOVE 10 (-5)'), ('DELAY f(1 2)', 'DELAY f(1,2)')]
)
def test_one_argument_per_space_wins(line: str, compact: str) -> None:
    assert _compile(line) == _compile(compact)


@pytest.mark.parametrize(
    'line',
    [
        'MOUSE_MOVE 10 -5 3',
        'MOUSE_WHEEL 5 -1',
        'DELAY 100 -50',
        'DELAY x -1',
        'DELAY f(10 -5) 1',
        'MOUSE_MOVE 10 - 5',
        'SWC_FILL x (1 + 2) y (3)',
        'DELAY 10 # 5',
        'DELAY 5 (3)',
        'MOUSE_MOVE 1, 2',
    ],
)
def test_line_without_one_clear_reading_still_fails(line: str) -> None:
    assert _compile(line).get('is_success') is not True


def test_repeated_odd_line_does_not_stall() -> None:
    started = time.perf_counter()
    script = f'{DECLARATIONS}OLED_RECT {"-x " * 32}\nREPEAT 255\n'
    assert check_syntax_compile(script, []).is_success is False
    assert time.perf_counter() - started < 5
