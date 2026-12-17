"""Verify an R4-bound original, its scientific child, and the announced helper."""
from contextlib import ExitStack, contextmanager
from hashlib import sha256
import json


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


@contextmanager
def observe_authority(state, expected, observer, read_records):
    roles = ("operatorPid", "guardianPid", "pid", "peerPid", "helperPid")
    pids = tuple(expected[field] for field in roles)
    require(all(type(pid) is int and 0 < pid < 2**32 for pid in pids)
            and len(set(pids)) == len(pids), "invalid authority process roles")
    operator_pid, guard_pid, original_pid, peer_pid, helper_pid = pids
    with ExitStack() as stack:
        handles = {pid: stack.enter_context(observer.open(pid)) for pid in pids}

        def inspect():
            processes = observer.sample(handles)
            records = read_records(state, guard_pid)
            require(records == read_records(state, guard_pid)
                    and processes == observer.sample(handles), "unstable R4 view")
            active, acquisition, original_record = (item[0] for item in records)
            row = json.loads(active)
            require(active == acquisition and row["reservation"] == expected["reservation"]
                    and row["milestone"] == "BKL-046" and row["operation"] == expected["operation"],
                    "wrong R4 reservation or operation")
            operator, guard, original, peer, helper = (processes[pid] for pid in pids)
            require(guard["parentPid"] == original["parentPid"] == operator_pid
                    and peer["parentPid"] == original_pid and helper["parentPid"] == peer_pid,
                    "wrong R4 process ancestry")
            b = "creationFiletime"
            require(operator[b] <= guard[b] <= original[b] <= peer[b] <= helper[b]
                    and str(original[b]) == expected["creationFiletime"]
                    and str(peer[b]) == expected["peerCreationFiletime"]
                    and str(helper[b]) == expected["helperCreationFiletime"],
                    "wrong R4 process creation time")
            require(json.loads(original_record)
                    == dict(pid=original_pid, creationFiletime=original[b], callerPid=operator_pid),
                    "wrong R4 original record")
            return processes, records, sha256(active + original_record).hexdigest()

        pinned = inspect()

        def current():
            require(inspect() == pinned, "R4 identity or records changed")
            return pinned[2]

        yield current
