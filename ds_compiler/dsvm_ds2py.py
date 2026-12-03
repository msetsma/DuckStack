import sys
from dsvm_common import *
from dsvm_common import ds_builtin_func_lookup, ds_line, get_ds_line_obj_from_py_lnumsf1, get_else_if_rest, kw_THEN
import dsvm_preprocessor
import copy
import ast
import re
from functools import cache, lru_cache

def make_str_func(first_word, this_line):
    str_content = this_line[len(first_word)+1:]
    return f"{first_word}({repr(str_content)})"

# With two or more arguments, a longer line is not regrouped: the search parses
# every run of words.
MAX_SPACED_WORDS = 32
MAX_SPACED_CHARS = 512

def parse_expression(text: str) -> ast.expr | None:
    """The expression in text; None if it is not one or the code generator rejects it."""
    try:
        body = ast.parse(text, mode='eval').body
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None
    for node in ast.walk(body):
        if isinstance(node, (ast.Tuple, ast.Starred, ast.keyword)):
            return None
        if isinstance(node, ast.Call) and not isinstance(node.func, ast.Name):
            return None
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and len(node.value) != 1:
            return None
    return body

def is_call_with_args(text: str, arg_len: int) -> bool:
    body = parse_expression(text)
    return isinstance(body, ast.Call) and len(body.args) == arg_len

@lru_cache(maxsize=256)  # REPEAT compiles the same line up to 256 times
def group_spaced_args(arg_text: str, arg_len: int) -> tuple[str, ...] | None:
    """
    Split arg_text at spaces into exactly arg_len expressions (`10 + 5 3` is
    `10 + 5` and `3`). None if that is impossible, or possible in more than one
    way (`x (1) y (2)` for three arguments), so an ambiguous line stays an error.
    """
    words = [match.span() for match in re.finditer(r'\S+', arg_text)]
    if arg_len > 1 and (len(words) > MAX_SPACED_WORDS or len(arg_text) > MAX_SPACED_CHARS):
        return None

    @cache
    def argument(start: int, end: int) -> str | None:
        # a lone + or - between spaces joins its neighbours, it is not a sign
        if start > 0 and arg_text[slice(*words[start])] in ('+', '-'):
            return None
        # `10 -5` is two arguments, as in every line that compiles without grouping
        for index in range(start + 1, end):
            if re.match(r'[+-]\S', arg_text[words[index][0]:]) and argument(start, index) is not None:
                return None
        text = arg_text[words[start][0]:words[end - 1][1]]
        return None if parse_expression(text) is None else text

    # splits[n]: up to two ways to make the arguments so far from the first n words
    splits: dict[int, list[tuple[str, ...]]] = {0: [()]}
    for arg_index in range(arg_len):
        is_last = arg_index == arg_len - 1
        next_splits: dict[int, list[tuple[str, ...]]] = {}
        for start, ways in splits.items():
            for end in range(len(words) if is_last else start + 1, len(words) + 1):
                text = argument(start, end) if start < end else None
                if text is not None:
                    found = next_splits.get(end, []) + [(*way, text) for way in ways]
                    next_splits[end] = found[:2]
        splits = next_splits
    ways = splits.get(len(words), [])
    return ways[0] if len(ways) == 1 else None

def make_arg_func(first_word: str, this_line: str) -> str:
    one_arg_per_space = split_args_at_spaces(first_word, this_line)
    arg_len = ds_builtin_func_lookup[first_word].arg_len
    # B31 fix: only a line that cannot compile this way is grouped into expressions
    if is_call_with_args(one_arg_per_space, arg_len):
        return one_arg_per_space
    args = group_spaced_args(this_line[len(first_word)+1:].strip(), arg_len)
    if args is None:
        return one_arg_per_space
    grouped = f"{first_word}({', '.join(args)})"
    # a `#` comment in the last argument would swallow the bracket
    return grouped if is_call_with_args(grouped, arg_len) else one_arg_per_space

def split_args_at_spaces(first_word: str, this_line: str) -> str:
    args = this_line[len(first_word)+1:].strip().split(" ")
    final_str = first_word + "("
    for item in args:
        final_str += f"{item}, "
    final_str = final_str.rstrip(", ") + ")"
    return final_str

def line_has_unconsumed_stack_value(line_obj):
    try:
        nodes = ast.parse(line_obj.content).body
        return bool(nodes and isinstance(nodes[0], ast.Expr))
    except Exception as e:
        pass
        # print("line_has_unconsumed_stack_value:", e)
    return False

def ensure_valid_python_blocks(lines):
    """
    Scans transpiled lines and inserts 'pass' into empty blocks
    to prevent Python IndentationErrors.
    """
    fixed_lines = []
    
    for i, line in enumerate(lines):
        fixed_lines.append(line)
        clean_content = line.content.rstrip() # line.content.split('#')[0].strip()
        
        if clean_content.endswith(':'):
            current_indent = line.indent_level
            next_indent = -1
            if i + 1 < len(lines):
                next_indent = lines[i+1].indent_level
            
            if next_indent <= current_indent:
                pass_line = ds_line(
                    content='pass', 
                    orig_lnum_sf1=line.orig_lnum_sf1, 
                    indent_lvl=current_indent + 1,
                    source_fn=line.source_fn,
                    orig_content=line.orig_content
                )
                fixed_lines.append(pass_line)
                
    return fixed_lines

