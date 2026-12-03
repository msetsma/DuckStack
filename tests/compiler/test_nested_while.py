"""Nested WHILE jump targets (B1, fixed in step 2).

Each WHILE stores its start/end labels in the compile context for the
`CONTINUE` / `LBREAK` it contains. Before the fix an inner loop overwrote them
and never restored them, so a `CONTINUE` or `LBREAK` in the outer loop placed
after an inner loop jumped to the inner loop's labels.

The VM cannot be run here, so the tests read the resolved assembly that
`compile_to_bin` turns into bytes: every `CONTINUE` must `JMP` to the address
of its own loop's `While_start@<n>` NOP, and every `LBREAK` to its own loop's
`While_end@<n>` NOP. Labels are numbered per compile (step 3), so a loop is
named by the text of its WHILE line: its start NOP is the instruction right
before the first one compiled from that line, and its end is the target of the
loop's `BRZ`.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import dsvm_make_bytecode
import pytest
from compiler.compiler_harness import save_compile_one


@dataclass(frozen=True)
class Inst:
    addr: int
    name: str
    label: str | None
    payload: object
    comment: str


def _compile_assembly(script: str, monkeypatch: pytest.MonkeyPatch) -> list[Inst]:
    """Compile on the Save path and return the root assembly after address resolution."""
    captured: list[Inst] = []
    real_compile_to_bin = dsvm_make_bytecode.compile_to_bin

    def spy(rdict: dict) -> list[int]:
        out = real_compile_to_bin(rdict)
        if captured:
            return out
        captured.extend(
            Inst(i.addr, i.opcode.name, i.label, i.payload, (i.comment or '').strip())
            for i in rdict['root_assembly_list']
        )
        return out

    monkeypatch.setattr(dsvm_make_bytecode, 'compile_to_bin', spy)
    outcome = save_compile_one(script, [])
    assert outcome.get('is_success') is True, outcome
    return captured


def _loop_start(insts: Sequence[Inst], while_line: str) -> int:
    first = next(n for n, i in enumerate(insts) if i.comment == while_line)
    start = insts[first - 1]
    assert (start.label or '').startswith('While_start@'), start
    return start.addr


def _loop_end(insts: Sequence[Inst], while_line: str) -> int:
    targets = [i.payload for i in insts if i.name == 'BRZ' and i.comment == while_line]
    assert len(targets) == 1, (while_line, targets)
    end = next(i for i in insts if i.addr == targets[0])
    assert (end.label or '').startswith('While_end@'), end
    return end.addr


def _jumps(insts: Sequence[Inst], comment: str) -> list[object]:
    return [i.payload for i in insts if i.name == 'JMP' and i.comment == comment]


def _check(script: str, monkeypatch: pytest.MonkeyPatch, comment: str, loops: Sequence[str]) -> None:
    insts = _compile_assembly(script, monkeypatch)
    target = _loop_start if comment == 'CONTINUE' else _loop_end
    assert _jumps(insts, comment) == [target(insts, loop) for loop in loops]


OUTER_CONTINUE = """VAR a = 0
WHILE a < 3
    VAR b = 0
    WHILE b < 2
        b = b + 1
    END_WHILE
    a = a + 1
    CONTINUE
END_WHILE
"""

OUTER_LBREAK = """VAR a = 0
VAR b = 0
WHILE a < 3
    WHILE b < 2
        b = b + 1
    END_WHILE
    LBREAK
END_WHILE
STRING done
"""

THREE_LEVELS = """VAR a = 0
VAR b = 0
VAR c = 0
WHILE a < 3
    a = a + 1
    WHILE b < 3
        b = b + 1
        WHILE c < 3
            c = c + 1
            IF c == 2 THEN
                CONTINUE
            END_IF
            LBREAK
        END_WHILE
        IF b == 2 THEN
            CONTINUE
        END_IF
        LBREAK
    END_WHILE
    IF a == 2 THEN
        CONTINUE
    END_IF
    LBREAK
END_WHILE
STRING done
"""

SIBLINGS = """VAR a = 0
VAR b = 0
WHILE a < 3
    a = a + 1
    WHILE b < 2
        b = b + 1
    END_WHILE
    IF a == 1 THEN
        CONTINUE
    END_IF
    WHILE b < 4
        b = b + 1
        LBREAK
    END_WHILE
    LBREAK
END_WHILE
"""


def test_outer_continue_after_inner_loop_targets_outer_start(monkeypatch: pytest.MonkeyPatch) -> None:
    _check(OUTER_CONTINUE, monkeypatch, 'CONTINUE', ['WHILE a < 3'])


def test_outer_lbreak_after_inner_loop_targets_outer_end(monkeypatch: pytest.MonkeyPatch) -> None:
    _check(OUTER_LBREAK, monkeypatch, 'LBREAK', ['WHILE a < 3'])


def test_three_levels_continue_targets_own_loop(monkeypatch: pytest.MonkeyPatch) -> None:
    _check(THREE_LEVELS, monkeypatch, 'CONTINUE', ['WHILE c < 3', 'WHILE b < 3', 'WHILE a < 3'])


def test_three_levels_lbreak_targets_own_loop(monkeypatch: pytest.MonkeyPatch) -> None:
    _check(THREE_LEVELS, monkeypatch, 'LBREAK', ['WHILE c < 3', 'WHILE b < 3', 'WHILE a < 3'])


def test_sibling_inner_loops_continue_targets_outer(monkeypatch: pytest.MonkeyPatch) -> None:
    _check(SIBLINGS, monkeypatch, 'CONTINUE', ['WHILE a < 3'])


def test_sibling_inner_loops_lbreak_targets_own_loop(monkeypatch: pytest.MonkeyPatch) -> None:
    _check(SIBLINGS, monkeypatch, 'LBREAK', ['WHILE b < 4', 'WHILE a < 3'])
