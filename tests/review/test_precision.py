import pytest

from codewright_tools.review.findings import RuleResult, Verdict
from tests.review.conftest import GOOD_BODY, UNUSED_IMPORT_SOURCE, GitRepo, verdict_of

PRINT_IN_TESTS = "def test_x():\n    print('debugging')\n"
BODY = GOOD_BODY


def test_print_added_in_tests_is_not_an_a1_finding(repo: GitRepo, base_sha: str) -> None:
    repo.write("service/tests/test_print.py", PRINT_IN_TESTS)
    repo.commit("test(service): add a print" + BODY)
    assert verdict_of(repo.review_since(base_sha), "A1") == Verdict.NOT_APPLICABLE


def test_preexisting_unused_import_is_not_reported(repo: GitRepo, base_sha: str) -> None:
    repo.write("service/src/clean.py", UNUSED_IMPORT_SOURCE)
    repo.commit("fix(service): add an unused import" + BODY)
    follow_up_base: str = repo.run_git("rev-parse", "HEAD")
    repo.write("service/src/clean.py", UNUSED_IMPORT_SOURCE + "\n\ndef build_other() -> int:\n    return 1\n")
    repo.commit("feat(service): add another builder" + BODY)
    assert verdict_of(repo.review_since(follow_up_base), "A3") == Verdict.PASS
    assert verdict_of(repo.review_since(base_sha), "A3") == Verdict.FAIL


def test_a_name_listed_in_all_is_not_an_unused_import(repo: GitRepo, base_sha: str) -> None:
    repo.write("service/src/clean.py", "from os import getpid, getppid\n\n__all__ = ['getpid', 'getppid']\n")
    repo.commit("feat(service): re-export two names" + BODY)
    assert verdict_of(repo.review_since(base_sha), "A3") == Verdict.PASS


def test_all_excuses_only_the_names_it_lists(repo: GitRepo, base_sha: str) -> None:
    repo.write("service/src/clean.py", "from os import getpid, getppid\n\n__all__ = ['getpid']\n")
    repo.commit("feat(service): re-export one name" + BODY)
    results: dict[str, RuleResult] = repo.review_since(base_sha)
    assert verdict_of(results, "A3") == Verdict.FAIL
    assert any("getppid" in line for line in results["A3"].evidence)


def test_bring_is_an_imperative_verb_despite_its_ing_ending(repo: GitRepo, base_sha: str) -> None:
    repo.write("service/src/clean.py", "VALUE = 1\n")
    repo.commit("build(service): bring the pins back in line" + BODY)
    assert verdict_of(repo.review_since(base_sha), "C3") == Verdict.PASS


def test_env_template_is_not_a_secret_file(repo: GitRepo, base_sha: str) -> None:
    repo.write("service/.env.example", "X=\n")
    repo.commit("docs(service): add the env template" + BODY)
    assert verdict_of(repo.review_since(base_sha), "A8a") == Verdict.PASS


def test_the_editor_type_checker_config_is_not_a_scratch_root_file(repo: GitRepo, base_sha: str) -> None:
    repo.write("pyrightconfig.json", "{}\n")
    repo.commit("build(editor): add the type checker config" + BODY)
    assert verdict_of(repo.review_since(base_sha), "A8b") == Verdict.PASS


def test_a_plugin_skill_or_agent_file_is_not_documentation_outside_docs(repo: GitRepo, base_sha: str) -> None:
    repo.write("skills/release/SKILL.md", "# release\n")
    repo.write("agents/reviewer.md", "# reviewer\n")
    repo.commit("feat(plugin): add the release skill and the reviewer agent" + BODY)
    assert verdict_of(repo.review_since(base_sha), "A8c") == Verdict.PASS


def test_markdown_in_a_nested_skills_folder_is_still_documentation(repo: GitRepo, base_sha: str) -> None:
    repo.write("service/skills/NOTES.md", "# notes\n")
    repo.commit("docs(service): add notes" + BODY)
    assert verdict_of(repo.review_since(base_sha), "A8c") == Verdict.WARN


def test_pre_existing_bare_verb_function_is_not_reported(repo: GitRepo, base_sha: str) -> None:
    repo.write("service/src/p.py", "def process(item):\n    return item\n")
    repo.commit("feat(service): add a processor" + BODY)
    follow_up_base: str = repo.run_git("rev-parse", "HEAD")
    repo.write("service/src/p.py", "def process(item):\n    return item\n\n\ndef build_other():\n    return 1\n")
    repo.commit("feat(service): add another builder" + BODY)
    assert verdict_of(repo.review_since(follow_up_base), "A6") == Verdict.PASS


