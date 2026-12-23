from dataclasses import dataclass
from pathlib import Path, PurePosixPath


class RequestError(ValueError):
    pass


@dataclass(frozen=True)
class CopyRequest:
    """Paths are relative to the root of the repository."""

    repo: Path
    scratch: Path
    copied: tuple[str, ...]
    deleted: tuple[str, ...]
    linked: tuple[str, ...]


def is_inside_repository(relative: str) -> bool:
    path: PurePosixPath = PurePosixPath(relative)
    return not path.is_absolute() and ".." not in path.parts and path.parts != ()


def exists_or_is_link(path: Path) -> bool:
    return path.exists() or path.is_symlink()


def list_request_problems(request: CopyRequest) -> list[str]:
    named: tuple[str, ...] = (*request.copied, *request.deleted, *request.linked)
    outside: list[str] = [path for path in named if not is_inside_repository(path)]
    if outside:
        return [f"{path}: expected a path relative to the repository root" for path in outside]
    not_files: list[str] = [
        path for path in request.copied if not (request.repo / path).is_file() and not (request.repo / path).is_symlink()
    ]
    still_there: list[str] = [path for path in request.deleted if exists_or_is_link(request.repo / path)]
    missing_links: list[str] = [path for path in request.linked if not (request.repo / path).exists()]
    return [
        *[f"{path}: listed to copy, but it is not a file in the working tree" for path in not_files],
        *[f"{path}: listed as deleted, but it is still in the working tree" for path in still_there],
        *[f"{path}: listed to link, but it does not exist" for path in missing_links],
    ]


def validate_request(request: CopyRequest) -> None:
    problems: list[str] = list_request_problems(request)
    if problems:
        raise RequestError("\n".join(problems))
