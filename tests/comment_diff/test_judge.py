from codewright_tools.comment_diff.judge import FileVerdict, judge_file
from codewright_tools.comment_diff.source_facts import SourceFacts, read_source_facts

ITALIAN_FILE = '''"""Il modulo che somma (D12)."""
# calcola la somma 3 volte
import os  # noqa: F401


def add(a: int, b: int) -> int:
    """Somma due numeri."""
    return a + b  # restituisce il risultato
'''

ENGLISH_FILE = '''"""The module that adds (D12)."""
# computes the sum 3 times
import os  # noqa: F401


def add(a: int, b: int) -> int:
    """Adds two numbers."""
    return a + b  # returns the result
'''


def judge(before_text: str, after_text: str, digits_may_change: bool = False) -> FileVerdict:
    before: SourceFacts = read_source_facts(before_text.encode("utf-8"))
    after: SourceFacts = read_source_facts(after_text.encode("utf-8"))
    return judge_file("a.py", before, after, digits_may_change)


def judge_bytes(before_raw: bytes, after_raw: bytes) -> FileVerdict:
    before: SourceFacts = read_source_facts(before_raw)
    after: SourceFacts = read_source_facts(after_raw)
    return judge_file("a.py", before, after)


def test_a_translated_file_holds_and_its_code_did_not_move() -> None:
    """
      - A file whose prose went from Italian to English
        - holds, with no difference
        - its code is on the same lines
    """

    verdict: FileVerdict = judge(ITALIAN_FILE, ENGLISH_FILE)

    assert verdict.holds, f"differences {verdict.differences}"
    assert not verdict.code_moved


def test_a_changed_code_token_fails() -> None:
    """
      - A translated file in which `a + b` became `a - b`
        - fails, naming the code
    """

    verdict: FileVerdict = judge(ITALIAN_FILE, ENGLISH_FILE.replace("a + b", "a - b"))

    assert not verdict.holds
    assert any("the code changed" in difference for difference in verdict.differences), f"differences {verdict.differences}"


def test_a_changed_string_that_is_not_a_docstring_fails() -> None:
    """
      - A string used as a value, translated by mistake
        - fails: a string in code is code
    """

    before: str = 'MESSAGE = "ciao"\n'
    verdict: FileVerdict = judge(before, 'MESSAGE = "hello"\n')

    assert not verdict.holds
    assert any("the code changed" in difference for difference in verdict.differences), f"differences {verdict.differences}"


def test_a_dropped_comment_fails() -> None:
    """
      - A translation that lost the trailing comment of a line
        - fails on the count of comments
    """

    verdict: FileVerdict = judge(ITALIAN_FILE, ENGLISH_FILE.replace("  # returns the result", ""))

    assert not verdict.holds
    assert any("the comments went from 3 to 2" in difference for difference in verdict.differences), f"differences {verdict.differences}"


def test_a_dropped_docstring_fails() -> None:
    """
      - A translation that lost the docstring of a function
        - fails on the count of docstrings
    """

    verdict: FileVerdict = judge(ITALIAN_FILE, ENGLISH_FILE.replace('    """Adds two numbers."""\n', ""))

    assert not verdict.holds
    assert any("the docstrings went from 2 to 1" in difference for difference in verdict.differences), f"differences {verdict.differences}"


def test_a_reworded_pragma_fails() -> None:
    """
      - A `# noqa: F401` that became `# noqa: F402`
        - fails on the pragma comments
    """

    verdict: FileVerdict = judge(ITALIAN_FILE, ENGLISH_FILE.replace("F401", "F402"))

    assert not verdict.holds
    assert any("the pragma comments changed" in difference for difference in verdict.differences), f"differences {verdict.differences}"


def test_a_number_changed_in_a_comment_fails_unless_allowed() -> None:
    """
      - A comment whose `3 times` became `4 times`
        - fails on the digits
        - holds when the file is allowed to change numbers
    """

    changed: str = ENGLISH_FILE.replace("3 times", "4 times")

    strict: FileVerdict = judge(ITALIAN_FILE, changed)
    allowed: FileVerdict = judge(ITALIAN_FILE, changed, digits_may_change=True)

    assert not strict.holds
    assert any("digits of comment 1" in difference for difference in strict.differences), f"differences {strict.differences}"
    assert allowed.holds


def test_a_comment_split_in_two_lines_fails_on_the_count() -> None:
    """
      - A comment that became two comment lines
        - fails: the number of comments is a fact of the file
    """

    longer: str = ENGLISH_FILE.replace("# computes the sum 3 times", "# computes the sum 3 times,\n# one after the other")

    verdict: FileVerdict = judge(ITALIAN_FILE, longer)

    assert verdict.code_moved
    assert not verdict.holds


def test_a_docstring_that_grew_moves_the_code_but_holds() -> None:
    """
      - A docstring that grew by one line
        - holds
        - is reported as code on other lines
    """

    longer: str = ENGLISH_FILE.replace('"""Adds two numbers."""', '"""Adds two numbers,\n    as integers."""')

    verdict: FileVerdict = judge(ITALIAN_FILE, longer)

    assert verdict.holds, f"differences {verdict.differences}"
    assert verdict.code_moved


def test_a_byte_order_mark_that_appears_or_disappears_fails() -> None:
    """
      - A file that gained a byte-order mark, and one that lost it
        - both fail
    """

    plain: bytes = ENGLISH_FILE.encode("utf-8")
    marked: bytes = b"\xef\xbb\xbf" + plain

    gained: FileVerdict = judge_bytes(plain, marked)
    lost: FileVerdict = judge_bytes(marked, plain)

    assert not gained.holds
    assert not lost.holds
    assert any("byte-order mark" in difference for difference in lost.differences)


def test_a_file_that_keeps_its_byte_order_mark_holds() -> None:
    """
      - A file with a byte-order mark before and after
        - holds
    """

    before: bytes = b"\xef\xbb\xbf" + ITALIAN_FILE.encode("utf-8")
    after: bytes = b"\xef\xbb\xbf" + ENGLISH_FILE.encode("utf-8")

    verdict: FileVerdict = judge_bytes(before, after)

    assert verdict.holds, f"differences {verdict.differences}"


def test_line_endings_that_change_fail() -> None:
    """
      - A file that went from line feed to carriage return and line feed
        - fails
    """

    crlf: bytes = ENGLISH_FILE.replace("\n", "\r\n").encode("utf-8")

    verdict: FileVerdict = judge_bytes(ITALIAN_FILE.encode("utf-8"), crlf)

    assert not verdict.holds
    assert any("line endings" in difference for difference in verdict.differences)
