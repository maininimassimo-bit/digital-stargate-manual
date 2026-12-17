"""Freeze and verify the DECam operator runtime and its installed dependencies."""

import argparse
from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha1, sha256
import io
import json
from pathlib import Path
import runpy
import stat
import subprocess
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent.parent
REPO = "maininimassimo-bit/digital-stargate-manual"
REF = "232f7898c2d92db9a89cfb876fa1c84a76b786f3"
OLD = "BKL046-MARS-DECam-Fascicolo-SCM-V4-20261210/verifica.py"
OLD_PIN = "e1c623a771ef9b6fb76c93b0039b2ab78b4ca862e0fe87a1f0e9a34f35cb871f"
BOOT = "BKL046-MARS-DECam-Bootstrap-Padre-V4-20261210"
BOOT_MANIFEST_PIN = "7cc39a7db6d7f059255a4fcc390f2a1c10540e80d768f9d261d325bd7fe63e09"
INGRESS = "BKL046-MARS-DECam-Canale-Osservatore-Operativo-V4-20261210/ingresso.py"
MATERIAL = {
    "Canale-Osservatore-Operativo-V4": ("ingresso.py", "relay.py", "verifica-pacchetto.cjs"),
    "Consumo-Operativo-V4": ("consumo.py",),
    "Lettura-Materiali-Operativa-V4": ("worker-operativo.cjs", "materiale-operativo.cjs"),
    "Lettore-Prova-Grafica-V4": ("lettore.py",),
    "Canale-Firmatario-V4": ("collega.py", "worker.cjs"),
    "Broker-Operatore-V4": ("broker.py",),
    "Token-Operatore-V4": ("token_operatore.py",),
    "Legame-SCM-V4": ("scm.py",),
    "Prenotazione-Viva-SCM": ("osserva.py",),
    "Firmatario-Operativo-V4": ("firmatario.cjs",),
    "Custodia-Operatore-V4": ("custodia-operatore.cjs",),
    "Fiducia-Osservatore-V4": ("autorita.cjs", "collega.cjs", "firmatario.cjs"),
    "Canale-Osservatore-V3": ("broker_pipe.py", "canale.py", "osservatore.cjs"),
    "Cliente-Mandati-V4": ("autorita.cjs",),
    "Identita-V4": ("trust-candidato.json",),
}
LOCAL_ALIASES = {
    "BKL046-MARS-DECam-Ordine-Avvio-SCM-20261210/broker_mandati.py":
        "BKL046-MARS-DECam-Mandati-SCM-20261210/broker_mandati.py",
}
FROZEN = (
    "BKL046-MARS-DECam-chiusura-custodita-20261203/finestra-prova.py",
    "BKL046-MARS-DECam-Firmatario-V3-20261209/materiale.cjs",
    "BKL046-MARS-DECam-Firmatario-V3-20261209/custodia.cjs",
)
EXTERNAL_ADDITIONS = {
    "C:/Program Files/DSG-MARS-v12-Signer/service_scm.py":
        "853655965770c2c0ff58975bb31226d3b1488f8a89c1649ae793ff4a5b823332",
    "O:/BKL046-MARS-PJSR-chiave-servizio-v370/custodia_dpapi.py":
        "eaab417a9b3a6d2bd3164d6d7e3236c9ca25deeb197ed5cba0c7fa265b77d49f",
}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def fixed(relative, sha):
    raw = (ROOT / relative).read_bytes()
    need(digest(raw) == sha, f"Fixed source differs: {relative}")
    return raw


def remote(gh, path):
    folder, leaf = path.split("/", 1)
    remote_path = f"docs/project/{folder.lower()}/{leaf}"
    command = [gh, "api", f"repos/{REPO}/contents/{remote_path}?ref={REF}"]
    response = subprocess.run(command, timeout=30, check=True, capture_output=True)
    object_row = json.loads(response.stdout)
    raw = b64decode("".join(object_row["content"].splitlines()), validate=True)
    oid = sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    need(object_row["type"] == "file" and object_row["path"] == remote_path and object_row["sha"] == oid
         and object_row["size"] == len(raw), f"Invalid GitHub blob: {remote_path}")
    return raw, {"commit": REF, "blob": oid, "publishedPath": remote_path}


