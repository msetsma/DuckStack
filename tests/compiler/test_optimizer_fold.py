"""Constant folding in `dsvm_optimizer.optimize_ast` on single Python expressions.

The compiler turns duckyScript into Python source, so `&&`/`||` reach the
optimizer as `and`/`or`. Locks: an all-constant `and`/`or` folds to 0 or 1 (never
a raw operand), the operands of a comparison or boolean are folded first, and
only int constants fold: a one-char string such as `'a'` (pushed as its code by
the bytecode emitter) is left for the device.
"""

import ast

import pytest
from dsvm_optimizer import optimize_ast


def _value_after_fold(expression: str) -> ast.expr:
    """Optimize `x = <expression>` and return the node assigned to x."""
    tree = optimize_ast(ast.parse(f'x = {expression}'), remove_unused_func=False)
    statement = tree.body[0]
    assert isinstance(statement, ast.Assign)
    return statement.value


@pytest.mark.parametrize(
    ('expression', 'expected'),
    [
        ('0 or 0', 0),
        ('1 or 0', 1),
        ('0 or 5', 1),
        ('1 and 1', 1),
        ('1 and 0', 0),
        ('3 and 5', 1),
        ('(1 + 2) == 3', 1),
        ('(1 == 1) and (2 > 1)', 1),
        ('(2 - 2) or (1 < 0)', 0),
    ],
)
def test_constant_expression_folds(expression: str, expected: int) -> None:
    folded = _value_after_fold(expression)
    assert isinstance(folded, ast.Constant)
    assert folded.value == expected


@pytest.mark.parametrize(
    ('expression', 'node_type'),
    [("'a' + 1", ast.BinOp), ("1 + 'a'", ast.BinOp), ("'a' == 97", ast.Compare), ("97 == 'a'", ast.Compare)],
)
def test_char_constant_is_not_folded(expression: str, node_type: type[ast.expr]) -> None:
    assert isinstance(_value_after_fold(expression), node_type)
