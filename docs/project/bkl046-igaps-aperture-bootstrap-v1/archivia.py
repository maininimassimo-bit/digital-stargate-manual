"""Archive the bootstrap sources and re-read the same bytes on both volumes."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile


def digest(raw):
    return sha256(raw).hexdigest()


def encode(record):
    return (json.dumps(record, sort_keys=True, indent=2) + "\n").encode()


def main(root, mirror):
    report = json.loads((root / "riepilogo.json").read_bytes())
    assert report["verifiedCases"] == 562 and report["fluxesCompared"] == 1124
    assert report["byteEqualOfflineOracle"] and len(report["negatives"]) == 14
    assert report["emulatedExternalProcess"] and not report["canonicalAdmissionRequested"]
    assert not report["pixInsightStarted"] and not report["releaseAuthorized"]
    comparison = json.loads((root / "confronto.json").read_bytes())
    assert comparison["verifiedCases"] == 562 and comparison["comparedApertures"] == 1124
    assert not comparison["scientificClosure"] and not comparison["releaseAuthorized"]
    sources = ("aperture_bootstrap.js", "aperture_stream.js", "aperture_kernel.js",
               "source_factory.cjs", "bootstrap_entry.cjs", "ticket.cjs", "startup_ticket.cjs",
               "aperture_r4.cjs", "aperture_store.cjs", "aperture_endpoint.cjs",
               "lease_channel.cjs", "lease_server.py", "lease_witness.py",
               "collect_guardian_binding.py", "guardian_binding.py")
    members = {name: (root / name).read_bytes()
               for name in (*sources, "collaudo.cjs", "archivia.py", "README.md", "riepilogo.json", "confronto.json")}
    scope = {"operation": "BKL046_IGAPS_NATIVE_APERTURE_REPLAY_2003_001",
             "status": "BOOTSTRAP_OFFLINE_TESTED_PARENT_INTEGRATION_PENDING",
             "canonicalAdmissionRequested": False,
             "inputManifestSha256": "d1ef8fda6debe6ec011867077284c7b80d8f6e5203b402595fa61a00daed081f",
             "sourceSha256": {name: digest(members[name]) for name in sources}}
    members["perimetro.json"] = encode(scope)
    (root / "perimetro.json").write_bytes(members["perimetro.json"])
    local = root / mirror.name
    with ZipFile(local, "x", ZIP_DEFLATED) as archive:
        for name, raw in members.items():
            archive.writestr(name, raw)
    local_bytes = local.read_bytes()
    with mirror.open("xb") as copy:
        copy.write(local_bytes)
    assert mirror.read_bytes() == local_bytes
    for target in (local, mirror):
        with ZipFile(target) as archive:
            assert set(archive.namelist()) == members.keys()
            assert all(archive.read(name) == raw for name, raw in members.items())
    receipt = {"archiveSha256": digest(local_bytes), "members": len(members),
               "HReadback": True, "KHostedVolumeReadback": True, "verifiedCases": 562}
    (root / "custodia.json").write_bytes(encode(receipt))
    print(json.dumps(receipt))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
