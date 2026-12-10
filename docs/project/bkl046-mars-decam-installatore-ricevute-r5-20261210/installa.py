"""Install the inactive receipt dispatcher after checking the four service baselines."""
from contextlib import ExitStack
import ctypes as ct
import json
from pathlib import Path
import socket
import sys


ROOT = Path(__file__).resolve().parent
ACTIVATOR_PIN = "569fc555f69c3aea32671274586ada127a6962889784b5de5a072970375a8ab7"
ARCHIVE_PIN = "477fc8961fcaed4ad5168084014cdcc8440675c44497bd0e2cb6d299e3d46214"
ROLE = ("BKL046-MARS-DECam-Custodia-Firme-R5-20261210/ruolo.py",
        "71b6bfb72319005af08cca483ea574ad9d084be3a5de02adbcf7fde1af54589b")


def install(parent, manifest, archive, *, layout, operations, activation, owner):
    helper = layout["helpers"]()
    ship, access = (helper["load"](helper[key]) for key in ("SHIP", "ACCESS"))
    roles = activation["load"](ROLE)["ROLES"]
    need = activation["need"]
    with ExitStack() as stack:
        _, fence = stack.enter_context(ship["retained"](parent))
        stack.enter_context(operations["lock"](parent / "receipt-install.lock", access))
        need(not any(parent.glob(".receipt-r5-*")), "DECAM_RECEIPT_INSTALL_INSPECTION_REQUIRED")
        readers = {}
        for service, _, commissioning in roles.values():
            scm = helper["load"](helper["SCM"])
            scm["NAME"] = service
            reader = stack.enter_context(scm["opened"]())
            readers[service] = (scm, reader, commissioning)

        def verify_services():
            fence()
            for service, (scm, reader, commissioning) in readers.items():
                snapshot = operations["snapshot"](scm, reader)
                need(activation["ready"](snapshot, service, commissioning),
                     "DECAM_RECEIPT_INSTALL_SERVICE_BASELINE " + service)

        verify_services()
        layout["stage"](parent, manifest, archive, owner=owner, verify_fixture=lambda _: verify_services())
        verify_services()
        return {"files": len(layout["inspect"](manifest, archive)), "servicesVerifiedStopped": sorted(readers),
                "serviceStarted": False, "admissionRequested": False, "pixInsightStarted": False}


def main():
    from hashlib import sha256

    if len(sys.argv) != 1 or socket.gethostname().casefold() != "dsg-shared" or not ct.windll.shell32.IsUserAnAdmin():
        raise ValueError("DECAM_RECEIPT_INSTALL_ADMIN_CONTEXT")
    raw = (ROOT / "avvia.py").read_bytes()
    if sha256(raw).hexdigest() != ACTIVATOR_PIN:
        raise ValueError("DECAM_RECEIPT_INSTALL_ACTIVATOR_PIN")
    activation = {"__name__": "pinned_receipt_activator", "__file__": str(ROOT / "avvia.py")}
    exec(compile(raw, activation["__file__"], "exec"), activation)
    activation["need"](Path(sys.executable) == activation["PYTHON"], "DECAM_RECEIPT_INSTALL_RUNTIME")
    read = activation["read"]
    read(activation["PYTHON"], activation["PYTHON_PIN"])
    layout, operations = (activation["load"](activation[key]) for key in ("LAYOUT", "HELPER"))
    package = activation["BASE"] / Path(activation["LAYOUT"][0]).parent
    return install(activation["INSTALL"].parent, read(package / "manifest-runtime.json", activation["MANIFEST"]),
                   read(package / "receiver-runtime.zip", ARCHIVE_PIN), layout=layout, operations=operations,
                   activation=activation, owner=activation["OWNER"])


if __name__ == "__main__":
    try:
        print(json.dumps(main(), sort_keys=True))
    except (OSError, ValueError, TypeError, KeyError) as error:
        label = str(error)
        print(label if label.startswith("DECAM_") else "DECAM_RECEIPT_INSTALL_FAILED", file=sys.stderr)
        raise SystemExit(13)
