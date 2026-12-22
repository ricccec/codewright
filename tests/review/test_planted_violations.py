from typing import NamedTuple

import pytest

from codewright_tools.review.findings import Verdict
from tests.review.conftest import CLEAN_MESSAGE, GOOD_BODY, GitRepo, verdict_of

GOOD_SUBJECT = "fix(service): keep the greeting"


class Planted(NamedTuple):
    rule_id: str
    expected: Verdict
    message: str
    files: dict[str, str]


def planted(rule_id: str, expected: Verdict, files: dict[str, str] | None = None, message: str = CLEAN_MESSAGE) -> Planted:
    return Planted(rule_id, expected, message, files or {})


PLANTS: dict[str, Planted] = {
    "C1-long-subject": planted("C1", Verdict.FAIL, message="fix(service): " + "x" * 90 + GOOD_BODY),
    "C2-no-type": planted("C2", Verdict.FAIL, message="fix the greeting" + GOOD_BODY),
    "C2-phase-scope": planted("C2", Verdict.FAIL, message="fix(9a,9b): keep the greeting" + GOOD_BODY),
    "C2-step-scope": planted("C2", Verdict.FAIL, message="fix(step2): keep the greeting" + GOOD_BODY),
    "C2-milestone-scope": planted("C2", Verdict.FAIL, message="fix(milestone3): keep the greeting" + GOOD_BODY),
    "C3-past-tense": planted("C3", Verdict.WARN, message="fix(service): fixed the greeting" + GOOD_BODY),
    "C3-third-person": planted("C3", Verdict.WARN, message="fix(service): keeps the greeting" + GOOD_BODY),
    "C4-no-body": planted("C4", Verdict.WARN, message=GOOD_SUBJECT),
    "C6-step": planted("C6", Verdict.FAIL, message=GOOD_SUBJECT + "\n\nDone as step 4 of the plan."),
    "C6-group": planted("C6", Verdict.FAIL, message=GOOD_SUBJECT + "\n\nThis is Group B of the work."),
    "C6-milestone": planted("C6", Verdict.FAIL, message=GOOD_SUBJECT + "\n\nDone as milestone 4 of the plan."),
    "C6-change": planted("C6", Verdict.FAIL, message=GOOD_SUBJECT + "\n\nThis is Change H5 of the work."),
    "C6-work-item": planted("C6", Verdict.FAIL, message="fix(service): finish work item 6"),
    "A1-print": planted("A1", Verdict.FAIL, {"service/src/noisy.py": "def build_noise():\n    print('x')\n"}),
    "A2-commented-code": planted(
        "A2", Verdict.WARN, {"service/src/old.py": "def build_old():\n    # connect(db, 1)\n    return 1\n"}
    ),
    "A3-unused-import": planted("A3", Verdict.FAIL, {"service/src/clean.py": "import os\n\ndef build_greeting(n):\n    return n\n"}),
    "A4-consumer": planted(
        "A4", Verdict.WARN, {"service/src/c.py": "def build_c():\n    return 1  # used by the router\n"}
    ),
    "A5-bug-story": planted(
        "A5", Verdict.WARN, {"service/src/b.py": "# previously this raised a KeyError\ndef build_b():\n    return 1\n"}
    ),
    "A6-bare-verb": planted("A6", Verdict.FAIL, {"service/src/p.py": "def process(item):\n    return item\n"}),
    "A6-bare-verb-method": planted(
        "A6", Verdict.FAIL, {"service/src/q.py": "class Worker:\n    def handle(self):\n        return 1\n"}
    ),
    "A6b-article": planted("A6b", Verdict.FAIL, {"service/src/n.py": "def build_the_greeting():\n    return 1\n"}),
    "A6b-article-a": planted("A6b", Verdict.FAIL, {"service/src/n.py": "def read_a_record():\n    return 1\n"}),
    "A6b-dangling-preposition": planted("A6b", Verdict.FAIL, {"service/src/n.py": "def list_uploads_of():\n    return 1\n"}),
    "A6b-dangling-to": planted("A6b", Verdict.FAIL, {"service/src/n.py": "def convert_uid_to():\n    return 1\n"}),
    "A6b-method": planted(
        "A6b", Verdict.FAIL, {"service/src/n.py": "class Reader:\n    def read_the_rows(self):\n        return 1\n"}
    ),
    "A7-nested-call": planted(
        "A7",
        Verdict.WARN,
        {"service/tests/test_nested.py": "from service.src.clean import build_greeting, consume\n\n\ndef test_x():\n    consume(build_greeting('a'))\n"},
    ),
    "A7c-unannotated-binding": planted(
        "A7c",
        Verdict.WARN,
        {"service/tests/test_binding.py": "from service.src.clean import build_greeting\n\n\ndef test_x():\n    greeting = build_greeting('a')\n    assert greeting\n"},
    ),
    "A7c-unannotated-awaited-binding": planted(
        "A7c",
        Verdict.WARN,
        {"service/src/loader.py": "async def load_x() -> int:\n    return 1\n\n\nasync def load_y() -> int:\n    x = await load_x()\n    return x\n"},
    ),
    "A7b-exception-in-keyword": planted(
        "A7b",
        Verdict.WARN,
        {"service/tests/test_inline.py": "from unittest.mock import AsyncMock\n\n\ndef test_x():\n    AsyncMock(side_effect=RuntimeError('down'))\n"},
    ),
    "A7b-exception-in-list": planted(
        "A7b",
        Verdict.WARN,
        {"service/tests/test_inline.py": "from unittest.mock import AsyncMock\n\n\ndef test_x():\n    AsyncMock(side_effect=[None, RuntimeError('down')])\n"},
    ),
    "A7b-exception-assigned-to-attribute": planted(
        "A7b",
        Verdict.WARN,
        {"service/tests/test_inline.py": "from unittest.mock import MagicMock\n\n\ndef test_x():\n    mock = MagicMock()\n    mock.side_effect = KeyError('k')\n"},
    ),
    "A7b-library-exception-as-argument": planted(
        "A7b",
        Verdict.WARN,
        {"service/src/handler.py": "def build_response(make):\n    return make(NotFoundException('gone'))\n"},
    ),
    "A11-nested-parameter": planted(
        "A11",
        Verdict.WARN,
        {"service/src/orders.py": "def count_orders(orders: dict[str, dict[str, list[int]]]) -> int:\n    return len(orders)\n"},
    ),
    "A11-nested-return": planted(
        "A11",
        Verdict.WARN,
        {"service/src/orders.py": "from typing import Mapping\n\n\ndef read_orders() -> Mapping[str, list[tuple[int, int]]]:\n    return {}\n"},
    ),
    "A11-nested-binding-in-optional": planted(
        "A11",
        Verdict.WARN,
        {"service/src/orders.py": "ORDERS: dict[str, dict[str, set[int]] | None] = {}\n"},
    ),
    "A9b-oversized-test-function": planted(
        "A9b", Verdict.WARN, {"service/tests/test_long.py": "def test_x():\n" + "    assert True\n" * 60}
    ),
    "A8a-env-file": planted("A8a", Verdict.FAIL, {"service/.env": "X=1\n"}),
    "A8a-credentials": planted("A8a", Verdict.FAIL, {"service/credentials.json": "{}\n"}),
    "A8b-root-file": planted("A8b", Verdict.FAIL, {"scratch.py": "x = 1\n"}),
    "A8c-markdown": planted("A8c", Verdict.WARN, {"service/NOTES.md": "# notes\n"}),
    "A9-size-budget": planted("A9", Verdict.NOT_APPLICABLE),
}


@pytest.mark.parametrize("plant", PLANTS.values(), ids=PLANTS.keys())
def test_planted_violation_gets_expected_verdict(repo: GitRepo, base_sha: str, plant: Planted) -> None:
    for path, content in plant.files.items():
        repo.write(path, content)
    repo.commit(plant.message)
    assert verdict_of(repo.review_since(base_sha), plant.rule_id) == plant.expected


def test_clean_follow_up_commit_has_no_fail_or_warn(repo: GitRepo, base_sha: str) -> None:
    repo.write("service/src/farewell.py", "def build_farewell(name: str) -> str:\n    return f'bye {name}'\n")
    repo.commit("feat(service): add the farewell builder" + GOOD_BODY)
    results = repo.review_since(base_sha)
    noisy: list[str] = [rid for rid, r in results.items() if r.verdict in (Verdict.FAIL, Verdict.WARN)]
    assert noisy == []
