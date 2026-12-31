import argparse
import os
from pathlib import Path

SESSION_VARIABLE = "CLAUDE_CODE_SESSION_ID"
CONFIG_FOLDER_VARIABLE = "CLAUDE_CONFIG_DIR"
DEFAULT_CONFIG_FOLDER = Path.home() / ".claude"


def add_session_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--session", default=os.environ.get(SESSION_VARIABLE, ""), help="default: the current session")


def find_config_folder() -> Path:
    return Path(os.environ.get(CONFIG_FOLDER_VARIABLE) or DEFAULT_CONFIG_FOLDER)
