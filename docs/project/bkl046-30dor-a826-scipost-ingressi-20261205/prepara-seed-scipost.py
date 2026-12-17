"""Emit and read back the NoCloud seed of a single A826 scipost pose."""
import argparse
from hashlib import file_digest, sha256
import importlib.util
import io
import json
from pathlib import Path
import re
import sys

WHEEL_SHA256 = "a905827335f0066af3fd416c5cf9b1f29dffaf4d0914b714555213d1809f38d4"
SCRIPTS = ("ricetta-scipost.sh", "ricevi-ingressi-scipost.py", "scrivi-risultato-scipost.py")
POSE = re.compile(r"MUSE\.2014-08-19T09:\d{2}:\d{2}\.\d{3}_pst")


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def script_bytes(path):
    raw = path.read_bytes()
    if not raw or len(raw) > 32768 or b"\0" in raw:
        raise ValueError(f"{path.name}: invalid script text")
    return raw.decode("utf-8").replace("\r\n", "\n").encode()


def seed_contents(package, scripts):
    spec = importlib.util.spec_from_file_location("receiver", scripts / SCRIPTS[1])
    receiver = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(receiver)
    delivery, names = receiver.read_sidecars(package)
    if POSE.fullmatch(delivery["stage"]) is None or re.fullmatch(r"[a-f0-9]{64}", delivery["authoritySha256"]) is None:
        raise ValueError("Unexpected pose or evidence identity")
    size = delivery["transfer"]["bytes"]
    if not isinstance(size, int) or not 0 < size <= 16 * 1024**3 or size % 512 != 0:
        raise ValueError("Transfer falls outside the device envelope")
    if (package / "ingressi.tar").stat().st_size != size:
        raise ValueError("Transfer size differs from the verified receipt")
    payload = {name: (package / name).read_bytes() for name in ("consegna.json", "stage.sof", "SHA256SUMS")}
    payload.update({name: script_bytes(scripts / name) for name in SCRIPTS})
    guest = payload[SCRIPTS[0]].decode()
    user = "#cloud-config\nruncmd:\n  - [bash, /usr/local/bin/dsg-scipost]\nwrite_files:\n"
    user += "  - path: /usr/local/bin/dsg-scipost\n    permissions: '0755'\n    content: |\n"
    user += "".join("      " + line + "\n" for line in guest.splitlines())
    instance = re.sub(r"[^a-z0-9-]", "-", delivery["stage"].lower())
    payload["user-data"] = user.encode()
    payload["meta-data"] = f"instance-id: dsg-a826-{instance}\nlocal-hostname: dsg-a826-scipost\n".encode()
    return delivery, names, payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("scripts", type=Path)
    parser.add_argument("wheel", type=Path)
    args = parser.parse_args()
    if sha(args.wheel) != WHEEL_SHA256:
        raise ValueError("ISO library differs from the known wheel")
    sys.path.insert(0, str(args.wheel))
    from pycdlib import PyCdlib

    delivery, names, payload = seed_contents(args.package, args.scripts)
    output = args.package / "seed.iso"
    first, second = PyCdlib(), PyCdlib()
    first.new(vol_ident="CIDATA", rock_ridge="1.09", interchange_level=3)
    for index, (name, data) in enumerate(payload.items()):
        first.add_fp(io.BytesIO(data), len(data), f"/FILE{index};1", rr_name=name)
    with output.open("xb") as stream:
        first.write_fp(stream)
    first.close()
    second.open(str(output))
    for name, data in payload.items():
        found = io.BytesIO()
        second.get_file_from_iso_fp(found, rr_path="/" + name)
        if found.getvalue() != data:
            raise ValueError(f"ISO member differs: {name}")
    second.close()
    proof = {
        "stage": delivery["stage"], "verifiedTransferMemberCount": len(names),
        "deliverySha256": sha(args.package / "consegna.json"),
        "seedSha256": sha(output), "seedBytes": output.stat().st_size,
        "members": {name: sha256(data).hexdigest() for name, data in payload.items()},
        "allIsoMembersReread": True, "recipeExecuted": False,
    }
    with (args.package / "seed-verificato.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(proof, out, sort_keys=True, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()