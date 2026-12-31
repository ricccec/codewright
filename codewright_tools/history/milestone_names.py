"""Which milestone a role worked on, read from the names of the reports and plans it hands back."""

import json
import re
from dataclasses import dataclass

from codewright_tools.streams.registry import MILESTONE_NUMBER_PATTERN, normalize_milestone
from codewright_tools.timing.transcripts import Transcript, list_blocks, read_messages

ARTIFACT_NAME: re.Pattern[str] = re.compile(
    rf"\b(?:stage-(\d+)-)?(?:milestone|step)-({MILESTONE_NUMBER_PATTERN})(?![A-Za-z0-9])[\w-]*-(?:report|plan)\.md"
)
STAGED_NAME: re.Pattern[str] = re.compile(rf"(?:stage-(\d+)-)?({MILESTONE_NUMBER_PATTERN})")
HANDBACK: re.Pattern[str] = re.compile(r"\b(?:READY|HOLD|NOTHING TO PREPARE)\b")


@dataclass(frozen=True)
class MilestoneName:
    """`plan_stage` is set only where a master plan numbers its milestones anew in each of its stages."""

    milestone: str
    plan_stage: int | None = None

    def __str__(self) -> str:
        return self.milestone if self.plan_stage is None else f"stage-{self.plan_stage}-{self.milestone}"


def parse_milestone_name(text: str) -> MilestoneName:
    """Reads what `str` writes: "5", or "stage-3-5" for milestone 5 of stage 3."""
    match: re.Match[str] | None = STAGED_NAME.fullmatch(text)
    if match is None:
        raise ValueError(f"{text}: expected a milestone such as 4 or 31b, or stage-3-4 for one of a plan's stages")
    return MilestoneName(normalize_milestone(match[2]), int(match[1]) if match[1] else None)


def list_written_texts(entry: dict) -> list[str]:
    texts: list[str] = [block["text"] for block in list_blocks(entry, "text")]
    inputs: list[str] = [json.dumps(block["input"], ensure_ascii=False) for block in list_blocks(entry, "tool_use")]
    return texts + inputs


def find_reported_milestone(role: Transcript) -> MilestoneName | None:
    """The one in its last hand-back, or in the last artifact it named when it handed nothing back."""
    last_named: tuple[str, str] | None = None
    last_handed_back: tuple[str, str] | None = None
    for entry in read_messages(role.path):
        if entry["type"] != "assistant":
            continue
        for text in list_written_texts(entry):
            if names := ARTIFACT_NAME.findall(text):
                last_named = names[-1]
                last_handed_back = names[-1] if HANDBACK.search(text) else last_handed_back
    chosen: tuple[str, str] | None = last_handed_back or last_named
    if chosen is None:
        return None
    plan_stage, milestone = chosen
    return MilestoneName(normalize_milestone(milestone), int(plan_stage) if plan_stage else None)
