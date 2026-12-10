"""Assemble and stage the exact administrative source tree as inactive code."""
from contextlib import ExitStack
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
PREFIX = "BKL046-MARS-DECam-"
COMPOSITION = PREFIX + "Composizione-R5-Annullabile-20261210/manifest-candidato.json"
COMPOSITION_PIN = "e5071e460397f82f7910b331d837b5aaae555db2bee861bc632f6b090a9693a8"
TOOLS = PREFIX + "Installazione-Avvio-Deployment-R5-Scadenze-20261210/installa-inattivo.py"
TOOLS_PIN = "7aa13a2bc5ce58970168e8003564eb07eb15e559a728591f54e2039be36e3ec7"
ENTRY = PREFIX + "Composizione-R5-Annullabile-20261210/controllore.py"
NAME = "controller-composition-r5"
MEMBER = re.compile(r"BKL046-MARS-DECam-[A-Za-z0-9_-]+/[A-Za-z0-9_-][A-Za-z0-9_.-]*")
EXTRAS = (
    ("Accesso-Processi-SCM-V4-20261210/accesso.py", "655cbd06c9a03f0e740d04a1456c95d0e523e4a27e6129ac943eab2ae435e37b"),
    ("Attestazione-Servizio-R5-20261210/attestazione-servizio.py", "9a6e3811d4e1598d554938d891a858f911fb62362b39c18ca8799513f2590e58"),
    ("Attestazione-V4-20261210/attestazione.py", "98e3e5b3da1779696ac43812592807623107ddd6f1784eee2d845825df675c52"),
    ("Avvio-SCM-R5-20261210/avvia-scm.py", "aa5502d7da67a4061ac2ffc383b99edeb2280a3f9558a53ec47d3000f64c32c5"),
    ("Canale-Controllore-R5-20261210/canale.py", "c131c43ff202f258da7837009c6a6ef9ff7086a64ad2a39143a0106e7afc1c7f"),
    ("Canale-Osservatore-V3-20261210/broker_pipe.py", "803dcd327dbd1f4835484e1107d55ab5ef7b2ef1dc554e624b41009af27c2b9c"),
    ("Consegna-SCM-R5-20261210/consegna-protetta.py", "cbf9870a25cfa963a68ea6e6721e76cb71dd26cb16cd12dcefb3946155d08f06"),
    ("Fiducia-Osservatore-V4-20261210/autorita.cjs", "2b098d70d5139428bbe214bc4d53593c8c7eb2e450f57f3ae849be2caaaf09e0"),
    ("Identita-V4-20261210/trust-candidato.json", "fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906"),
    ("Identita-V4-20261210/verifica.cjs", "e907f9f751b3afd90854234105fbd119e87f3124f78b16d17c61cd711015bfd7"),
    ("Legame-SCM-V4-20261210/scm.py", "4efac1c8bd4a7bfafab11f372f9d50a8204306828ca423dcbd25c5008a1b3fc0"),
    ("Operatore-Amministrativo-R5-Scadenze-20261210/consegna-protetta.py", "7154ed02fa15a7086831ab302da5c8be3251085b14e020fcb3006d4f66762290"),
    ("Pacchetto-Deployment-SCM-R5-20261210/pacchetto.py", "055d7e2be8c1ff5484e5baacbacc78bfd2c570123d9f3d18f174c6aa580c22a1"),
    ("Token-Operatore-V4-20261210/token_operatore.py", "d41210d6230f988ed18a0cab5fa44ae8afffe9de220ea35a6d00d64a05afb7a2"),
)


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def checked(path, expected):
    need(path.resolve(strict=True) == path and path.is_file() and path.stat().st_nlink == 1,
         "DECAM_ADMIN_DISTRIBUTION_PATH")
    raw = path.read_bytes()
    need(0 < len(raw) <= 2*1024*1024 and digest(raw) == expected, "DECAM_ADMIN_DISTRIBUTION_PIN")
    return raw