def run_all(program_listing):
    # print("Transpiling Started")
    new_listing = []
    for line_obj in program_listing:
        line_obj.content = line_obj.content.lstrip(' \t')
        first_word = line_obj.content.split()[0]

        if first_word == kw_VAR_DECLARE:
            line_obj.content = line_obj.content[len(kw_VAR_DECLARE):].strip()
        if first_word not in ds_func_to_parse_as_str:
            line_obj.content = replace_operators(line_obj.content)

        this_line = line_obj.content
        else_if_rest = get_else_if_rest(this_line)

        if first_word == kw_OLED_LPRINT:
            new_obj = copy.deepcopy(line_obj)
            str_content = this_line[len(first_word)+1:]
            new_obj.content = f"{kw_OLED_OPTPRINT}(0, {repr(str_content)})"
            new_listing.append(new_obj)
        elif first_word == kw_OLED_CPRINT:
            new_obj = copy.deepcopy(line_obj)
            str_content = this_line[len(first_word)+1:]
            new_obj.content = f"{kw_OLED_OPTPRINT}(1, {repr(str_content)})"
            new_listing.append(new_obj)
        elif first_word in ds_func_to_parse_as_str:
            new_obj = copy.deepcopy(line_obj)
            new_obj.content = make_str_func(first_word, this_line)
            new_listing.append(new_obj)
        elif first_word in ds_builtin_func_lookup:
            new_obj = copy.deepcopy(line_obj)
            new_obj.content = make_arg_func(first_word, this_line)
            new_listing.append(new_obj)
        elif first_word == kw_IF:
            new_obj = copy.deepcopy(line_obj)
            new_obj.content = f"if {this_line[len(kw_IF):len(this_line)].strip().removesuffix(kw_THEN)}:"
            new_listing.append(new_obj)
        elif else_if_rest is not None:
            new_obj = copy.deepcopy(line_obj)
            new_obj.content = f'elif {else_if_rest.strip().removesuffix(kw_THEN)}:'
            new_listing.append(new_obj)
        elif first_word == kw_ELSE:
            new_obj = copy.deepcopy(line_obj)
            new_obj.content = "else:"
            new_listing.append(new_obj)
        elif first_word == kw_CONTINUE:
            new_obj = copy.deepcopy(line_obj)
            new_obj.content = "continue"
            new_listing.append(new_obj)
        elif first_word == kw_LOOP_BREAK:
            new_obj = copy.deepcopy(line_obj)
            new_obj.content = "break"
            new_listing.append(new_obj)
        elif first_word == kw_RETURN:
            return_expr = this_line[len(kw_RETURN):].strip()
            new_obj = copy.deepcopy(line_obj)
            new_obj.content = f"return {return_expr}"
            new_listing.append(new_obj)
        elif first_word in ds2py_ignored_cmds:
            continue
        elif first_word == kw_WHILE:
            new_obj = copy.deepcopy(line_obj)
            new_obj.content = f"while {this_line[len(kw_WHILE):].strip()}:"
            new_listing.append(new_obj)
        elif first_word == kw_FUN:
            new_obj = copy.deepcopy(line_obj)
            new_obj.content = f"def {this_line[len(kw_FUN):].strip()}:"
            new_listing.append(new_obj)
        else:
            new_listing.append(line_obj)

    for line_obj in new_listing:
        if line_has_unconsumed_stack_value(line_obj):
            line_obj.content = f"{DUMMY_VAR_NAME} = " + line_obj.content
    # print("Transpiling Done!")

    new_listing = ensure_valid_python_blocks(new_listing)

    # B8 fix: number the Python lines after the `pass` lines are inserted,
    # so an AST lineno maps back to the right duckyScript line.
    for index, line_obj in enumerate(new_listing):
        line_obj.py_lnum_sf1 = index+1

    return new_listing

# The two forms in which Python's messages name a line of the transpiled text
PY_LINE_REFERENCE = re.compile(r'( on line | \(detected at line )(\d+)(\)?)')

def map_line_reference(msg: str, source: str, error_line_obj: ds_line | None, rdict: dict) -> str:
    """
    B161 fix: name the script line instead of the transpiled Python line. The number is
    cut where it could mislead: more than one, a line of an import (negative number; the
    reader would look in the script), a line the compiler made (0), or a bare CR in the
    text, which shifts Python's line numbers.
    """
    references = PY_LINE_REFERENCE.findall(msg)
    if len(references) == 1 and error_line_obj is not None and '\r' not in source:
        named_line_obj = get_ds_line_obj_from_py_lnumsf1(rdict, int(references[0][1]))
        if named_line_obj is not None and named_line_obj.orig_lnum_sf1 > 0 and error_line_obj.orig_lnum_sf1 > 0:
            return PY_LINE_REFERENCE.sub(rf'\g<1>{named_line_obj.orig_lnum_sf1}\g<3>', msg)
    return PY_LINE_REFERENCE.sub('', msg)

if __name__ == "__main__":
    # Require at least input and output arguments
    if len(sys.argv) < 2:
        print(f"Usage: {__file__} <ds3_script> [output]")
        exit()

    text_file = open(sys.argv[1])
    text_listing = text_file.readlines()
    text_file.close()

    program_listing = []
    for index, line in enumerate(text_listing):
        line = line.rstrip("\r\n")
        program_listing.append(ds_line(line, index + 1))

    rdict = dsvm_preprocessor.run_all(program_listing)
    
    if rdict['is_success'] is False:
        print("Preprocessing failed!")
        print(f"\t{rdict['comments']}")
        print(f"\tLine {rdict['error_line_number_starting_from_1']}: {rdict['error_line_str']}")
        exit()

    post_pp_listing = rdict["dspp_listing_with_indent_level"]
    # print_ds_line_list(post_pp_listing)
    pyout = run_all(post_pp_listing)

    print_ds_line_list(pyout)