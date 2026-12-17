"""Build the SCM candidate with the same observer manifest as the launcher."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
R4 = BASE / "BKL046-MARS-DECam-Pacchetto-SCM-V4-R4-20261210"
OBSERVER = "BKL046-MARS-DECam-Launcher-Osservatore-V4-20261210"
R4_INSTALL = "2ee50974b395b9a8e4593cf54aa1753fe024b90d39f7688674b4252c2c4171d7"
OBSERVER_MANIFEST = "97efa967b9f5a3a5a09dea197e9e21590a5f3f50bb1045200f4d076da89c43de"
OBSERVER_READER = "10a33c32ca215e82eecdb53ecd7b99c2d695c30cb7ab36da3547c4f5cf6fbf39"
COLLEGA = "BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210/collega.cjs"
ISSUER = "BKL046-MARS-DECam-Firmatario-Operativo-V4-20261210/firmatario.cjs"
WORKER = "BKL046-MARS-DECam-Lettore-Chiusura-Operativo-V4-20261210/worker-operativo.cjs"
INGRESS = "BKL046-MARS-DECam-Lettore-Chiusura-Operativo-V4-20261210/ingresso.py"
RELAY = "BKL046-MARS-DECam-Osservatore-Preavvio-SCM-V4-20261210/relay.py"


def digest(raw):
    return sha256(raw).hexdigest()


def read(path, pin):
    raw = path.read_bytes()
    if digest(raw) != pin:
        raise ValueError(f"Fixed dependency differs: {path.name}")
    return raw


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def swap(raw, old, new):
    original = old.encode()
    if raw.count(original) != 1:
        raise ValueError(f"Unexpected patched interface: {old}")
    return raw.replace(original, new.encode())


def write_exact(path, raw):
    if path.exists():
        if path.read_bytes() != raw:
            raise ValueError(f"Existing output differs: {path.name}")
    else:
        with path.open("xb") as file:
            file.write(raw)


def runtime():
    install = json.loads(read(R4/"manifest-installazione.json", R4_INSTALL))
    source = {row["file"]: read(R4/row["file"], row["sha256"]) for row in install["files"]}
    old = json.loads(source["manifest-runtime.json"])
    manifest_path = f"{OBSERVER}/manifest-osservatore.json"
    reader_path = f"{OBSERVER}/manifesto.cjs"
    manifest_raw = read(BASE/manifest_path, OBSERVER_MANIFEST)
    reader_raw = read(BASE/reader_path, OBSERVER_READER)
    files = {row["runtimePath"]: row for row in old["files"]}
    with ZipFile(BytesIO(source["runtime.zip"])) as archive:
        if sorted(archive.namelist()) != sorted(["manifest.json", *files]) or archive.read("manifest.json") != source["manifest-runtime.json"]:
            raise ValueError("Historical archive members differ")
        content = {name: archive.read(name) for name in files}
    if any(digest(raw) != files[name]["sha256"] or len(raw) != files[name]["size"] for name, raw in content.items()):
        raise ValueError("Historical runtime bytes differ")

    provenance = {}
    for entry in json.loads(manifest_raw)["files"]:
        leaf = entry["path"]
        candidate = read(BASE/leaf, entry["sha256"])
        if len(candidate) != entry["length"] or leaf in content and content[leaf] != candidate:
            raise ValueError("Candidate observer member differs")
        if leaf not in content:
            content[leaf] = candidate
            provenance[leaf] = {"observerManifestSha256": OBSERVER_MANIFEST}
    content.update({manifest_path: manifest_raw, reader_path: reader_raw})
    provenance.update({manifest_path: {"observerManifestSha256": OBSERVER_MANIFEST},
                       reader_path: {"observerManifestSha256": OBSERVER_MANIFEST}})

    def revise(name, revised):
        provenance[name] = {"derivedFromSha256": digest(content[name])}
        content[name] = revised
        return digest(revised)

    colleague = content[COLLEGA]
    start, end = colleague.index(b"const COMPONENTS="), colleague.index(b"function inspectObserverFiles(")
    colleague = colleague[:start] + f'''const REVIEW_READER=path.resolve(__dirname,'../{reader_path}');
const REVIEW_PIN='{OBSERVER_READER}';
const MANIFEST='{manifest_path}';
const PROOF='BKL046-MARS-DECam-Canale-Osservatore-V3-20261210/osservatore.cjs';

function readObserverFiles(root){{
    if(sha(fs.readFileSync(REVIEW_READER))!==REVIEW_PIN)
        throw Error('DECAM_REVIEWED_OBSERVER_SOURCE');
    require(REVIEW_READER).reader(root);
    return {{manifest:fs.readFileSync(path.resolve(root,MANIFEST)),proof:fs.readFileSync(path.resolve(root,PROOF))}};
}}

'''.encode() + colleague[end:]
    colleague = swap(colleague, "filename:COMPONENTS.proof", "filename:PROOF")
    colleague_pin = revise(COLLEGA, colleague)
    issuer_pin = revise(ISSUER, swap(content[ISSUER], files[COLLEGA]["sha256"], colleague_pin))
    worker_pin = revise(WORKER, swap(content[WORKER], files[ISSUER]["sha256"], issuer_pin))
    ingress = swap(content[INGRESS], files[WORKER]["sha256"], worker_pin)
    old_relay = "BKL046-MARS-DECam-Canale-Osservatore-Operativo-V4-20261210/relay.py"
    ingress = swap(swap(ingress, old_relay, RELAY), files[old_relay]["sha256"], digest(content[RELAY]))
    ingress_pin = revise(INGRESS, ingress)

    members = []
    for name in sorted(content):
        path = PurePosixPath(name)
        if path.is_absolute() or len(path.parts) != 2 or any(part in (".", "..") or "\\" in part or ":" in part for part in path.parts):
            raise ValueError("Invalid runtime member path")
        raw = content[name]
        if name in provenance:
            member = {"runtimePath": name, "size": len(raw), "sha256": digest(raw), **provenance[name]}
        else:
            member = files[name]
        members.append(member)
    old.update(schema="BKL046_DECAM_SCM_R5_RUNTIME_V1", files=members, observerManifestSha256=OBSERVER_MANIFEST)
    manifest = encode(old)
    package = BytesIO()
    with ZipFile(package, "w") as archive:
        for name, raw in sorted({"manifest.json": manifest, **content}.items()):
            item = ZipInfo(name)
            item.compress_type = ZIP_DEFLATED
            archive.writestr(item, raw)
    return source, manifest, package.getvalue(), colleague_pin, ingress_pin, len(members)


def main():
    source, manifest, archive, colleague_pin, ingress_pin, count = runtime()
    previous = digest(source["manifest-runtime.json"])
    verifier = swap(source["verifica-richiesta.cjs"], previous, digest(manifest))
    verifier = swap(verifier, digest(source["runtime.zip"]), digest(archive))
    verifier = swap(verifier, "67e0be4ee00d2177abf680dd8229b5d0f0eb3354e5c9a999dae58e731aab75ce", colleague_pin)
    control = swap(source["controllo.py"], previous, digest(manifest))
    control = swap(control, digest(source["verifica-richiesta.cjs"]), digest(verifier))
    dispatcher = swap(source["dispatcher.py"], digest(source["controllo.py"]), digest(control))
    dispatcher = swap(dispatcher, "operativo-r4", "operativo-r5")
    old_ingress = next(row["sha256"] for row in json.loads(source["manifest-runtime.json"])["files"]
                       if row["runtimePath"] == INGRESS)
    dispatcher = swap(dispatcher, old_ingress, ingress_pin)
    outputs = {"manifest-runtime.json": manifest, "runtime.zip": archive, "dispatcher.py": dispatcher,
               "verifica-richiesta.cjs": verifier, "controllo.py": control,
               "accesso.py": source["accesso.py"], "reciproco.py": source["reciproco.py"]}
    for name, raw in outputs.items():
        write_exact(HERE / name, raw)
    installation = encode({"schema": "BKL046_DECAM_SCM_R5_REVIEW_INPUTS_V1",
                           "observerManifestSha256": OBSERVER_MANIFEST,
                           "files": [{"file": name, "sha256": digest(raw)} for name, raw in sorted(outputs.items())],
                           "serviceInstalled": False, "nativeAdmissionRequested": False})
    write_exact(HERE / "manifest-installazione.json", installation)
    print(json.dumps({"runtimeMembers": count, "archiveSha256": digest(archive),
                      "observerManifestSha256": OBSERVER_MANIFEST, "installationSha256": digest(installation)}))


if __name__ == "__main__":
    main()
