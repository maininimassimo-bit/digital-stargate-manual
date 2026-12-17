"""Check the same live R4 record objects and Windows processes for ticket delivery."""
from contextlib import ExitStack
from hashlib import sha256
import json
from uuid import UUID


OPERATION = "BKL046_N11B_COMBINED_WITNESS_NATIVE_001"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def snapshot(custody, state, reservation):
    need(str(UUID(reservation))==reservation,"N11B_TICKET_RESERVATION")
    names = ("active.json",f"{reservation}-acquired.json",f"{reservation}-original.json")
    k = custody["kernel"]()
    with ExitStack() as stack:
        directory = custody["hold_directory"](k, stack, state)
        records = tuple(custody["inspect_record"](k, stack, state/leaf) for leaf in names)
        try:
            (state/f"{reservation}-released.json").lstat()
        except FileNotFoundError:
            pass
        else:
            raise ValueError("N11B_TICKET_RELEASE_EXISTS")
        need(len({key for key, _ in records})==3,"N11B_TICKET_RECORD_ALIAS")
        return custody["identity"](k,directory),records


def verifier(*, baseline, current, frame, parent, child, child_identity, guardian_alive):
    """The frame originates from the launcher-authenticated R4 pipe."""
    _, records = baseline
    active, acquired, original = [raw for _, raw in records]
    row = json.loads(active)
    owner = json.loads(original)
    expected = dict(pid=frame["pid"],callerPid=frame["callerPid"],
                    creationFiletime=int(frame["creationFiletime"]))
    need(row["protocol"]=="DSG_PI_SERIAL_V1" and row["milestone"]=="BKL-046" and
         row["operation"]==OPERATION and frame["operation"]==OPERATION and
         row["reservation"]==frame["reservation"],"N11B_TICKET_R4_SCOPE")
    need(acquired==active and sha256(active).hexdigest()==frame["activeSha256"] and
         sha256(original).hexdigest()==frame["originalSha256"] and owner==expected,
         "N11B_TICKET_R4_BYTES")
    owner_identity = dict(pid=owner["pid"],creationFiletime=str(owner["creationFiletime"]))
    need(child_identity["pid"] not in (owner["pid"],owner["callerPid"],row["coordinatorPid"]) and
         int(child_identity["creationFiletime"])>=owner["creationFiletime"],"N11B_TICKET_CHILD_SCOPE")

    def live(facts, identity):
        need(facts["exited"] is False and all(facts.get(k)==v for k,v in identity.items()),
             "N11B_TICKET_ORIGINAL_HANDLE")

    def verify():
        need(guardian_alive(),"N11B_TICKET_GUARDIAN_GONE")
        need(current()==baseline,"N11B_TICKET_REGISTRY_CHANGED")
        live(parent(),owner_identity)
        live(child(),child_identity)
        need(guardian_alive(),"N11B_TICKET_GUARDIAN_GONE")

    return verify