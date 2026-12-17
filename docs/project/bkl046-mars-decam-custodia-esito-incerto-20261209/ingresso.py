"""Pass the FD3-bound continuation to the parent with recovery custody."""

import sys

from barriera import bind_original
from custode import execute


def run_original(subject_sha256, *, create_attempt):
    continuation = bind_original(subject_sha256)
    attempt = create_attempt(source=sys.stdin.buffer, sink=sys.stdout.buffer)
    return execute(attempt, continuation, subject_sha256)
