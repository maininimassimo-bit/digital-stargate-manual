"""Exercise package readback on an independent local NTFS lab."""
from hashlib import file_digest
import json
import os
from pathlib import Path
import tempfile
import zipfile

from albero import decode, manifest_rows, verify_tree


MANIFEST = "7e28d2fed009599482975ab031e349808d56e24ec0783eea32a44fdfc1f2fb3b"
ARCHIVE = Path(r"U:\coordinatore-r4-bkl046\BKL046-MARS-PJSR-SCM-pacchetto-v427.zip")
ARCHIVE_PIN = "3af573d7dd414c1d60cf143bec4c857b0403ebf46c91b662973f018153f6fb6c"


def rejected(root, raw, manifest, config, prefix):
    try:
        verify_tree(root, raw, manifest, config)
    except ValueError as error:
        if str(error).startswith(prefix):
            return
        raise
    raise RuntimeError("Unexpected acceptance " + prefix)


def run():
    with ARCHIVE.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == ARCHIVE_PIN
    with tempfile.TemporaryDirectory(prefix="albero-", dir=Path(__file__).parent) as lab:
        root = Path(lab).resolve() / "payload"
        root.mkdir()
        with zipfile.ZipFile(ARCHIVE) as package:
            raw = package.read("manifest-candidato.json")
            config = decode(raw)["configurationSha256"]
            files, _ = manifest_rows(raw, MANIFEST, config)
            for name in files:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("xb") as stream:
                    stream.write(package.read("payload/" + name))
        result = verify_tree(root, raw, MANIFEST, config)
        rejected(root, raw + b" ", MANIFEST, config, "PAYLOAD_MANIFEST_PIN")
        rejected(root, raw, MANIFEST, "0" * 64, "PAYLOAD_MANIFEST")
        extra = root / "extra"
        extra.mkdir()
        rejected(root, raw, MANIFEST, config, "PAYLOAD_UNEXPECTED")
        extra.rmdir()

        sample = root / "worker-config.json"
        original = sample.read_bytes()
        sample.unlink()
        rejected(root, raw, MANIFEST, config, "PAYLOAD_MISSING")
        sample.write_bytes(bytes([original[0] ^ 1]) + original[1:])
        rejected(root, raw, MANIFEST, config, "PAYLOAD_HASH")
        sample.write_bytes(original + b" ")
        rejected(root, raw, MANIFEST, config, "PAYLOAD_SIZE")
        sample.write_bytes(original)

        alias = root.parent / "alias"
        os.link(sample, alias)
        rejected(root, raw, MANIFEST, config, "PAYLOAD_HARDLINK")
        alias.unlink()
        renamed = sample.with_name("temporary-case")
        sample.rename(renamed)
        upper = sample.with_name(sample.name.upper())
        renamed.rename(upper)
        rejected(root, raw, MANIFEST, config, "PAYLOAD_UNEXPECTED")
        upper.rename(renamed)
        renamed.rename(sample)
        assert verify_tree(root, raw, MANIFEST, config)["payloadIdentity"] == result["payloadIdentity"]
    result.pop("payloadIdentity")
    result.update(host=os.environ["COMPUTERNAME"], archiveSha256=ARCHIVE_PIN,
                  cases=["manifest_pin", "config_pin", "unexpected_directory", "missing_file",
                         "same_length_tamper", "size_change", "external_hardlink", "case_alias"],
                  scope="local NTFS isolated fixture", serviceUsed=False, admissionRequested=False)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    run()

