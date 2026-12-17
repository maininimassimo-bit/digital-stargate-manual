"""Verify the frozen launch material, then enter the original FD3 parent."""

import ctypes
from ctypes import wintypes
from hashlib import sha256
from io import BytesIO
import json
import msvcrt
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pacchetto import ARCHIVE, MANIFEST, NUMERICAL, OPERATION, canonical, file_pin, need, verify


PYTHON_PIN = "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
OUTPUT = Path("O:/BKL046-MARS-DECam-operazioni-v4")
DESCRIPTOR = Path("O:/BKL046-MARS-DECam-descrittore-Gaia-v3/descrittore-candidato-Gaia-v3.json")
HEX = re.compile("[a-f0-9]{64}")
PARENT_MODULES = frozenset({
    "accesso", "artefatti", "autorita_padre", "avvio", "barriera", "budget", "chiusura", "custode", "custodia",
    "custodia_materiali", "finestra", "ingresso", "osserva", "padre", "pipe_locale", "processo",
    "profilo", "profilo_negoziazione", "profilo_padre", "proprietario", "pubblica", "render", "server", "storage",
    "tentativo", "terminale", "trasporto", "verifica", "verifica_prodotto", "verifica_xisf",
})
DATA = {
    "budget.json": "budget.json",
    "contratto-profilo.json": "contratto-profilo.json",
    "decam-fragment.xspd": "decam-fragment.xspd",
    "libreria.js": "libreria.js",
    "piano.json": "piano.json",
    "settings-candidata.json": "settings-candidata.json",
    "soggetto.json": "soggetto-scientifico.json",
}


def trusted_subject(file, expected):
    need(HEX.fullmatch(expected) and file_pin(file)["size"] <= 16384, "DECAM_PARENT_SUBJECT_INPUT")
    raw = file.read_bytes()
    need(sha256(raw).hexdigest() == expected, "DECAM_PARENT_SUBJECT_PIN")
    row = json.loads(raw)
    need(canonical(row) == raw and row["schema"] == "DECAM_ORION_NATIVE_LAUNCHER_SUBJECT_V4"
         and row["operation"] == OPERATION and row["host"] == os.environ.get("COMPUTERNAME", "").upper()
         and row["launcherComplete"] is True and row["slot"] == 221
         and all(isinstance(row.get(key), str) and HEX.fullmatch(row[key]) for key in
                 ("launcherSha256", "observerKeySha256", "observerManifestSha256")),
         "DECAM_PARENT_SUBJECT_SCOPE")
    return row


def verified_material(subject):
    manifest_sha = subject["launcherSha256"]
    verify(MANIFEST, ARCHIVE, manifest_sha, installed=True)
    raw = MANIFEST.read_bytes()
    need(sha256(raw).hexdigest() == manifest_sha, "DECAM_PARENT_MANIFEST_DRIFT")
    manifest = json.loads(raw)
    current_source = "BKL046-MARS-DECam-Bootstrap-Padre-V4-R2-20261210/"
    for leaf in ("bootstrap.py", "pacchetto.py"):
        expected = next(row for row in manifest["members"] if row["path"] == current_source + leaf)
        need(file_pin(HERE / leaf) == {"size": expected["size"], "sha256": expected["sha256"]},
             "DECAM_PARENT_BOOTSTRAP_PIN")
    payload = ARCHIVE.read_bytes()
    need(len(payload) == manifest["archive"]["size"] and sha256(payload).hexdigest() == manifest["archive"]["sha256"],
         "DECAM_PARENT_ARCHIVE_DRIFT")
    return manifest, payload


def stage(destination, manifest, payload):
    written = set()
    with ZipFile(BytesIO(payload)) as archive:
        for member in manifest["members"]:
            name = member["path"]
            original = Path(name)
            leaf = original.name
            if name.startswith("vendor/"):
                target = destination / original.relative_to("vendor")
            elif original.suffix == ".py" and original.stem in PARENT_MODULES:
                target = destination / leaf
                if name.endswith("/custodia.py") and "Custodia-Profilo-" in name:
                    target = destination / "custodia_materiali.py"
            elif leaf in DATA:
                target = destination / DATA[leaf]
            else:
                continue
            need(target not in written, f"DECAM_PARENT_DUPLICATE_COMPONENT:{target.name}")
            target.parent.mkdir(parents=True, exist_ok=True)
            content = archive.read(name)
            need(len(content) == member["size"] and sha256(content).hexdigest() == member["sha256"],
                 "DECAM_PARENT_STAGE_PIN")
            with target.open("xb") as file:
                file.write(content)
            written.add(target)
    need({destination / f"{name}.py" for name in PARENT_MODULES} <= written
         and {destination / leaf for leaf in DATA.values()} <= written, "DECAM_PARENT_COMPONENT_SET")
    reference = next(row for row in manifest["installedReferences"] if row["path"] == DESCRIPTOR.as_posix())
    raw = DESCRIPTOR.read_bytes()
    need(len(raw) == reference["size"] and sha256(raw).hexdigest() == reference["sha256"],
         "DECAM_PARENT_DESCRIPTOR_PIN")
    with (destination / "descrittore-Gaia-v3.json").open("xb") as file:
        file.write(raw)
    return len(written) + 1


def demand_original_pipes():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetFileType.argtypes = [wintypes.HANDLE]
    kernel.GetFileType.restype = wintypes.DWORD
    try:
        handles = tuple(msvcrt.get_osfhandle(fd) for fd in (0, 1, 3))
    except OSError as exc:
        raise ValueError("DECAM_PARENT_FD3_REQUIRED") from exc
    need(len(set(handles)) == 3 and all(kernel.GetFileType(handle) == 3 for handle in handles),
         "DECAM_PARENT_FD3_REQUIRED")


def main(mode, subject_file, expected):
    need(mode in {"inspect", "run"} and file_pin(Path(sys.executable))["sha256"] == PYTHON_PIN,
         "DECAM_PARENT_RUNTIME")
    subject = trusted_subject(Path(subject_file), expected)
    if mode == "run":
        demand_original_pipes()
    manifest, payload = verified_material(subject)
    with TemporaryDirectory(prefix="decam-original-parent-v4-", dir="O:/") as directory:
        material = Path(directory)
        count = stage(material, manifest, payload)
        sys.path[:0] = [str(material), str(NUMERICAL)]
        from ingresso import run_original
        from tentativo import AdmittedNativeAttempt
        from tools.scientific_transients.local_registry import safe_path
        from tools.scientific_transients.native_read_locks import _WindowsFiles

        if mode == "inspect":
            print(json.dumps({"stagedFiles": count, "parentImported": True, "admissionRequested": False,
                              "pixInsightStarted": False}, sort_keys=True))
            return
        need(safe_path(OUTPUT) == OUTPUT and OUTPUT.is_dir(), "DECAM_PARENT_OUTPUT_ROOT")

        def create_attempt(*, source, sink):
            return AdmittedNativeAttempt(source=source, sink=sink, package=material,
                                         paths={"output": OUTPUT}, safe_path=safe_path, file_api=_WindowsFiles())

        run_original(expected, create_attempt=create_attempt)


if __name__ == "__main__":
    need(len(sys.argv) == 4, "DECAM_PARENT_ARGUMENTS")
    main(*sys.argv[1:])
