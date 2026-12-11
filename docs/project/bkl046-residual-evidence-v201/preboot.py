"""Keep one R4 process generation from boot through helper exit."""
from contextlib import ExitStack, contextmanager
from hashlib import sha256
import json


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


@contextmanager
def observe(state, expected, observer, read_records, handle_facts):
    operator, guardian, original, peer = (expected[key] for key in ("operatorPid", "guardianPid", "pid", "peerPid"))
    pids = (operator, guardian, original, peer)
    require(all(type(pid) is int and pid > 0 for pid in pids) and len(set(pids)) == 4, "invalid original process roles")
    with ExitStack() as stack:
        handles = {pid: stack.enter_context(observer.open(pid)) for pid in pids}

        def sample():
            facts = observer.sample(handles)
            records = read_records(state, guardian)
            require(facts == observer.sample(handles) and records == read_records(state, guardian),
                    "original authority changed during observation")
            return facts, records

        pinned = sample()
        facts, records = pinned
        active, acquired, record = (item[0] for item in records)
        value = json.loads(active)
        require(active == acquired and value["milestone"] == "BKL-046"
                and value["operation"] == expected["operation"] and value["reservation"] == expected["reservation"],
                "original R4 operation differs")
        born = "creationFiletime"
        require(facts[guardian]["parentPid"] == facts[original]["parentPid"] == operator
                and facts[peer]["parentPid"] == original
                and facts[operator][born] <= facts[guardian][born] <= facts[original][born] <= facts[peer][born]
                and str(facts[original][born]) == expected["creationFiletime"]
                and str(facts[peer][born]) == expected["peerCreationFiletime"]
                and json.loads(record) == dict(pid=original, creationFiletime=facts[original][born], callerPid=operator),
                "original R4 ancestry or record differs")
        generation = sha256(active + record).hexdigest()
        helper = None
        exit_pin = None

        def current():
            require(sample() == pinned, "original R4 identity or records changed")
            if helper is not None:
                pid, handle, helper_pin = helper
                require(observer.sample({pid: handle})[pid] == helper_pin, "helper identity changed")
            return generation

        def attach(pid, birth):
            nonlocal helper
            require(helper is None and type(pid) is int and pid > 0 and pid not in handles,
                    "helper already bound or invalid")
            current()
            handle = stack.enter_context(observer.open(pid))
            found = observer.sample({pid: handle})[pid]
            require(found["parentPid"] == peer and str(found[born]) == birth and found[born] >= facts[peer][born],
                    "helper does not belong to the original scientific process")
            helper = (pid, handle, found)
            return current()

        def after_exit():
            nonlocal exit_pin
            require(helper is not None, "no observed helper")
            pid, handle, helper_pin = helper
            exit_facts = handle_facts(handle)
            require(exit_facts["pid"] == pid and exit_facts[born] == str(helper_pin[born])
                    and exit_facts["exited"] is True and exit_facts["exitCode"] == 0,
                    "original helper exit not verified")
            require(sample() == pinned and exit_facts == handle_facts(handle)
                    and (exit_pin is None or exit_facts == exit_pin), "terminal R4 authority changed")
            exit_pin = exit_facts.copy()
            return generation

        yield current, attach, after_exit
