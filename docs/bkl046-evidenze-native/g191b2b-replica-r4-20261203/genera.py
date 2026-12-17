"""Rebind the tested CAL-9560 window/R4 replica to G191B2B."""
from hashlib import sha256
from pathlib import Path
import sys
import zipfile


ARCHIVE = "250d9eb9ad7d79b31a9d63e1befd49b8f0e7b25100982c0038342c58402e273f"
OPERATION = "BKL046_G191B2B_9661_DSG_SHARED_001"
OLD_OPERATION = "BKL046_SATURATION_CAL9560_DSG_SHARED_001"
METRICS = "a79c653dcfb3e346e71ec80097106cb5e32ad8cde473f472955f0c9b56ab7d42"
OLD_PREFIX = "DSG_BKL046_CAL9560_TERMINAL_V1"
PREFIX = "DSG_BKL046_G191B2B_TERMINAL_V1"


def swap(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Different source around {old}")
    return text.replace(old, new)


def write(path, data):
    with path.open("xb") as file:
        file.write(data)


def files(source):
    if sha256(source.read_bytes()).hexdigest() != ARCHIVE:
        raise ValueError("Unverified CAL-9560 replica")
    keep = {
        "bkl046-saturation-window-v782": (
            "capture_worker.py", "native_identity.py", "owned_window.py", "read-window-text.ps1",
            "supervisor_ui.py", "terminal_console.py", "win32_command_primitives.py",
            "win32_dispatch.py", "window_actions.py", "window_identity.py",
        ),
        "bkl046-cal9560-startup-supervisor-candidate": ("native_parent.py", "owned_console.py"),
        "bkl046-cal9560-ticket-live-replica": ("bridge-harness.cjs", "issuer-harness.cjs", "observe.py"),
        "bkl046-cal9560-startup-guard-full-replica": ("replay.py", "testimone.ps1", "consumer-tail.cjs"),
    }
    with zipfile.ZipFile(source) as bundle:
        if len(bundle.namelist()) != len(set(bundle.namelist())):
            raise ValueError("Duplicated archive members")
        for folder, leaves in keep.items():
            for name in leaves:
                yield name, bundle.read(f"{folder}/{name}")


def adapt(name, data):
    if name not in ("native_parent.py","terminal_console.py","supervisor_ui.py",
                    "issuer-harness.cjs","replay.py","testimone.ps1"):
        return data
    text = data.decode().replace("\r\n", "\n")
    if name == "native_parent.py":
        text = swap(text, OLD_OPERATION, OPERATION)
    if name == "terminal_console.py":
        text = swap(text, OLD_PREFIX, PREFIX)
    if name == "supervisor_ui.py":
        text = swap(text, "BKL046_SATURATION_NUMERICAL_SEAL_V1", "BKL046_G191B2B_NUMERICAL_SEAL_V1")
        text = swap(text, "cases=32,checks=160,apertureRefusals=2", "cases=4")
    if name == "issuer-harness.cjs":
        text = swap(text, "BKL046_CAL9560_BOOTSTRAP_ROLE_TRUST_V1", "BKL046_G191B2B_BOOTSTRAP_ROLE_TRUST_V1")
    if name == "testimone.ps1":
        text = swap(text, "BKL046_SATURATION_NUMERICAL_SEAL_V1", "BKL046_G191B2B_NUMERICAL_SEAL_V1")
        text = swap(text, r'\"cases\":32,\"checks\":160,\"apertureRefusals\":2', r'\"cases\":4')
    if name == "replay.py":
        text = swap(text, "BKL-046 CAL9560 GUI witness", "BKL-046 G191B2B GUI witness")
        text = swap(text, OLD_OPERATION, OPERATION)
        text = swap(text, '''with ZipFile(archive) as z:
    metrics=z.read("numerical/uscite.json")
fixture=str(json.loads(metrics)["fixtureSha256"])''', (
            "receipt=archive.read_bytes()\n"
            f'assert pin(receipt)=="{METRICS}"\n'
            'numerical=json.loads(receipt)["assays"][0]["result"]\n'
            'assert numerical["schema"]=="BKL046_G191B2B_PJSR_APERTURE_RESULT_V1" and len(numerical["cases"])==4\n'
            'metrics=encode(numerical)\nfixture=numerical["fixtureSha256"]'
        ))
        text = swap(text, ',cases=frozen["cases"],checks=frozen["checks"]', ',cases=frozen["cases"]')
        text = swap(text, "archivedMetricsReused=True", "archivedG191B2BMetricsReused=True")
    return text.encode()


def main(source, renderer, postexit, dest):
    for name, data in files(source):
        write(dest/name, adapt(name,data))
    for name in ("ticket.cjs","ticket-issuer.cjs","startup_ticket.cjs"):
        write(dest/name, (renderer/name).read_bytes())
    write(dest/"freeze_outputs.py",(postexit/"freeze_outputs.py").read_bytes())
    write(dest/"consumer.cjs",(postexit/"exit_receipt.cjs").read_bytes()
          + b"\n" + (dest/"consumer-tail.cjs").read_bytes())


if __name__ == "__main__":
    main(*(Path(item) for item in sys.argv[1:]))