def inventory(composition):
    need(digest(composition) == COMPOSITION_PIN, "DECAM_ADMIN_DISTRIBUTION_COMPOSITION")
    entries = json.loads(composition)["files"]
    expected = {row["path"]: row["sha256"] for row in entries}
    need(len(expected) == len(entries) == 35 and ENTRY in expected, "DECAM_ADMIN_DISTRIBUTION_INVENTORY")
    for leaf, pin in EXTRAS:
        name = PREFIX + leaf
        need(name not in expected, "DECAM_ADMIN_DISTRIBUTION_DUPLICATE")
        expected[name] = pin
    expected[COMPOSITION] = COMPOSITION_PIN
    need(all(MEMBER.fullmatch(name) and not name.endswith(".") for name in expected),
         "DECAM_ADMIN_DISTRIBUTION_MEMBER")
    return expected


def build():
    files = {path: checked(BASE/path, pin)
             for path, pin in inventory(checked(BASE/COMPOSITION, COMPOSITION_PIN)).items()}
    output = BytesIO()
    with ZipFile(output, "w") as archive:
        for path, raw in sorted(files.items()):
            item = ZipInfo(path)
            item.compress_type = ZIP_DEFLATED
            archive.writestr(item, raw)
    return output.getvalue()


def inspect(raw):
    with ZipFile(BytesIO(raw)) as archive:
        names = archive.namelist()
        need(len(names) == len(set(names)) and COMPOSITION in names and
             all(MEMBER.fullmatch(name) and 0 < archive.getinfo(name).file_size <= 2*1024*1024
                 for name in names), "DECAM_ADMIN_DISTRIBUTION_ARCHIVE")
        expected = inventory(archive.read(COMPOSITION))
        need(set(names) == set(expected), "DECAM_ADMIN_DISTRIBUTION_ARCHIVE")
        files = {name: archive.read(name) for name in names}
        need(all(digest(raw) == expected[name] for name, raw in files.items()),
             "DECAM_ADMIN_DISTRIBUTION_CONTENT")
        return files


def tools():
    path = BASE/TOOLS
    scope = {"__name__":"pinned_admin_distribution_tools", "__file__":str(path)}
    exec(compile(checked(path, TOOLS_PIN), str(path), "exec"), scope)
    return scope


def stage(parent, archive, archive_pin, *, owner, reader, verify_stage):
    need(digest(archive) == archive_pin, "DECAM_ADMIN_DISTRIBUTION_ARCHIVE_PIN")
    files = inspect(archive)
    helper = tools()
    ship, api = (helper["load"](helper[key]) for key in ("SHIP", "ACCESS"))
    target, pending = parent/NAME, parent/(".controller-composition-"+uuid4().hex)
    with ExitStack() as stack:
        _, fence = stack.enter_context(ship["retained"](parent))
        need(not os.path.lexists(target), "DECAM_ADMIN_DISTRIBUTION_ALREADY_PRESENT")
        dacl = helper["sddl"](owner, reader, "install")
        helper["create"](pending, dacl, api)
        for path, raw in files.items():
            helper["write_once"](pending/path, raw)

        def verify(root):
            with ship["retained"](root) as (handle, confirm):
                helper["verify_acl"](handle, dacl, api)
                seen = {path.relative_to(root).as_posix() for path in root.glob("*/*")}
                need(seen == set(files) and all(checked(root/name,digest(raw)) == raw
                                               for name, raw in files.items()),
                     "DECAM_ADMIN_DISTRIBUTION_READBACK")
                confirm()
            fence()

        verify(pending)
        verify_stage(pending)
        fence()
        pending.rename(target)
        verify(target)
    return target


if __name__ == "__main__":
    archive = build()
    need(archive == build(), "DECAM_ADMIN_DISTRIBUTION_REBUILD")
    count = len(inspect(archive))
    path = HERE/"controller-runtime.zip"
    if path.exists():
        need(path.read_bytes() == archive, "DECAM_ADMIN_DISTRIBUTION_OUTPUT_EXISTS")
    else:
        with path.open("xb") as target:
            target.write(archive)
    print(json.dumps({"archiveSha256":digest(archive), "files":count, "deterministic":True}))
