"""A recursive DEFINE in the user header fails only the scripts that import it.

Since B30 a DEFINE value keeps its whole URL, so `DEFINE github https://github.com/me`
contains its own name and never stops expanding. The import dict is built for every
compile, so `preprocess_import_str_dict` must not raise (the B53 failure class). The
second URL holds the name twice and doubles at every step: the growth limit stops it.
"""

import pytest
from compiler.compiler_harness import check_syntax_compile, header_editor_compile, save_compile_one


BODY = ('FUN open_repo()', 'STRINGLN github', 'END_FUN')
urls = pytest.mark.parametrize('url', ['https://github.com/me', 'https://github.com/github'])


@urls
def test_script_without_the_import_keeps_its_bytes(url: str) -> None:
    header = [f'DEFINE github {url}', *BODY]
    assert save_compile_one('STRING hello\n', header) == save_compile_one('STRING hello\n', [])


@urls
@pytest.mark.parametrize('define_first', [True, False])
def test_script_with_the_import_names_the_header_line(url: str, define_first: bool) -> None:
    define = f'DEFINE github {url}'
    header = [define, *BODY] if define_first else [*BODY, define]
    line = 3 if define_first else 2
    result = check_syntax_compile('STRING a\nUSE_UH\nopen_repo()\n', header)
    assert (result.is_success, result.error_comment) == (False, 'Recursive DEFINE')
    assert (result.error_source_fn, result.error_line_number_starting_from_1) == ('USE_UH', -line)
    assert result.error_line_str == 'STRINGLN github'
    assert header_editor_compile(header).error_line_number_starting_from_1 == line


@urls
def test_script_error_names_its_own_line(url: str) -> None:
    result = check_syntax_compile(f'DEFINE github {url}\nSTRING a\nSTRING github\n', [])
    assert (result.error_comment, result.error_source_fn) == ('Recursive DEFINE', 'main')
    assert result.error_line_number_starting_from_1 == 3
