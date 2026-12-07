from codewright_tools.comment_diff.source_facts import SourceFacts, read_source_facts


def read(text: str) -> SourceFacts:
    return read_source_facts(text.encode("utf-8"))


def test_the_code_tree_ignores_every_docstring_and_comment() -> None:
    """
      - Two files that differ only in docstrings and comments
        - have the same code tree
    """

    with_prose: SourceFacts = read('"""Head."""\n\n\ndef f() -> int:\n    """Doc."""\n    return 1  # one\n')
    without: SourceFacts = read("def f() -> int:\n    return 1\n")

    assert with_prose.code_tree == without.code_tree


def test_a_function_that_holds_only_a_docstring_keeps_a_body() -> None:
    """
      - A function whose body is only a docstring
        - parses to a tree with a pass, so it is comparable
    """

    facts: SourceFacts = read('def f() -> None:\n    """Doc."""\n')

    assert "Pass" in facts.code_tree
    assert facts.docstring_count == 1


def test_a_string_used_as_a_value_stays_in_the_tree() -> None:
    """
      - A string assigned or passed
        - is code and stays in the tree
    """

    facts: SourceFacts = read('x = "ciao"\n')

    assert "ciao" in facts.code_tree


def test_the_pragma_comments_are_read_apart_from_the_prose() -> None:
    """
      - A file with a `noqa`, a `type:` and a plain comment
        - lists the first two as pragmas and counts three comments
    """

    facts: SourceFacts = read("import os  # noqa: F401\nx = 1  # type: ignore[assignment]\ny = 2  # a plain comment\n")

    assert facts.pragma_comments == ("# noqa: F401", "# type: ignore[assignment]")
    assert facts.comment_count == 3


def test_the_digits_of_each_comment_and_docstring_are_kept_in_order() -> None:
    """
      - A comment with D12 and 3, a docstring with 2026
        - keeps the digit runs of each, in order
    """

    facts: SourceFacts = read('"""In 2026."""\nx = 1  # D12 for 3 turns\n')

    assert facts.digits_of_comments == (("12", "3"),)
    assert facts.digits_of_docstrings == (("2026",),)


def test_the_byte_order_mark_is_recorded_and_the_file_still_parses() -> None:
    """
      - A file that starts with a byte-order mark
        - parses
        - records the mark
    """

    facts: SourceFacts = read_source_facts(b"\xef\xbb\xbf" + b"x = 1\n")

    assert facts.starts_with_byte_order_mark
    assert not read("x = 1\n").starts_with_byte_order_mark


def test_the_position_of_code_follows_its_line() -> None:
    """
      - The same code after one more comment line
        - has other positions
    """

    first: SourceFacts = read("x = 1\n")
    second: SourceFacts = read("# one more line\nx = 1\n")

    assert first.code_positions != second.code_positions
    assert first.code_tree == second.code_tree
