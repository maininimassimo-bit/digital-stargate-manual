from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from types import ModuleType, SimpleNamespace

ROOT = Path(__file__).resolve().parent


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def main():
    config = json.loads((ROOT / "protocollo.json").read_bytes())
    for leaf, pin in config["pins"].items():
        assert digest(ROOT/leaf) == pin
    parent = ModuleType("parent")
    file = ROOT / "padre.py"
    exec(compile(file.read_bytes(), str(file), "exec"), parent.__dict__)
    out, node = map(Path, sys.argv[1:])
    out.mkdir()
    manifest = config["manifestSha256"]
    trust = subprocess.check_output([str(node), str(ROOT/"fixture.cjs"), str(out), manifest],
                                    creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
    verifier = Path(config["verifier"]["path"])
    policy = dict(subjectSha256="a"*64, providerSha256="b"*64, r4ManifestSha256=manifest,
                  trustSha256=trust, reviewDirectory=str(out), nodeSha256=config["nodeSha256"],
                  verifierSha256=config["verifier"]["sha256"])
    expected = dict(subjectSha256=policy["subjectSha256"])
    calls = []
    fixture_lease = {"canonicalR4": True, "reservation": "fixture"}
    fail_lease = False

    @contextmanager
    def admission(*args):
        calls.append("open-lease")
        if fail_lease:
            raise ValueError("fixture R4 refusal")
        yield lambda: fixture_lease
        calls.append("close-lease")

    def launch(directory, request, **kwargs):
        calls.append("create-fixture")
        assert kwargs["observe_review"]()["arbApproved"] and kwargs["observe_review"]()["rqApproved"]
        assert kwargs["observe_lease"]() is fixture_lease
        return "fixture"

    def supervise(process, lease, review):
        assert process == "fixture" and lease() is fixture_lease and review()["deploymentAuthenticated"]
        calls.append("supervise-fixture")
        return "done"

    modules = dict(
        admission=SimpleNamespace(canonical_authority=admission,PINS={"MANIFEST-R4.json":manifest}),
        collector=SimpleNamespace(ProcessObservers=lambda _: object(),read_records=None,read_stable=None),
        r4=SimpleNamespace(toolhelp=None,scan_pixinsight=None),
        launcher=SimpleNamespace(start_owned_layout=launch),
    )
    def run(candidate):
        return parent.run_original_parent(out, expected, candidate, modules=modules, node=node,
                                          verifier=verifier, supervise=supervise)

    assert run(policy)=="done"
    assert calls == ["open-lease","create-fixture","supervise-fixture","close-lease"]
    calls.clear()
    fail_lease=True
    try:
        run(policy)
    except ValueError as error:
        assert str(error)=="fixture R4 refusal" and calls==["open-lease"]
    else:
        raise AssertionError("missing refusal")
    calls.clear()
    receipt = out/"RQ.json"
    packet = json.loads(receipt.read_bytes())
    packet["body"]["issuedMs"] -= 1
    receipt.write_text(json.dumps(packet),encoding="utf-8")
    try:
        run(policy)
    except ValueError as error:
        assert str(error)=="signed launcher authority unavailable" and not calls
    else:
        raise AssertionError("missing refusal")
    result = dict(schema="BKL046_LAYOUT_PARENT_SIGNED_REVIEW_TEST_V1", testKeysOnly=True,
                  canonicalBoundarySimulated=True,nativeExecutions=0,scientificClosures=0,
                  admissionRequested=False,scenarios=["signed-chain","lease-refusal","tampered-rq"])
    text=json.dumps(result,sort_keys=True)+"\n"
    (out/"riepilogo.json").write_text(text,encoding="utf-8")
    print(text,end="")


if __name__=="__main__":
    main()