def test_a_preposition_inside_a_name_is_not_a_naming_finding(repo: GitRepo, base_sha: str) -> None:
    repo.write("service/src/n.py", "def convert_uid_to_objectid(uid):\n    return uid\n\n\ndef read_rows_from_cache():\n    return 1\n")
    repo.commit("feat(service): add two converters" + BODY)
    assert verdict_of(repo.review_since(base_sha), "A6b") == Verdict.PASS


def test_a_contract_case_named_as_a_sentence_is_not_a_naming_finding(repo: GitRepo, base_sha: str) -> None:
    repo.write("common/src/common/store/contract/commit/cases.py", "async def the_commit_moves_the_marker(world):\n    return 1\n")
    repo.commit("test(common): add a contract case" + BODY)
    assert verdict_of(repo.review_since(base_sha), "A6b") == Verdict.NOT_APPLICABLE


def test_a_function_beside_the_contract_cases_is_still_a_naming_finding(repo: GitRepo, base_sha: str) -> None:
    repo.write("common/src/common/store/memory/helpers.py", "def build_the_marker():\n    return 1\n")
    repo.commit("feat(common): add a helper" + BODY)
    assert verdict_of(repo.review_since(base_sha), "A6b") == Verdict.FAIL


def test_words_that_only_contain_an_article_are_not_naming_findings(repo: GitRepo, base_sha: str) -> None:
    repo.write("service/src/n.py", "def build_another_greeting():\n    return 1\n\n\ndef read_theme():\n    return 1\n")
    repo.commit("feat(service): add two builders" + BODY)
    assert verdict_of(repo.review_since(base_sha), "A6b") == Verdict.PASS


def test_dunder_and_test_names_are_not_naming_findings(repo: GitRepo, base_sha: str) -> None:
    repo.write("service/src/n.py", "class Reader:\n    def __init__(self):\n        self.rows = 1\n")
    repo.write("service/tests/test_n.py", "def test_the_reader_reads_the_rows_of_the_file():\n    assert True\n")
    repo.commit("feat(service): add a reader" + BODY)
    assert verdict_of(repo.review_since(base_sha), "A6b") == Verdict.PASS


def test_pre_existing_misnamed_function_is_not_reported(repo: GitRepo, base_sha: str) -> None:
    repo.write("service/src/n.py", "def build_the_greeting():\n    return 1\n")
    repo.commit("feat(service): add a greeting" + BODY)
    follow_up_base: str = repo.run_git("rev-parse", "HEAD")
    repo.write("service/src/n.py", "def build_the_greeting():\n    return 1\n\n\ndef build_other():\n    return 1\n")
    repo.commit("feat(service): add another builder" + BODY)
    assert verdict_of(repo.review_since(follow_up_base), "A6b") == Verdict.PASS
    assert verdict_of(repo.review_since(base_sha), "A6b") == Verdict.FAIL


def test_nested_builtin_and_mock_calls_are_not_a7_findings(repo: GitRepo, base_sha: str) -> None:
    content: str = (
        "import pytest\nfrom unittest.mock import MagicMock\n\n\n"
        "def test_x():\n    assert len(str(1)) == 1\n    with pytest.raises(ValueError):\n        int(str('a'))\n"
        "    MagicMock(spec=dict())\n"
    )
    repo.write("service/tests/test_builtins.py", content)
    repo.commit("test(service): add builtin calls" + BODY)
    assert verdict_of(repo.review_since(base_sha), "A7") == Verdict.PASS


def test_annotated_builtin_mock_unpacked_and_attribute_bindings_are_not_a7c_findings(repo: GitRepo, base_sha: str) -> None:
    content: str = (
        "from unittest.mock import MagicMock\n\n"
        "from service.src.clean import build_greeting\n\n\n"
        "class Holder:\n    def keep(self) -> None:\n        self.greeting = build_greeting('a')\n\n\n"
        "def test_x():\n    greeting: str = build_greeting('a')\n    size = len(greeting)\n    mock = MagicMock()\n"
        "    first, second = build_greeting('a'), build_greeting('b')\n    assert size and mock and first and second\n"
    )
    repo.write("service/tests/test_bindings.py", content)
    repo.commit("test(service): add bindings" + BODY)
    assert verdict_of(repo.review_since(base_sha), "A7c") == Verdict.PASS


