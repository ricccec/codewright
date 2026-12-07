import re
from collections.abc import Iterator

NEW_FILE_HEADER = "+++ "
NEW_PATH_PREFIX = "b/"
NO_FILE = "/dev/null"
NO_NEWLINE_MARKER = "\\"
HUNK_HEADER: re.Pattern[str] = re.compile(r"^@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
DEFAULT_HUNK_LENGTH = 1


def measure_hunk_length(text: str | None) -> int:
    return DEFAULT_HUNK_LENGTH if text is None else int(text)


def parse_new_path(header_line: str) -> str:
    path: str = header_line[len(NEW_FILE_HEADER):].rstrip("\t")
    if path == NO_FILE:
        return ""
    return path.removeprefix(NEW_PATH_PREFIX)


def read_hunk_added_lines(lines: Iterator[str], header: re.Match[str]) -> dict[int, str]:
    removed_left: int = measure_hunk_length(header.group(1))
    added_left: int = measure_hunk_length(header.group(3))
    next_number: int = int(header.group(2))
    added: dict[int, str] = {}
    while removed_left or added_left:
        line: str = next(lines)
        if line.startswith(NO_NEWLINE_MARKER):
            continue
        if line.startswith("-"):
            removed_left -= 1
        else:
            added_left -= 1
            added[next_number] = line[1:]
            next_number += 1
    return added


def parse_added_lines(diff_text: str) -> dict[str, dict[int, str]]:
    added_by_path: dict[str, dict[int, str]] = {}
    path: str = ""
    lines: Iterator[str] = iter(diff_text.splitlines())
    for line in lines:
        header: re.Match[str] | None = HUNK_HEADER.match(line)
        if line.startswith(NEW_FILE_HEADER):
            path = parse_new_path(line)
        elif header:
            hunk_lines: dict[int, str] = read_hunk_added_lines(lines, header)
            if hunk_lines:
                added_by_path.setdefault(path, {}).update(hunk_lines)
    return added_by_path


def parse_name_status(listing: str) -> dict[str, str | None]:
    previous_path_by_path: dict[str, str | None] = {}
    for line in listing.splitlines():
        status, *paths = line.split("\t")
        if status.startswith("A"):
            previous_path_by_path[paths[0]] = None
        elif status.startswith(("M", "T")):
            previous_path_by_path[paths[0]] = paths[0]
        elif status.startswith(("R", "C")):
            previous_path_by_path[paths[1]] = paths[0]
    return previous_path_by_path
