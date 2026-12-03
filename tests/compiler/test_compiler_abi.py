"""Lock the firmware-facing tables the compiler encodes into every `.dsb`.

These values are shared with the duckyPad firmware (the compiler comes from DuckStack).
A refactor must not change any of them; a deliberate firmware-compat change
regenerates `tests/fixtures/compiler/abi/*.json` and says why.
"""

import dsvm_common
from compiler.compiler_goldens import COMPILER_FIXTURES, assert_golden
from dsvm_preprocessor import get_default_def_dict


GOLDENS_DIR = COMPILER_FIXTURES / 'abi'

DT_VARIABLES = {
    '_DT_BASELINE_MM': 65140,
    '_DT_LATEST_READING_MM': 65144,
    '_DT_SW_POS': 65148,
    '_DT_VBAT_STATE': 65152,
    '_DT_RANGE_STATUS': 65156,
}

MEMORY_CONSTANTS = (
    'DSVM_VERSION',
    'DSVM_FUNC_ARG_MAX_SIZE',
    'MEM_END_ADDR',
    'USER_VAR_START_ADDRESS',
    'USER_VAR_BYTE_WIDTH',
    'USER_VAR_END_ADDRESS_INCLUSIVE',
    'MAX_UDV_COUNT',
    'PGV_START_ADDRESS',
    'PGV_BYTE_WIDTH',
    'PGV_END_ADDRESS_INCLUSIVE',
    'INTERAL_VAR_START_ADDRESS',
    'INTERAL_VAR_BYTE_WIDTH',
    'INTERAL_VAR_END_ADDRESS_INCLUSIVE',
    'OP_DROP_REPLACEMENT_ADDR',
    'STACK_BASE_ADDR',
    'MIN_STACK_SIZE_BYTES',
    'STACK_MOAT_BYTES',
    'MAX_BIN_SIZE',
    'DUMMY_VAR_NAME',
)


def _opcode_table() -> dict[str, dict[str, object]]:
    table: dict[str, dict[str, object]] = {}
    for name, value in sorted(vars(dsvm_common).items()):
        if isinstance(value, dsvm_common.Opcode):
            table[name] = {'name': value.name, 'code': value.code, 'length': value.length, 'virtual': value.is_virtual}
    return table


def _builtin_table() -> dict[str, dict[str, object]]:
    return {
        name: {'opcode': info.opcode.name, 'arg_len': info.arg_len, 'has_return_value': info.has_return_value}
        for name, info in sorted(dsvm_common.ds_builtin_func_lookup.items())
    }


def test_opcode_table() -> None:
    assert_golden(GOLDENS_DIR / 'opcodes.json', _opcode_table())


def test_memory_map_constants() -> None:
    data = {name: getattr(dsvm_common, name) for name in MEMORY_CONSTANTS}
    assert_golden(GOLDENS_DIR / 'memory_map.json', data)


def test_reserved_variable_addresses() -> None:
    shared = {name: addr for name, addr in dsvm_common.reserved_variables_dict.items() if name not in DT_VARIABLES}
    assert_golden(GOLDENS_DIR / 'reserved_variables.json', dict(sorted(shared.items())))


def test_dt_variables_are_all_present_or_all_absent() -> None:
    """Upstream e3054d2: on `master`, left out of `release/2.0` (see CONTRIBUTING.md)."""
    present = {name: addr for name, addr in dsvm_common.reserved_variables_dict.items() if name.startswith('_DT_')}
    assert present in ({}, DT_VARIABLES)


def test_hid_key_names() -> None:
    data = {name: list(code) for name, code in sorted(dsvm_common.ds_hid_keyname_dict.items())}
    assert_golden(GOLDENS_DIR / 'hid_key_names.json', data)


def test_builtin_functions() -> None:
    assert_golden(GOLDENS_DIR / 'builtin_functions.json', _builtin_table())


def test_default_defines() -> None:
    assert_golden(GOLDENS_DIR / 'default_defines.json', dict(sorted(get_default_def_dict().items())))
