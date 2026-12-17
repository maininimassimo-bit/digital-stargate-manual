"""Fixture commands for R4, peer observation and Windows process identity."""

import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from osserva import OPERATION, _observe_existing, r4, reads, session_of


def replica(path):
    state = Path(path)
    if (state.parent.parent != Path("O:/") or not state.parent.name.startswith("decam-r4-firmato-")
            or state.name != "replica" or state.parent.resolve(strict=True) != state.parent):
        raise ValueError("DECAM_TEST_REPLICA_ONLY")
    return state


if __name__ == "__main__":
    verb = sys.argv[1]
    if verb == "guardian":
        state = replica(sys.argv[2])
        if state.exists():
            raise ValueError("DECAM_TEST_REPLICA_EXISTS")
        raise SystemExit(r4.serve("BKL-046", OPERATION, state=state))
    if verb == "identity":
        pid = int(sys.argv[2])
        inspector = reads.ProcessObservers(r4.toolhelp)
        with inspector.open(pid) as handle:
            row = inspector.sample({pid: handle})[pid]
            if row["parentPid"] != os.getppid():
                raise ValueError("DECAM_TEST_PEER_CALLER")
            print(json.dumps(dict(pid=pid, session=session_of(pid),
                                  creationFiletime=str(row["creationFiletime"]))))
    elif verb == "observe":
        binding = json.loads(sys.stdin.buffer.read(8193))
        state = replica(binding.pop("state"))
        with _observe_existing(state, parent_pid=binding["scope"]["originalParentPid"], **binding) as observe:
            print(json.dumps(observe()))
    else:
        raise ValueError("DECAM_TEST_COMMAND")
