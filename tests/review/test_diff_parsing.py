from codewright_tools.review.diff_parsing import parse_added_lines, parse_name_status

DIFF_WITH_TRICKY_LINES = """diff --git a/m.py b/m.py
--- a/m.py
+++ b/m.py
@@ -2,2 +2,3 @@ def f():
-old one
-old two
+++ looks like a header but is added content
+new two
+new three
@@ -10 +11 @@
-x
+y
\\ No newline at end of file
diff --git a/gone.py b/gone.py
--- a/gone.py
+++ /dev/null
@@ -1,2 +0,0 @@
-a
-b
diff --git a/fresh.py b/fresh.py
--- /dev/null
+++ b/fresh.py
@@ -0,0 +1 @@
+one
"""


def test_added_lines_carry_their_line_numbers_and_ignore_removed_lines() -> None:
    added: dict[str, dict[int, str]] = parse_added_lines(DIFF_WITH_TRICKY_LINES)
    assert added["m.py"] == {2: "++ looks like a header but is added content", 3: "new two", 4: "new three", 11: "y"}


def test_deleted_files_contribute_no_added_lines_and_new_files_do() -> None:
    added: dict[str, dict[int, str]] = parse_added_lines(DIFF_WITH_TRICKY_LINES)
    assert "gone.py" not in added
    assert added["fresh.py"] == {1: "one"}


def test_name_status_maps_new_path_to_previous_path() -> None:
    listing = "A\tnew.py\nM\tkept.py\nR090\told.py\tmoved.py\nD\tdeleted.py\n"
    assert parse_name_status(listing) == {"new.py": None, "kept.py": "kept.py", "moved.py": "old.py"}
