"""The peephole pass `dsvm_optimizer.optimize_pass` on hand-built instruction lists.

A store followed by a load of the same slot (`POPI x; PUSHI x` for a global,
`POPR x; PUSHR x` for a local or argument) becomes `DUP; POP x`. Any other pair
must pass through unchanged: two loads in a row (`$a * $a` inside a FUN) need
both values on the stack, and a `DUP` there would push a stale value.
"""

from collections.abc import Sequence

import pytest
from dsvm_common import OP_DUP, OP_POPI, OP_POPR, OP_PUSHI, OP_PUSHR, Opcode, dsvm_instruction
from dsvm_optimizer import optimize_pass


def _optimize(pairs: Sequence[tuple[Opcode, str]]) -> list[tuple[str, object]]:
    """Run the peephole pass and return (opcode name, payload) per output instruction."""
    instructions = [dsvm_instruction(opcode=opcode, payload=payload) for opcode, payload in pairs]
    return [(inst.opcode.name, inst.payload) for inst in optimize_pass(instructions, {})]


@pytest.mark.parametrize(('store', 'load'), [(OP_POPI, OP_PUSHI), (OP_POPR, OP_PUSHR)], ids=['global', 'local'])
def test_store_then_load_of_same_slot_becomes_dup(store: Opcode, load: Opcode) -> None:
    assert _optimize([(store, 'a'), (load, 'a')]) == [(OP_DUP.name, None), (store.name, 'a')]


@pytest.mark.parametrize(
    'pair',
    [
        ((OP_PUSHR, 'a'), (OP_PUSHR, 'a')),
        ((OP_PUSHI, 'a'), (OP_PUSHI, 'a')),
        ((OP_POPR, 'a'), (OP_POPR, 'a')),
        ((OP_POPR, 'a'), (OP_PUSHI, 'a')),
        ((OP_POPI, 'a'), (OP_PUSHR, 'a')),
        ((OP_POPR, 'a'), (OP_PUSHR, 'b')),
    ],
    ids=[
        'load_load_local',
        'load_load_global',
        'store_store_local',
        'local_store_global_load',
        'global_store_local_load',
        'other_slot',
    ],
)
def test_other_pairs_are_unchanged(pair: tuple[tuple[Opcode, str], tuple[Opcode, str]]) -> None:
    assert _optimize(pair) == [(opcode.name, payload) for opcode, payload in pair]