def archived_material():
    raw = fixed(f"{BOOT}/manifest-candidato.json", BOOT_MANIFEST_PIN)
    manifest = json.loads(raw)
    members = {row["path"]: row for row in manifest["members"]}
    launcher = (ROOT / BOOT / "launcher-sorgenti.zip").read_bytes()
    need(digest(launcher) == manifest["archive"]["sha256"] and len(launcher) == manifest["archive"]["size"],
         "Scientific parent archive differs")
    return manifest, members, launcher


def external(manifest):
    reference = {row["path"]: row["sha256"] for row in manifest["installedReferences"]}
    reference.update(EXTERNAL_ADDITIONS)
    rows = []
    for location, expected in sorted(reference.items()):
        file = Path(location)
        info = file.lstat()
        need(stat.S_ISREG(info.st_mode) and not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
             f"External path is not a regular file: {location}")
        with file.open("rb") as stream:
            actual = file_digest(stream, "sha256").hexdigest()
        after = file.lstat()
        need((info.st_ino, info.st_size, info.st_mtime_ns) == (after.st_ino, after.st_size, after.st_mtime_ns)
             and actual == expected, f"Installed dependency differs: {location}")
        rows.append({"path": location, "sha256": actual, "size": info.st_size})
    return rows


def build(gh):
    fixed(OLD, OLD_PIN)
    previous = runpy.run_path(str(ROOT / OLD))
    bootstrap, members, launcher = archived_material()
    expected = {f"BKL046-MARS-DECam-{folder}-20261210/{name}": None
                for folder, names in MATERIAL.items() for name in names}
    expected.update(LOCAL_ALIASES)
    files, origins = {}, {}

    def retrieve(row):
        destination, alias = row
        raw, origin = remote(gh, alias or destination)
        need((ROOT / destination).read_bytes() == raw, f"Local source differs: {destination}")
        return destination, raw, origin

    with ThreadPoolExecutor(max_workers=5) as pool:
        for destination, raw, origin in pool.map(retrieve, sorted(expected.items())):
            files[destination], origins[destination] = raw, origin

    with ZipFile(io.BytesIO(launcher)) as archive:
        for key in FROZEN:
            raw = (ROOT / key).read_bytes()
            listed = members.get(key)
            if listed:
                # The launcher stores these source paths under its package layout.
                matches = [name for name in archive.namelist() if archive.read(name) == raw]
                need(len(matches) == 1 and len(raw) == listed["size"] and digest(raw) == listed["sha256"],
                     f"Frozen launcher source differs: {key}")
                origin = {"parentArchiveSha256": bootstrap["archive"]["sha256"], "parentMember": matches[0]}
            else:
                published, origin = remote(gh, key)
                need(published == raw, f"Published legacy dependency differs: {key}")
            files[key], origins[key] = raw, origin

    for key, raw in files.items():
        if key.endswith(".py"):
            compile(raw, key, "exec")
    report = {"schema": "BKL046_DECAM_OPERATOR_RUNTIME_REVIEW_V1", "entry": INGRESS,
              "files": [dict(runtimePath=key, sha256=digest(raw), size=len(raw), **origins[key])
                        for key, raw in sorted(files.items())],
              "externalFiles": external(bootstrap), "nativeParentArchive": bootstrap["archive"],
              "serviceDispatched": False, "deploymentAuthorized": False,
              "serviceSessionZeroQualified": False, "canonicalAdmissionRequested": False,
              "pixInsightStarted": False}
    data = previous["bundle"](report, {tuple(path.split("/", 1)): raw for path, raw in files.items()})
    return report, data, previous


def main(args):
    manifest, archive, tools = build(args.gh)
    tools["keep"](args.output / "manifest-runtime.json", tools["encode"](manifest))
    tools["keep"](args.output / "runtime.zip", archive)
    print(json.dumps({"runtimeFilesVerified": len(manifest["files"]),
                      "externalFilesVerified": len(manifest["externalFiles"]),
                      "archiveSha256": digest(archive)}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gh", required=True)
    parser.add_argument("--output", required=True, type=Path)
    main(parser.parse_args())
