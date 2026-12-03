"""Guard that the golden corpus keeps exercising every language feature.

Each name must appear in at least one corpus script whose live-check golden
compiled successfully, so a feature cannot silently drop out of the corpus.
"""

import json
import re

import pytest
from compiler.compiler_goldens import COMPILER_FIXTURES
from compiler.compiler_harness import read_script_text
from dsvm_common import ds_builtin_func_lookup, ds_hid_keyname_dict, reserved_variables_dict
from dsvm_preprocessor import get_default_def_dict


SCRIPTS_DIR = COMPILER_FIXTURES / 'scripts'
GOLDENS_DIR = COMPILER_FIXTURES / 'goldens'

STATEMENT_WORDS = (
    'STRING',
    'STRINGLN',
    'OLED_PRINT',
    'OLED_CPRINT',
    'GOTO_PROFILE',
    'KEYDOWN',
    'KEYUP',
    'REM',
    'REM_BLOCK',
    'END_REM',
    'STRING_BLOCK',
    'END_STRING',
    'STRINGLN_BLOCK',
    'END_STRINGLN',
    'DEFINE',
    'VAR',
    'IF',
    'THEN',
    'ELSE',
    'END_IF',
    'WHILE',
    'END_WHILE',
    'LBREAK',
    'CONTINUE',
    'FUN',
    'END_FUN',
    'RETURN',
    'REPEAT',
    'LOOP0',
    'INJECT_MOD',
    'USE_STDLIB',
    'USE_UH',
    'NEXT_PROFILE',
    'PREV_PROFILE',
    'SWCOLOR',
)


def _compiled_corpus_text() -> str:
    texts = []
    for golden in sorted(GOLDENS_DIR.glob('*.json')):
        data = json.loads(golden.read_bytes().decode('ascii'))
        if data['check_syntax']['is_success']:
            texts.append(read_script_text(SCRIPTS_DIR / data['script']))
    return '\n'.join(texts)


def _required_words() -> list[str]:
    words = set(STATEMENT_WORDS)
    words |= set(ds_hid_keyname_dict)
    words |= set(ds_builtin_func_lookup)
    # The _DT_* names are not on every branch; test_compiler_abi.py covers them.
    words |= {name for name in reserved_variables_dict if not name.startswith('_DT_')}
    words |= {name.strip() for name in get_default_def_dict()}
    return sorted(words)


@pytest.fixture(scope='module')
def corpus_text() -> str:
    return _compiled_corpus_text()


@pytest.mark.parametrize('word', _required_words())
def test_word_is_compiled_by_corpus(word: str, corpus_text: str) -> None:
    pattern = r'(?<![A-Za-z0-9_])' + re.escape(word) + r'(?![A-Za-z0-9_])'
    assert re.search(pattern, corpus_text), f'{word} is not used by any successfully compiled corpus script'


def test_elseif_and_comment_forms_are_compiled(corpus_text: str) -> None:
    assert 'ELSE IF ' in corpus_text
    assert '// ' in corpus_text
    assert 'FUNCTION ' in corpus_text
