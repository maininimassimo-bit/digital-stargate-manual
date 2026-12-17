"""Pass the FD3-bound continuation to the attempt on the original pipes."""

import sys

from barriera import bind_original


def run_original(subject_sha256, *, create_attempt):
    """The reviewed package retains the attempt in its factory."""
    continuation=bind_original(subject_sha256)
    attempt=create_attempt(source=sys.stdin.buffer,sink=sys.stdout.buffer)
    return attempt.run(**continuation)
