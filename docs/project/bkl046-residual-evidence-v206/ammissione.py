"""Read live R4 evidence held for the one original parent."""
from contextlib import ExitStack, contextmanager
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
PINS = {
    "CURRENT.json": "da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd",
    "MANIFEST-R4.json": "61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150",
    "coordinator.py": "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335",
}
OPERATION = "BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def installed_state(read_stable):
    records = {}
    for leaf, pin in PINS.items():
        raw, _ = read_stable(ROOT / leaf, limit=65536)
        require(sha256(raw).hexdigest() == pin, "installed R4 changed: " + leaf)
        records[leaf] = raw
    current = json.loads(records["CURRENT.json"])
    state = ROOT / "state"
    require(current["protocol"] == "DSG_PI_COMMON_COORDINATION_R4"
            and current["identityProtocol"] == "DSG_PARENT_IDENTITY_FD3_V2"
            and current["state"] == "COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS"
            and Path(current["root"]) == ROOT and Path(current["sharedState"]) == state
            and current["manifestSha256"] == PINS["MANIFEST-R4.json"],
            "installed R4 descriptor differs")
    return state


@contextmanager
def observe_bound(state, expected, observer, read_records):
    """Pin the original operator, guardian, and parent before any scientific child exists."""
    roles = ("operatorPid", "guardianPid", "parentPid")
    pids = tuple(expected[name] for name in roles)
    require(all(type(pid) is int and 0 < pid < 2**32 for pid in pids) and len(set(pids)) == 3,
            "invalid launch process roles")
    operator, guardian, parent = pids
    with ExitStack() as stack:
        handles = {pid: stack.enter_context(observer.open(pid)) for pid in pids}

        def inspect():
            facts = observer.sample(handles)
            records = read_records(state, guardian)
            require(facts == observer.sample(handles) and records == read_records(state, guardian),
                    "live admission changed while reading")
            active, acquired, original = (item[0] for item in records)
            reservation = json.loads(active)
            require(active == acquired and reservation["reservation"] == expected["reservation"]
                    and reservation["operation"] == expected["operation"] and reservation["milestone"] == "BKL-046",
                    "live admission scope differs")
            born = "creationFiletime"
            require(facts[guardian]["parentPid"] == facts[parent]["parentPid"] == operator
                    and facts[operator][born] <= facts[guardian][born] <= facts[parent][born]
                    and str(facts[guardian][born]) == expected["guardianCreationFiletime"]
                    and str(facts[parent][born]) == expected["parentCreationFiletime"],
                    "live admission process identity differs")
            require(json.loads(original) == dict(pid=parent, callerPid=operator, creationFiletime=facts[parent][born]),
                    "live admission original record differs")
            return facts, records

        pinned = inspect()

        def current():
            require(inspect() == pinned, "live admission bytes or identities changed")
            return {key: expected[key] for key in ("reservation", "operation", "parentPid", "parentCreationFiletime")}

        yield current


@contextmanager
def canonical_authority(expected, observer, read_records, read_stable):
    require(expected["operation"] == OPERATION, "canonical operation differs")
    state = installed_state(read_stable)
    with observe_bound(state, dict(expected), observer, read_records) as pinned:
        def current():
            require(installed_state(read_stable) == state, "canonical R4 moved")
            return dict(pinned(), canonicalR4=True)
        yield current