def test_reassigning_a_name_annotated_earlier_in_the_function_is_not_an_a7c_finding(repo: GitRepo, base_sha: str) -> None:
    content: str = (
        "from service.src.clean import build_greeting\n\n\n"
        "def test_declared_then_assigned():\n    greeting: str | None = None\n    greeting = build_greeting('a')\n    assert greeting\n\n\n"
        "def test_parameter_then_assigned(greeting: str | None):\n    greeting = build_greeting('a')\n    assert greeting\n\n\n"
        "def test_variadic_then_assigned(*greetings: str, only: str, **options: str):\n    greetings = build_greeting('a')\n    only = build_greeting('c')\n    options = build_greeting('b')\n    assert greetings and only and options\n"
    )
    repo.write("service/tests/test_reassigned.py", content)
    repo.commit("test(service): add reassignments" + BODY)
    assert verdict_of(repo.review_since(base_sha), "A7c") == Verdict.PASS


def test_a_global_name_annotated_at_module_level_is_not_an_a7c_finding(repo: GitRepo, base_sha: str) -> None:
    content: str = (
        "from service.src.clean import build_greeting\n\n"
        "_greeting: str | None = None\n\n\n"
        "def read_the_greeting():\n    global _greeting\n    _greeting = build_greeting('a')\n    return _greeting\n"
    )
    repo.write("service/src/cached.py", content)
    repo.commit("feat(service): cache the greeting" + BODY)
    assert verdict_of(repo.review_since(base_sha), "A7c") == Verdict.PASS


def test_a_global_name_never_annotated_at_module_level_is_still_an_a7c_finding(repo: GitRepo, base_sha: str) -> None:
    content: str = (
        "from service.src.clean import build_greeting\n\n"
        "_greeting = None\n\n\n"
        "def read_the_greeting():\n    global _greeting\n    _greeting = build_greeting('a')\n    return _greeting\n"
    )
    repo.write("service/src/cached.py", content)
    repo.commit("feat(service): cache the greeting" + BODY)
    assert verdict_of(repo.review_since(base_sha), "A7c") == Verdict.WARN


@pytest.mark.parametrize(
    "functions",
    [
        "def test_x():\n    greeting: str = build_greeting('a')\n    assert greeting\n\n\ndef test_y():\n    greeting = build_greeting('b')\n    assert greeting\n",
        "async def test_x():\n    greeting: str = build_greeting('a')\n    assert greeting\n\n\nasync def test_y():\n    greeting = build_greeting('b')\n    assert greeting\n",
        "def test_x():\n    greeting = build_greeting('a')\n\n    def inner():\n        greeting: str = build_greeting('b')\n        return greeting\n\n    assert greeting and inner\n",
    ],
    ids=["sibling-function", "sibling-async-function", "nested-function"],
)
def test_an_annotation_in_another_function_does_not_excuse_an_unannotated_binding(repo: GitRepo, base_sha: str, functions: str) -> None:
    content: str = "from service.src.clean import build_greeting\n\n\n" + functions
    repo.write("service/tests/test_other_function.py", content)
    repo.commit("test(service): add two tests" + BODY)
    assert verdict_of(repo.review_since(base_sha), "A7c") == Verdict.WARN


def test_pre_existing_unannotated_binding_is_not_reported(repo: GitRepo, base_sha: str) -> None:
    unannotated: str = "from service.src.clean import build_greeting\n\n\ndef test_x():\n    greeting = build_greeting('a')\n    assert greeting\n"
    repo.write("service/tests/test_binding.py", unannotated)
    repo.commit("test(service): add an unannotated binding" + BODY)
    follow_up_base: str = repo.run_git("rev-parse", "HEAD")
    repo.write("service/tests/test_binding.py", unannotated + "\n\ndef test_y():\n    assert 1 == 1\n")
    repo.commit("test(service): add another test" + BODY)
    assert verdict_of(repo.review_since(follow_up_base), "A7c") == Verdict.PASS
    assert verdict_of(repo.review_since(base_sha), "A7c") == Verdict.WARN


def test_oversized_test_function_is_reported_only_when_it_grows(repo: GitRepo, base_sha: str) -> None:
    path: str = "service/tests/test_long.py"
    other_test: str = "\n\ndef test_y():\n    assert True\n"
    repo.write(path, "def test_x():\n" + "    assert True\n" * 60)
    repo.commit("test(service): add a long test" + BODY)
    after_long_base: str = repo.run_git("rev-parse", "HEAD")
    repo.write(path, "def test_x():\n" + "    assert True\n" * 60 + other_test)
    repo.commit("test(service): add another test" + BODY)
    assert verdict_of(repo.review_since(after_long_base), "A9b") == Verdict.PASS
    after_other_base: str = repo.run_git("rev-parse", "HEAD")
    repo.write(path, "def test_x():\n" + "    assert True\n" * 61 + other_test)
    repo.commit("test(service): grow the long test" + BODY)
    assert verdict_of(repo.review_since(after_other_base), "A9b") == Verdict.WARN


