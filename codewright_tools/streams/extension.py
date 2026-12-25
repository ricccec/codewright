import dataclasses

from codewright_tools.streams.opening import list_overlaps_with_other_streams
from codewright_tools.streams.registry import Stream, StreamError, write_record
from codewright_tools.streams.touched_paths import normalize_touched_path


def extend_stream(stream: Stream, added_paths: list[str]) -> Stream:
    added: list[str] = [normalize_touched_path(path) for path in added_paths]
    extended: Stream = dataclasses.replace(stream, touches=(*stream.touches, *added))
    overlaps: list[str] = list_overlaps_with_other_streams(extended)
    if overlaps:
        raise StreamError("\n".join(overlaps))
    write_record(extended)
    return extended
