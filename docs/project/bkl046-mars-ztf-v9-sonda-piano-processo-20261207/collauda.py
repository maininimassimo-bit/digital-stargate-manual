"""Exercise the real orientation subprocess while isolating the R4 witness lease."""
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

evidence = Path(__file__).parent
bank = evidence.parent/"BKL046-MARS-ZTF-V9-Orientation-Plan-Bridge-20261207"
probe,launcher = bank/"probe",bank/"launcher"
runtime = Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe")
canonical = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
pins = {
    "orientation_layout.py": "086d0c64c3992a312b39c078b8a3ee86e41b0c2b74afc32cc8b74f575bf41cd1",
    "emetti_piano.py": "208c2b9ab2dd0415a0262c4deb1e4f18b82c4745d8882c35227daec62f352910",
    "collauda-uscita.py": "055708932b559a03d1fffe30373dfc55d8a6aecd379d0f186e0f7d3125e5676c",
    "dist.json": "0cb5ec932eb94ddd789bea531b3b677f000af5ef47cfe362bc340a3cbe87c735",
    "coordinator.py": "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335",
    "python.exe": "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d",
}


def h(raw):
    return sha256(raw).hexdigest()


def read(path):
    raw = path.read_bytes()
    if h(raw)!=pins[path.name]:
        raise ValueError(f"{path.name} pin differs")
    return raw


read(runtime)
read(launcher/"orientation_layout.py")
read(launcher/"emetti_piano.py")
distribution_bytes = read(probe/"dist.json")
runner = probe/"collauda-uscita.py"
source = read(runner).decode("utf-8-sig")
head, boundary, _ = source.partition('\nif len(sys.argv)==2 and sys.argv[1]=="observer":')
hook = '                assert _derive_layout(work=work,state=state,policy_raw=raw,policy_sha256=h(raw))==(layout,evidence)'
if not boundary or head.count(hook)!=1:
    raise ValueError("Frozen test hook boundary differs")
report = {}


def run_child(dist,work,policy,policy_pin,wire):
    frame = wire(dict(work=str(work),policyRaw=b64encode(policy).decode("ascii"),policySha256=policy_pin))
    return subprocess.run([str(runtime),"-I","-S","-B",str(dist/"verifica-layout-cli.py")],input=frame,
                         capture_output=True,timeout=10,creationflags=subprocess.CREATE_NO_WINDOW)


def verify_entry(work,state,raw,layout,pins_read):
    # Load the scientific verifier in a clean process because its module names overlap the probe's modules.
    payload = dict(realDistribution=str(work.parent/"production-dist"),replicaDistribution=str(work.parent/"replica-dist"),
                   probeWork=str(work),policyRaw=b64encode(raw).decode("ascii"),
                   layout=b64encode(layout).decode("ascii"),evidence=pins_read)
    fixture = json.dumps(payload).encode()
    completed = subprocess.run([str(runtime),"-I","-S","-B",str(Path(__file__)),"child"],
                               input=fixture,capture_output=True,timeout=30)
    if completed.returncode!=0 or completed.stderr:
        raise RuntimeError(completed.stderr.decode(errors="replace"))
    report.update(json.loads(completed.stdout))