def test_two_nested_containers_and_named_aliases_are_not_a11_findings(repo: GitRepo, base_sha: str) -> None:
    content: str = (
        "from typing import NewType, TypeAlias\n\n"
        "CustomerId = NewType('CustomerId', str)\n"
        "OrdersByCustomer: TypeAlias = dict[CustomerId, list[int]]\n"
        "type OrdersByRegion = dict[str, OrdersByCustomer]\n\n\n"
        "def count_orders(orders: dict[str, OrdersByCustomer], lines: dict[str, list[int]]) -> int:\n"
        "    return len(orders) + len(lines)\n"
    )
    repo.write("service/src/orders.py", content)
    repo.commit("feat(service): add the order counter" + BODY)
    assert verdict_of(repo.review_since(base_sha), "A11") == Verdict.PASS


def test_pre_existing_nested_annotation_is_not_reported(repo: GitRepo, base_sha: str) -> None:
    nested: str = "def count_orders(orders: dict[str, dict[str, list[int]]]) -> int:\n    return len(orders)\n"
    repo.write("service/src/orders.py", nested)
    repo.commit("feat(service): add the order counter" + BODY)
    follow_up_base: str = repo.run_git("rev-parse", "HEAD")
    repo.write("service/src/orders.py", nested + "\n\ndef build_y() -> int:\n    return 1\n")
    repo.commit("feat(service): add another builder" + BODY)
    assert verdict_of(repo.review_since(follow_up_base), "A11") == Verdict.PASS
    assert verdict_of(repo.review_since(base_sha), "A11") == Verdict.WARN


def test_bound_raised_and_expected_exceptions_are_not_a7b_findings(repo: GitRepo, base_sha: str) -> None:
    content: str = (
        "import pytest\nfrom unittest.mock import AsyncMock\n\n\n"
        "def build_failure():\n    raise RuntimeError('x')\n\n\n"
        "def test_x():\n    failure: RuntimeError = RuntimeError('down')\n    AsyncMock(side_effect=failure)\n"
        "    with pytest.raises(ValueError, match='y'):\n        build_failure()\n"
        "    caught = ValueError('z')\n    assert isinstance(caught, ValueError)\n"
    )
    repo.write("service/tests/test_exceptions.py", content)
    repo.commit("test(service): add exception tests" + BODY)
    assert verdict_of(repo.review_since(base_sha), "A7b") == Verdict.PASS


def test_pre_existing_inline_exception_is_not_reported(repo: GitRepo, base_sha: str) -> None:
    inline: str = "from unittest.mock import AsyncMock\n\n\ndef test_x():\n    AsyncMock(side_effect=RuntimeError('down'))\n"
    repo.write("service/tests/test_inline.py", inline)
    repo.commit("test(service): add an inline exception" + BODY)
    follow_up_base: str = repo.run_git("rev-parse", "HEAD")
    repo.write("service/tests/test_inline.py", inline + "\n\ndef test_y():\n    assert 1 == 1\n")
    repo.commit("test(service): add another test" + BODY)
    assert verdict_of(repo.review_since(follow_up_base), "A7b") == Verdict.PASS
    assert verdict_of(repo.review_since(base_sha), "A7b") == Verdict.WARN


def test_unparseable_python_does_not_crash_the_review(repo: GitRepo, base_sha: str) -> None:
    repo.write("service/src/broken.py", "def build_x(:\n")
    repo.commit("feat(service): add a broken module" + BODY)
    assert verdict_of(repo.review_since(base_sha), "A1") == Verdict.PASS


def test_merge_commits_are_ignored_by_commit_rules(repo: GitRepo, base_sha: str) -> None:
    repo.run_git("checkout", "-q", "-b", "side")
    repo.commit("feat(service): add a side change" + BODY)
    repo.run_git("checkout", "-q", "main")
    repo.commit("feat(service): add a main change" + BODY)
    repo.run_git("merge", "-q", "--no-ff", "-m", "Merge branch 'side'", "side")
    assert verdict_of(repo.review_since(base_sha), "C2") == Verdict.PASS


def test_subject_without_a_scope_passes_the_shape_rule(repo: GitRepo, base_sha: str) -> None:
    repo.write("README.md", "# Service\n")
    repo.commit("docs: describe the service in the readme" + BODY)
    assert verdict_of(repo.review_since(base_sha), "C2") == Verdict.PASS


def test_commented_out_code_ignores_prose_and_annotations(repo: GitRepo, base_sha: str) -> None:
    content: str = "# Note: this table is sorted\n# TODO: split this\n# the retry loop\ndef build_y():\n    return 1\n"
    repo.write("service/src/prose.py", content)
    repo.commit("feat(service): add prose comments" + BODY)
    assert verdict_of(repo.review_since(base_sha), "A2") == Verdict.PASS
