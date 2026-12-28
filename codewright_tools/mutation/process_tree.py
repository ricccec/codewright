import os
import signal
import subprocess


def list_child_pids(pid: int) -> list[int]:
    listing: str = subprocess.run(["pgrep", "-P", str(pid)], capture_output=True, text=True).stdout
    return [int(line) for line in listing.split()]


def kill_process_tree(pid: int) -> None:
    children: list[int] = list_child_pids(pid)
    try:
        os.kill(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    for child in children:
        kill_process_tree(child)
