"""Use the assembled parent with a WinForms witness and replica R4 only."""
import base64
from hashlib import sha256
import json
import msvcrt
import os
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import read_registry as registry
from archive_readback import valid_ids
from lease_witness import LeaseWitness
from native_parent import NativeParent, OriginalChild
from owned_window import creation, get_current_process
from parent_channel import action_reader, serve
from startup_intent import read_exact

root, numerical, node, trust, state = map(Path, sys.argv[1:6])
node_pin, trust_pin = sys.argv[6:]
assert state.name == "state-replica" and state.parent == root.parent == numerical.parent
registry.load("guardian_binding.py")
collector = registry.load("collect_guardian_binding.py")
toolhelp = collector.coordinator_module().toolhelp
ps = Path("C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe")
fixture = (here / "testimone-avvio.ps1").read_text(encoding="utf-8")


def make(folder, bound, live, authorize):
    marker = "DSG_BKL046_IGAPS_TERMINAL_V1 " + " ".join(bound[k] for k in
        ("requestId", "reservation", "subjectSha256", "admissionBindingSha256")) + " " + "c" * 64

    def spawn(path):
        assert path == folder / "native.js" and (folder / "startup-launch-claim.json").is_file()
        ready = str(folder / "witness-ready").replace("'", "''")
        mode = " -Ambiguous" if root.parent.name == "ambiguous" else ""
        code = "& {\n" + fixture + "\n} -Marker '" + marker + "' -Ready '" + ready + "'" + mode
        packet = base64.b64encode(code.encode("utf-16-le")).decode("ascii")
        child = OriginalChild()
        child.launch(ps, sha256(ps.read_bytes()).hexdigest(),
                     ["-NoProfile", "-NonInteractive", "-EncodedCommand", packet], no_console=True)
        return child

    return NativeParent(folder, bound, live, authorize, spawn)


with os.fdopen(3, "wb", buffering=0) as fd:
    msvcrt.setmode(fd.fileno(), os.O_BINARY)
    fd.write(f"{os.getpid()} {creation(get_current_process())}\n".encode("ascii"))


def session(binding):
    original = binding["originalParent"]
    examined = dict(binding, pid=original["pid"], creationFiletime=original["creationFiletime"])
    return LeaseWitness(state, examined, collector, collector.ProcessObservers(toolhelp))


helper = here / "verify_parent_action.cjs"
read = action_reader(node, helper, node_pin, sha256(helper.read_bytes()).hexdigest(), trust, trust_pin)
serve(sys.stdin.buffer.readline, lambda result: print(json.dumps(result), flush=True),
      read, session, make, root,
      read_seal=lambda bound: read_exact(numerical / bound["requestId"] / "numerical-seal.json", 4096),
      verify_archive=lambda _, claim: {k: claim[k] for k in ("receiptSha256", "archiveSha256")} |
      {"copiesVerified": 2}, validate_ids=valid_ids)
