import json
import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
from pathlib import Path

PLUGIN_PREFIX = "codewright:"
LEAD_ROLE = "lead"
META_SUFFIX = ".meta.json"
UTF8 = "utf-8"
TRANSCRIPTS_KEPT_IN_MEMORY = 2
AGENT_SETTING: re.Pattern[str] = re.compile(r'"agentSetting":\s*"codewright:')


class NoTranscriptError(RuntimeError):
    pass


@dataclass(frozen=True)
class Transcript:
    role: str
    path: Path


def find_session_transcripts(config_folder: Path, session_id: str) -> list[Transcript]:
    lead_path: Path | None = next(config_folder.glob(f"projects/*/{session_id}.jsonl"), None)
    if lead_path is None:
        raise NoTranscriptError(f"no transcript of session {session_id} under {config_folder}")
    return list_session_transcripts(lead_path)


def list_session_transcripts(lead_path: Path) -> list[Transcript]:
    transcripts: list[Transcript] = [Transcript(LEAD_ROLE, lead_path)]
    for meta_path in sorted(lead_path.with_suffix("").glob(f"subagents/*{META_SUFFIX}")):
        agent_type: str = json.loads(meta_path.read_text(encoding=UTF8)).get("agentType", "")
        path: Path = meta_path.with_name(meta_path.name.removesuffix(META_SUFFIX) + ".jsonl")
        if agent_type.startswith(PLUGIN_PREFIX) and path.is_file():
            transcripts.append(Transcript(agent_type.removeprefix(PLUGIN_PREFIX), path))
    return transcripts


def is_codewright_session(lead_path: Path) -> bool:
    """A resumed session may not record the agent it runs as, but its roles still show it."""
    if any(transcript.role != LEAD_ROLE for transcript in list_session_transcripts(lead_path)):
        return True
    with lead_path.open(encoding=UTF8) as lines:
        return any(AGENT_SETTING.search(line) for line in lines)


def find_project_transcripts(config_folder: Path, session_id: str) -> list[Transcript]:
    """Those of every codewright session kept in the same project folder as the given one."""
    current: Transcript = find_session_transcripts(config_folder, session_id)[0]
    in_folder: list[Path] = sorted(current.path.parent.glob("*.jsonl"))
    lead_paths: list[Path] = [path for path in in_folder if path == current.path or is_codewright_session(path)]
    return [transcript for path in lead_paths for transcript in list_session_transcripts(path)]


def parse_moment(timestamp: str) -> datetime:
    return datetime.fromisoformat(timestamp.replace("Z", "+00:00"))


def parse_moment_with_offset(text: str) -> datetime:
    moment: datetime = parse_moment(text)
    return moment if moment.tzinfo else moment.astimezone()


def read_messages(path: Path, seen: set[str] | None = None) -> Iterator[dict]:
    """Skips the entries in `seen` and adds the others to it: a resumed or copied session repeats earlier entries."""
    seen = set() if seen is None else seen
    for entry in load_messages(path):
        if entry["uuid"] not in seen:
            seen.add(entry["uuid"])
            yield entry


@lru_cache(maxsize=TRANSCRIPTS_KEPT_IN_MEMORY)
def load_messages(path: Path) -> list[dict]:
    messages: list[dict] = []
    with path.open(encoding=UTF8) as lines:
        for line in lines:
            try:
                entry: dict = json.loads(line)
            except json.JSONDecodeError:
                continue
            if entry.get("type") in ("user", "assistant") and "timestamp" in entry:
                messages.append(entry)
    return messages


def list_blocks(entry: dict, block_type: str) -> list[dict]:
    content: str | list = entry["message"].get("content") or []
    if isinstance(content, str):
        return []
    return [block for block in content if isinstance(block, dict) and block.get("type") == block_type]
