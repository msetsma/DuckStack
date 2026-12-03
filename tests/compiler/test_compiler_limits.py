"""Compiler size limits at their exact boundary, and the order of function locals.

- Global variables: `MAX_UDV_COUNT` (256) compile, one more fails.
- Locals in one FUN: 255 compile (ALLOC takes an 8-bit count), 256 fail.
- FUN parameters: `DSVM_FUNC_ARG_MAX_SIZE` (255) compile, 256 fail.
- `group_vars` sorts each function's locals, so slot offsets (and the `.dsb`
  bytes) do not depend on set iteration order, which varies with the hash seed.
"""

import pytest
from compiler.compiler_harness import save_compile_one
from dsvm_common import DSVM_FUNC_ARG_MAX_SIZE, MAX_UDV_COUNT, SymType, var_info
from dsvm_make_bytecode import group_vars


LOCALS_MAX = 255


def _globals_script(count: int) -> str:
    return ''.join(f'VAR $g{i} = {i}\n' for i in range(count))


def _locals_script(count: int) -> str:
    body = ''.join(f'VAR $l{i} = {i}\n' for i in range(count))
    return f'FUN f()\n{body}END_FUN\nf()\n'


def _args_script(count: int) -> str:
    params = ', '.join(f'a{i}' for i in range(count))
    values = ', '.join('0' for _ in range(count))
    return f'FUN f({params})\nRETURN 0\nEND_FUN\nf({values})\n'


@pytest.mark.parametrize(
    ('script', 'message'),
    [
        (_globals_script(MAX_UDV_COUNT + 1), 'Too many user-declared global variables'),
        (_locals_script(LOCALS_MAX + 1), 'Too many local variables in function "f()"'),
        (_args_script(DSVM_FUNC_ARG_MAX_SIZE + 1), 'Too many args'),
    ],
    ids=['globals', 'locals', 'args'],
)
def test_one_over_the_limit_fails(script: str, message: str) -> None:
    assert save_compile_one(script, []) == {'exception': 'ValueError', 'message': message}


@pytest.mark.parametrize(
    'script',
    [_globals_script(MAX_UDV_COUNT), _locals_script(LOCALS_MAX), _args_script(DSVM_FUNC_ARG_MAX_SIZE)],
    ids=['globals', 'locals', 'args'],
)
def test_exactly_the_limit_compiles(script: str) -> None:
    assert save_compile_one(script, []).get('is_success') is True


@pytest.mark.parametrize('names', [('z', 'b', 'm'), ('b', 'm', 'z'), ('m', 'z', 'b')])
def test_group_vars_sorts_locals(names: tuple[str, ...]) -> None:
    context = {
        'var_info_set': [var_info(name, SymType.FUNC_LOCAL_VAR, 'f') for name in names],
        'func_args_dict': {'f': ['p']},
    }
    assert group_vars(context) == {'f': {'args': ['p'], 'locals': ['b', 'm', 'z']}}