def check_distributions():
    from base64 import b64decode
    sys.path.insert(0,str(launcher))
    from conferma import wire
    from emetti_piano import issue_science_plan
    from orientation_layout import read_native_orientation,reviewed_probe_layout
    data = json.loads(sys.stdin.buffer.read(16385))
    production,replica = (Path(data[name]) for name in ("realDistribution","replicaDistribution"))
    work = Path(data["probeWork"])
    policy = b64decode(data["policyRaw"],validate=True)
    layout = b64decode(data["layout"],validate=True)
    evidence = data["evidence"]
    reservation = evidence["reservation"]
    canonical_records = [canonical/"state"/f"{reservation}-{role}.json" for role in ("acquired","original","released")]
    if any(p.exists() for p in canonical_records):
        raise ValueError("Fixture reservation collides with canonical records")
    approved = dict(approved_layout_sha256=h(layout),approved_evidence_sha256=h(wire(evidence)))
    pinned_production = h(distribution_bytes)
    replica_pin = h((replica/"dist.json").read_bytes())

    def options(dist,digest):
        return dict(distribution=dist,distribution_sha256=digest,probe_work=work,policy_raw=policy,
                    policy_sha256=h(policy))

    checked = reviewed_probe_layout(lambda:read_native_orientation(**options(replica,replica_pin)),**approved)
    if checked!=(layout,evidence):
        raise ValueError("Independent isolated child disagrees")
    child = run_child(production,work,policy,h(policy),wire)
    expected_leaf = f"{reservation}-acquired.json".encode()
    if child.returncode==0 or child.stdout or expected_leaf not in child.stderr or b"FileNotFoundError" not in child.stderr:
        raise ValueError("Canonical child did not refuse the absent reservation")

    def refuse(fn,reason):
        try:
            fn()
        except ValueError as exc:
            if str(exc)==reason:
                return
            raise
        raise ValueError("Unexpected acceptance")

    refuse(lambda:read_native_orientation(**options(replica,pinned_production)),"ZTF_SCIENCE_ORIENTATION_MANIFEST")
    invoked = []
    def never():
        invoked.append(True)
        raise AssertionError("Signer read after rejected canonical proof")

    from types import SimpleNamespace
    refuse(lambda:issue_science_plan(probe_distribution=production,probe_distribution_sha256=pinned_production,
            probe_work=work,probe_policy_raw=policy,probe_policy_sha256=h(policy),read_sealed=never,
            authority=SimpleNamespace(read=never),**approved),"ZTF_SCIENCE_ORIENTATION_VERIFIER")
    if invoked:
        raise ValueError("Protected key path was invoked")
    extra = production/"unmanifested.json"
    try:
        extra.write_bytes(b"{}")
        refuse(lambda:read_native_orientation(**options(production,pinned_production)),"ZTF_SCIENCE_ORIENTATION_MEMBERS")
    finally:
        extra.unlink()
    if any(p.exists() for p in canonical_records):
        raise ValueError("Canonical fixture records appeared")
    print(json.dumps(dict(realIsolatedVerifierChild=True, replicaLayoutAndEvidenceMatchedExactly=True,
        fixtureDistributionRejectedByProductionDigest=True, productionRefusedMissingCanonicalReservation=True,
        extraDistributionMemberRejected=True, sealedProductionReads=len(invoked), canonicalWrites=False,
        scienceAdmission=False,pixInsightStarted=False,nativeExecutions=0,scientificClosures=0)))


def stage(path,state):
    path.mkdir()
    manifest = json.loads(distribution_bytes)
    for row in manifest["files"]:
        data = (probe/row["file"]).read_bytes()
        if len(data)!=row["bytes"] or h(data)!=row["sha256"]:
            raise ValueError("Distribution source member changed")
        if state is not None and row["file"]=="verifica-layout-cli.py":
            # The only fixture modification is at the child boundary. Reuse the exact evidence verifier.
            text = data.decode()
            before = "from orientamento_al_piano import derive_native_layout"
            after = "from orientamento_al_piano import _derive_layout\n" + (
                f"def derive_native_layout(**kw): return _derive_layout(state={str(state)!r}, **kw)")
            if text.count(before)!=1:
                raise ValueError("Fixture CLI boundary differs")
            data = text.replace(before,after).encode()
            row.update(bytes=len(data),sha256=h(data))
        (path/row["file"]).write_bytes(data)
    updated = (json.dumps(manifest,sort_keys=True,indent=2)+"\n").encode()
    (path/"dist.json").write_bytes(distribution_bytes if state is None else updated)


if len(sys.argv)==2 and sys.argv[1]=="child":
    check_distributions()
else:
    with TemporaryDirectory(prefix="orientation-plan-child-",dir=evidence) as temp:
        witness = Path(temp)/"witness"
        shutil.copytree(probe,witness)
        witness_runner = witness/runner.name
        if read(witness_runner)!=read(runner):
            raise ValueError("Isolated fixture test differs")
        context = {"__file__":str(witness_runner),"verify_entry":verify_entry}
        exec(compile(head.replace(hook,hook+"\n                verify_entry(work,state,raw,layout,evidence)"),str(witness_runner),"exec"),context)
        scratch = witness/"work"
        scratch.mkdir()
        stage(scratch/"production-dist",None)
        stage(scratch/"replica-dist",scratch/"record-signed"/"state")
        (scratch/"coordinator-pinned.py").write_bytes(read(canonical/"coordinator.py"))
        fixture = scratch/"fixture.json"
        subprocess.run([str(runtime),"-I","-S","-B",str(probe/"collauda.py"),str(context["NODE"]),str(fixture)],
                       capture_output=True,check=True,timeout=20)
        case = context["test"](scratch,json.loads(fixture.read_bytes()),"signed")
        if not case["releaseVerified"] or not report:
            raise ValueError("Isolated signed witness not exercised")
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")