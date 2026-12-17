"""Copy/check the existing isolated R4 fixture and add observation of its terminal bytes."""
from hashlib import sha256
import json
from pathlib import Path
import sys

FIXTURE = Path("O:/BKL046-MARS-ZTF-Catena-R4-Terminale-NTFS-v2-20261206")
MANIFEST_PIN = "12809e7e9a2600e1c6392b54a51c0189380cb34a8e905adb1443d9072f30f8e8"
HARNESS_PIN = "ce13cc531da1d174a206fa6468c584e37ef85d06e9832502041360d870d518ac"


def replace_once(raw, old, new):
    if raw.count(old) != 1:
        raise ValueError("Observation seam missing or ambiguous")
    return raw.replace(old, new)


def main(root):
    root.mkdir()
    manifest = (FIXTURE / "manifest.json").read_bytes()
    if sha256(manifest).hexdigest() != MANIFEST_PIN:
        raise ValueError("The fixture manifest differs")
    for entry in json.loads(manifest)["files"]:
        path = FIXTURE / entry["name"]
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != entry["sha256"] or len(raw) != entry["bytes"]:
            raise ValueError(f"Replica source differs: {path.name}")
        if path.name == "collauda.py":
            if sha256(raw).hexdigest() != HARNESS_PIN:
                raise ValueError("The fixture harness differs")
            raw = instrument(raw.replace(b"\r\n", b"\n"))
        (root / path.name).write_bytes(raw)
    (root / "review_replica.py").write_bytes(Path(__file__).with_name("review_replica.py").read_bytes())


def instrument(raw):
    raw = replace_once(raw, b'    raw=read(HERE/"catena.py",CHAIN_PIN)',
        b'''    raw=read(HERE/"catena.py",CHAIN_PIN)
    old=b'BKL046-MARS-ZTF-ingressi-codificati-20261204'
    if raw.count(old)!=1:
        raise ValueError("Pinned fixture input seam differs")
    raw=raw.replace(old,old+b'-r2')
    peer_anchor=b'                    bound_reader=json.loads(child.stdout)'
    if raw.count(peer_anchor)!=1:
        raise ValueError("Pinned peer observation seam differs")
    raw=raw.replace(peer_anchor,peer_anchor+b'\\n                    observed_terminal["peer"] = {"pid": proc.pid, "creation": str(filetime)}')''')
    raw = replace_once(raw, b"    module.replica_admission=binding",
        b"""    observed = {}
    class ObservedExchange(module.terminal_exchange["TerminalExchange"]):
        def run(self):
            outcome = super().run()
            if self.transcript is not None:
                observed["transcript"] = self.transcript.decode("ascii")
            return outcome
    module.terminal_exchange["TerminalExchange"] = ObservedExchange
    module.observed_terminal = observed
    module.replica_admission=binding""")
    raw = replace_once(raw, b'    return module\n',
        b"""    import_pinned = module.import_pinned
    def read_fixture_source(name, args):
        value = import_pinned(name, args)
        if name == "xisf":
            value["ROOT"] = Path("U:/coordinatore-r4-bkl046")
        return value
    module.import_pinned = read_fixture_source
    return module\n""")
    raw = replace_once(raw, b'        print(json.dumps(actual,sort_keys=True),flush=True)',
        b'''        actual["transcriptForReplicaReview"] = chain.observed_terminal.get("transcript") if actual["reader"] else None
        actual["peerForReplicaReview"] = chain.observed_terminal.get("peer") if actual["reader"] else None
        print(json.dumps(actual,sort_keys=True),flush=True)''')
    return replace_once(raw, b'                answers[case]={"terminal":result["terminal"],"exitCode":proc.returncode,',
        b'''                helper = HERE / "review_replica.py"
                namespace = {"__file__": str(helper), "__name__": "replica_review"}
                exec(compile(helper.read_bytes(), str(helper), "exec"), namespace)
                run_case = namespace["run_case"]
                assessment = run_case(result["transcriptForReplicaReview"], reservation=guard.reservation,
                    actual_pid=(result["peerForReplicaReview"] or {}).get("pid"),
                    actual_creation=(result["peerForReplicaReview"] or {}).get("creation"), reader_verified=verified is not None,
                    exit_code=proc.returncode, release_verified=permitted)
                expected_review = ("NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW" if case == "normal" else
                                   "INCONCLUSIVE_NATIVE_CUSTODY_INCOMPLETE" if case == "nonZeroExit" else
                                   "INCONCLUSIVE_NO_NATIVE_RECEIPT")
                if assessment["result"] != expected_review:
                    raise ValueError("Unexpected replica review outcome: " + case)
                answers[case]={"terminal":result["terminal"],"exitCode":proc.returncode,"offlineReview":assessment,''')
    # The injected review runs after the original release decision in the isolated registry.


if __name__ == "__main__":
    main(Path(sys.argv[1]))
