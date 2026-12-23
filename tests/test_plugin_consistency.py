import json
import re
from pathlib import Path

import pytest

PLUGIN_ROOT: Path = Path(__file__).parent.parent
AGENTS_DIR: Path = PLUGIN_ROOT / "agents"
SKILLS_DIR: Path = PLUGIN_ROOT / "skills"
STAGE_LOOP: Path = SKILLS_DIR / "stage-loop" / "SKILL.md"
KNOWN_MODELS: frozenset[str] = frozenset({"opus", "sonnet", "haiku"})
PLUGIN_NAME_REFERENCE = re.compile(r"\bcodewright:([a-z][a-z-]*[a-z])\b")
MARKDOWN_LINK = re.compile(r"\]\(([^)\s]+)\)|<img src=\"([^\"]+)\"")
HANDBACK_TEMPLATE = re.compile(r"`((?:READY|HOLD|FIX|NOTHING TO PREPARE) [^`]*<[^`]*)`")
LEGACY_NAMES = re.compile(r"step-NN|group-N|\bstep plans?\b|\b(?:each|every|per|this|the) step\b|\b(?:each|every|per|this) group\b", re.IGNORECASE)
LEGACY_NAMES_ALLOWED_IN: frozenset[str] = frozenset({"skills/stage-loop/SKILL.md", "skills/status/SKILL.md"})
SMELL_CATALOGUE_DIR: str = "skills/smells/"


def frontmatter_of(path: Path) -> dict[str, str | list[str]]:
    block: str = path.read_text().split("---\n")[1]
    fields: dict[str, str | list[str]] = {}
    current_list: list[str] | None = None
    for line in block.splitlines():
        if line.startswith("  - ") and current_list is not None:
            current_list.append(line.removeprefix("  - ").strip())
        elif ":" in line and not line.startswith(" "):
            key, value = line.split(":", 1)
            current_list = [] if not value.strip() else None
            fields[key] = current_list if current_list is not None else value.strip()
    return fields


def plugin_markdown_files() -> list[Path]:
    roots: list[Path] = [AGENTS_DIR, SKILLS_DIR, PLUGIN_ROOT / "docs"]
    return [PLUGIN_ROOT / "README.md", *sorted(path for root in roots for path in root.rglob("*.md"))]


def section_of(text: str, heading: str) -> str:
    return text.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0]


def first_column_cells(table_section: str) -> list[str]:
    rows: list[str] = [line for line in table_section.splitlines() if line.startswith("| ") and not line.startswith("|---")]
    return [row.split("|")[1].strip() for row in rows[1:]]


AGENT_FILES: list[Path] = sorted(AGENTS_DIR.glob("*.md"))
AGENT_NAMES: frozenset[str] = frozenset(path.stem for path in AGENT_FILES)
SKILL_NAMES: frozenset[str] = frozenset(path.parent.name for path in SKILLS_DIR.glob("*/SKILL.md"))


@pytest.mark.parametrize("agent_file", AGENT_FILES, ids=lambda path: path.stem)
def test_agent_frontmatter_names_its_file_a_known_model_and_existing_skills(agent_file: Path):
    fields = frontmatter_of(agent_file)
    assert fields["name"] == agent_file.stem
    assert fields["model"] in KNOWN_MODELS
    assert set(fields.get("skills", [])) <= SKILL_NAMES


@pytest.mark.parametrize("skill_name", sorted(SKILL_NAMES))
def test_skill_frontmatter_names_its_folder_and_has_a_description(skill_name: str):
    fields = frontmatter_of(SKILLS_DIR / skill_name / "SKILL.md")
    assert fields["name"] == skill_name
    assert fields["description"]


@pytest.mark.parametrize("markdown_file", plugin_markdown_files(), ids=lambda path: str(path.relative_to(PLUGIN_ROOT)))
def test_every_codewright_name_in_the_prose_is_an_agent_or_a_skill(markdown_file: Path):
    referenced: set[str] = set(PLUGIN_NAME_REFERENCE.findall(markdown_file.read_text()))
    assert referenced <= AGENT_NAMES | SKILL_NAMES


@pytest.mark.parametrize("markdown_file", plugin_markdown_files(), ids=lambda path: str(path.relative_to(PLUGIN_ROOT)))
def test_every_relative_link_points_to_an_existing_file(markdown_file: Path):
    targets: list[str] = [first or second for first, second in MARKDOWN_LINK.findall(markdown_file.read_text())]
    relative_paths: list[str] = [target.split("#")[0] for target in targets if not re.match(r"[a-z]+:|#", target)]
    missing: list[str] = [path for path in relative_paths if path and not (markdown_file.parent / path).exists()]
    assert missing == []


@pytest.mark.parametrize("markdown_file", plugin_markdown_files(), ids=lambda path: str(path.relative_to(PLUGIN_ROOT)))
def test_no_prose_uses_the_names_before_the_milestone_and_change_rename(markdown_file: Path):
    relative_path: str = str(markdown_file.relative_to(PLUGIN_ROOT))
    if relative_path in LEGACY_NAMES_ALLOWED_IN or relative_path.startswith(SMELL_CATALOGUE_DIR):
        return
    assert LEGACY_NAMES.findall(markdown_file.read_text()) == []


def test_every_role_of_the_stages_table_is_an_agent():
    roles: list[str] = [cell.split("`")[1] for cell in re.findall(r"^\| [a-z ]+ \| (`[a-z-]+`[^|]*)\|", STAGE_LOOP.read_text(), re.M)]
    assert roles and set(roles) <= AGENT_NAMES


def test_every_stage_a_profile_runs_is_in_the_stages_table():
    text: str = STAGE_LOOP.read_text()
    stages: set[str] = set(first_column_cells(section_of(text, "Stages")))
    profile_rows: list[str] = [line for line in section_of(text, "Profiles").splitlines() if line.startswith("| `")]
    profile_stages: set[str] = {stage.strip() for row in profile_rows for stage in row.split("|")[3].split(",")}
    assert profile_stages and profile_stages <= stages


def pattern_of_message_template(template: str) -> re.Pattern[str]:
    parts: list[str] = re.split(r"(<[^>]+>)", template)
    return re.compile("".join(r"\S+" if part.startswith("<") else re.escape(part) for part in parts))


def test_every_handback_line_the_roles_use_matches_the_messages_table():
    messages_table: str = section_of(STAGE_LOOP.read_text(), "Messages")
    table_patterns: list[re.Pattern[str]] = [pattern_of_message_template(template) for template in HANDBACK_TEMPLATE.findall(messages_table)]
    sources: list[Path] = [*AGENT_FILES, *SKILLS_DIR.glob("*/SKILL.md")]
    used: set[str] = {line for path in sources for line in HANDBACK_TEMPLATE.findall(path.read_text())}
    unmatched: set[str] = {line for line in used if not any(pattern.fullmatch(line) for pattern in table_patterns)}
    assert used and unmatched == set()


def test_every_hook_command_names_an_existing_script():
    hooks: dict = json.loads((PLUGIN_ROOT / "hooks" / "hooks.json").read_text())["hooks"]
    commands: list[str] = [hook["command"] for entries in hooks.values() for entry in entries for hook in entry["hooks"]]
    scripts: list[str] = [match for command in commands for match in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/(\S+?)\"?(?:\s|$)", command)]
    assert scripts and [script for script in scripts if not (PLUGIN_ROOT / script).exists()] == []
