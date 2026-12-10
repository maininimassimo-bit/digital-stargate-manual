"""Freeze and independently check the DECam review candidate without running it."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path, PurePosixPath
import stat
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCHEMA = "BKL046_DECAM_ORION_LAUNCHER_REVIEW_CANDIDATE_V1"
OPERATION = "BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001"
ARCHIVE = HERE / "launcher-sorgenti.zip"
MANIFEST = HERE / "manifest-candidato.json"
NUMERICAL = ROOT / "BKL046-riscontro-storage-20261202/runtime-decam-v476"
VENDOR = ROOT / ("BKL046-051-R4-Consegna-Revisioni-20261209/f06-fixture-O5Dtjc/"
                 "F06-k0MxY4/pacchetto/package")
COORDINATOR = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")


PROJECT = {
    "Firmatario-V3": ("custodia.cjs", "materiale.cjs"),
    "Fiducia-Osservatore-V4": ("autorita.cjs", "firmatario.cjs", "collega.cjs"),
    "Canale-Osservatore-V3": ("broker_pipe.py", "canale.py", "osservatore.cjs"),
    "Bootstrap-Padre-V4-R2": ("bootstrap.py", "pacchetto.py", "proprietario.py", "tentativo.py"),
    "Accesso-Launcher-SCM-V4": ("accesso.py", "launcher.cjs"),
    "Lettura-FD3-Operativa": ("barriera.py", "colleziona.py", "osserva.py", "rileggi.py", "raccordo.cjs"),
    "Custodia-Senza-Handle": ("avvio.py", "processo.py", "ingresso.py", "operatore.cjs", "custode.py"),
    "Broker-V3": ("broker_pipe.py", "servi.py"),
    "Padre-Nativo": ("profilo.py", "storage.py"),
    "Scadenze-Native": ("budget.json", "budget.py", "padre.py", "pipe_locale.py", "profilo_negoziazione.py",
                       "profilo_padre.py", "pubblica.py", "server.py", "trasporto.py"),
    "Padre-Terminale-Differenziale": ("artefatti.py", "terminale.py"),
    "Callback-Differenziale": ("verifica_prodotto.py",),
    "Canale-Differenziale": ("autorita_padre.py", "canale.cjs"),
    "Custodia-Differenziale": ("custodia.py", "verifica_xisf.py"),
    "Custodia-Profilo-Differenziale": ("contratto-profilo.json", "custodia.py"),
    "Terminale-Differenziale": ("chiusura.py", "finestra.py", "osserva.cjs"),
    "Chiusura-Firmata-R4": ("uscita.py",),
    "Mandato-Differenziale": ("consumo.cjs",),
    "Profilo-Nativo-Differenziale": ("render.py", "finali/libreria.js"),
    "Piano-Differenziale": ("piano.json",),
    "Fascicolo-Differenziale": ("finali/soggetto.json",),
    "profilo-XSPD": ("verifica.py",),
    "profilo-Gaia-XSPD": ("decam-fragment.xspd", "settings-candidata.json"),
    "chiusura-custodita": ("finestra-prova.py",),
}
PREVIOUS = {"profilo-XSPD", "profilo-Gaia-XSPD", "chiusura-custodita"}
CURRENT = {"Fiducia-Osservatore-V4", "Canale-Osservatore-V3", "Bootstrap-Padre-V4-R2",
           "Lettura-FD3-Operativa", "Accesso-Launcher-SCM-V4"}
VENDOR_FILES = (
    "tools/scientific_transients/local_registry.py",
    "tools/scientific_transients/native_read_locks.py",
    "tools/scientific_transients/queue.py",
    "tools/scientific_registry/ingestion_storage.py",
    "tools/pixinsight/local_pilot/broker.py",
    "tools/pixinsight/local_pilot/worker.py",
    "tools/pixinsight/workflow_archive/export_parser.py",
)
EXTERNAL = (
    *[COORDINATOR / name for name in ("CURRENT.json", "MANIFEST-R4.json", "coordinator.py",
                                     "original-parent-adapter.cjs", "ARB-R4.md", "RQ-R4.md")],
    *[Path("O:/BKL046-Stream34-candidata-local-v11") / name for name in
      ("guardian_binding.py", "collect_guardian_binding.py")],
    Path("O:/BKL046-MARS-roundtrip-padre-figlio-v1/identita.py"),
    Path("O:/BKL046-MARS-roundtrip-ingresso-FITS-v2/canale.cjs"),
    Path("O:/BKL046-MARS-PJSR-padre-nativo-v359/pipe_avvio.py"),
    Path("O:/BKL046-MARS-PJSR-chiave-servizio-v370/chiave.cjs"),
    Path("O:/BKL046-MARS-DECam-Gaia-chiusura-v1/finestra.ps1"),
    Path("O:/BKL046-MARS-DECam-SPFC-XSPD-v1/curva.py"),
    Path("O:/BKL046-MARS-DECam-banda-r-v1/BKL046-MARS-DECam-banda-r-v1.zip"),
    Path("O:/BKL046-MARS-DECam-descrittore-Gaia-v3/descrittore-candidato-Gaia-v3.json"),
    Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe"),
    Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe"),
    Path("C:/Program Files/PixInsight/bin/PixInsight.exe"),
    Path("C:/Program Files/PixInsight/library/filters.xspd"),
)


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def metadata(path):
    info = path.lstat()
    need(stat.S_ISREG(info.st_mode) and not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
         f"DECAM_REVIEW_FILE_TYPE:{path.name}")
    return info


def file_pin(path):
    before = metadata(path)
    with path.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    after = metadata(path)
    fields = ("st_dev", "st_ino", "st_size", "st_mtime_ns")
    need(all(getattr(before, field) == getattr(after, field) for field in fields),
         f"DECAM_REVIEW_READ_DRIFT:{path.name}")
    return {"size": before.st_size, "sha256": digest}


def numerical_tree():
    rows = []
    for item in sorted(NUMERICAL.rglob("*"), key=lambda path: path.as_posix().casefold()):
        relative = item.relative_to(NUMERICAL)
        if "__pycache__" in relative.parts or item.suffix.lower() in {".pyc", ".pyo"}:
            continue
        info = item.lstat()
        need(not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT, "DECAM_REVIEW_NUMERICAL_REPARSE")
        if not stat.S_ISDIR(info.st_mode):
            rows.append({"path": relative.as_posix(), **file_pin(item)})
    need(rows, "DECAM_REVIEW_NUMERICAL_EMPTY")
    return {"fileCount": len(rows), "sha256": sha256(canonical(rows)).hexdigest()}


def sources():
    for component, leaves in PROJECT.items():
        date = "20261203" if component in PREVIOUS else "20261210" if component in CURRENT else "20261209"
        for leaf in leaves:
            name = f"BKL046-MARS-DECam-{component}-{date}/{leaf}"
            yield name, ROOT / name
    for name in VENDOR_FILES:
        yield f"vendor/{name}", VENDOR / name


def freeze():
    need(not MANIFEST.exists() and not ARCHIVE.exists(), "DECAM_REVIEW_ALREADY_FROZEN")
    installed = [{"path": item.as_posix(), **file_pin(item)} for item in EXTERNAL]
    numerical = numerical_tree()
    members = []
    with ZipFile(ARCHIVE, "x", ZIP_DEFLATED, compresslevel=9) as package:
        for name, file in sorted(sources()):
            pin = file_pin(file)
            data = file.read_bytes()
            need(len(data) == pin["size"] and sha256(data).hexdigest() == pin["sha256"],
                 f"DECAM_REVIEW_SOURCE_DRIFT:{name}")
            entry = ZipInfo(name, (2026, 12, 9, 0, 0, 0))
            entry.compress_type = ZIP_DEFLATED
            package.writestr(entry, data)
            members.append({"path": name, **pin})
    row = {"schema": SCHEMA, "operation": OPERATION, "archive": file_pin(ARCHIVE), "members": members,
           "installedReferences": installed, "numericalRuntime": numerical,
           "nativeLaunchQualified": False, "admissionRequested": False, "releaseAuthority": False}
    encoded = canonical(row)
    with MANIFEST.open("xb") as file:
        file.write(encoded)
    return sha256(encoded).hexdigest()


def verify(manifest, package, expected_sha, *, installed=False):
    encoded = manifest.read_bytes()
    need(sha256(encoded).hexdigest() == expected_sha, "DECAM_REVIEW_MANIFEST_PIN")
    row = json.loads(encoded)
    need(canonical(row) == encoded and row["schema"] == SCHEMA and row["operation"] == OPERATION
         and row["nativeLaunchQualified"] is False and row["admissionRequested"] is False
         and row["releaseAuthority"] is False, "DECAM_REVIEW_MANIFEST_SCOPE")
    need(file_pin(package) == row["archive"], "DECAM_REVIEW_ARCHIVE_PIN")
    expected_names = [member["path"] for member in row["members"]]
    need(len(set(name.casefold() for name in expected_names)) == len(expected_names)
         and all(PurePosixPath(name).as_posix() == name and not PurePosixPath(name).is_absolute()
                 and ".." not in PurePosixPath(name).parts and ":" not in name and "\\" not in name
                 for name in expected_names), "DECAM_REVIEW_MEMBER_PATH")
    need(expected_names == sorted(name for name, _ in sources()), "DECAM_REVIEW_EXPECTED_SOURCE_SET")
    with ZipFile(package) as archive:
        need(archive.namelist() == expected_names, "DECAM_REVIEW_MEMBER_SET")
        for member in row["members"]:
            raw = archive.read(member["path"])
            need(len(raw) == member["size"] and sha256(raw).hexdigest() == member["sha256"],
                 f"DECAM_REVIEW_MEMBER_PIN:{member['path']}")
    if installed:
        need(row["installedReferences"] == [{"path": item.as_posix(), **file_pin(item)} for item in EXTERNAL],
             "DECAM_REVIEW_INSTALLED_REFERENCE_DRIFT")
        need(row["numericalRuntime"] == numerical_tree(), "DECAM_REVIEW_NUMERICAL_DRIFT")
    return {"memberCount": len(expected_names), "installedChecked": installed,
            "installedCount": len(EXTERNAL) if installed else 0,
            "numericalFileCount": row["numericalRuntime"]["fileCount"], "admissionRequested": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--manifest-sha")
    parser.add_argument("--check-installed", action="store_true")
    args = parser.parse_args()
    if args.freeze:
        print(freeze())
    else:
        print(json.dumps(verify(MANIFEST, ARCHIVE, args.manifest_sha, installed=args.check_installed),
                         sort_keys=True))


if __name__ == "__main__":
    main()
