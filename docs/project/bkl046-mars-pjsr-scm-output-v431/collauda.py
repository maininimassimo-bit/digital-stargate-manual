from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import tempfile
import zipfile

from albero_installato import ADMINS, OUTPUT, SID, SYSTEM, USERS, decode, manifest_rows, verify_installation


ARCHIVE = Path(r"U:\coordinatore-r4-bkl046\BKL046-MARS-PJSR-SCM-pacchetto-v427.zip")
ARCHIVE_PIN = "3af573d7dd414c1d60cf143bec4c857b0403ebf46c91b662973f018153f6fb6c"
MANIFEST = "7e28d2fed009599482975ab031e349808d56e24ec0783eea32a44fdfc1f2fb3b"


def run():
    with ARCHIVE.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == ARCHIVE_PIN
    move_source = Path(r"O:\BKL046-MARS-PJSR-SCM-scambio-albero-v430\scambia.py")
    move_raw = move_source.read_bytes()
    assert sha256(move_raw).hexdigest() == "bd3a900c2f71d1e171dcd312c8562b12a005ab09deef0a4240b1b6e5969bfe62"
    move = {}
    exec(compile(move_raw, str(move_source), "exec"), move)
    name = move["CONTROL"]
    attempt = "43100000000000000000000000000000"
    with tempfile.TemporaryDirectory(prefix="albero-", dir=Path(__file__).parent) as lab:
        parent = Path(lab).resolve()
        installation = parent / name
        installation.mkdir()
        original_report = b"fixture original probe report"
        (installation / "probe-result.json").write_bytes(original_report)
        root = parent / f"{name}.stage-{attempt}"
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
        output = root / OUTPUT

        def check(case):
            def describe(path, directory):
                flags = 3 if directory else 0
                rights = 0x1301bf if path == output else 0x1200a9
                if case == "output_read_only" and path == output:
                    rights = 0x1200a9
                if case == "writable_runtime" and path.name == "python.exe":
                    rights = 0x1301bf
                owner = SID if case == "service_owned_output" and path == output else ADMINS
                entries = [(ADMINS, flags, 0x1f01ff), (SYSTEM, flags, 0x1f01ff), (SID, flags, rights)]
                if path != output or case == "other_output_reader":
                    entries.append((USERS, flags, 0x1200a9))
                protected = not (case == "inherited_file_acl" and path.name == "python.exe")
                return dict(owner=owner, protected=protected, entries=entries)
            return verify_installation(root, raw, MANIFEST, config, describe)

        def rejected(case, prefix):
            try:
                check(case)
            except ValueError as error:
                assert str(error).startswith(prefix), (case, error)
            else:
                raise RuntimeError(case)

        rejected("missing_output", "PAYLOAD_MISSING")
        output.mkdir()
        result = check("valid")
        (output / "bootstrap.dpapi.json").write_bytes(b"fixture prior attempt")
        rejected("old_bundle", "PAYLOAD_UNEXPECTED")
        (output / "bootstrap.dpapi.json").unlink()

        cases = ["output_read_only", "writable_runtime", "service_owned_output",
                 "other_output_reader", "inherited_file_acl"]
        for case in cases:
            rejected(case, "PAYLOAD_INSTALL_ACL")
        assert check("valid") == result
        identity = move["identity"]
        original_id, candidate_id = identity(installation), identity(root)
        state_checks = []

        def confirm_disabled():
            state_checks.append("Disabled")

        def confirm_intent():
            state_checks.append("intent")

        retired = move["exchange_tree"](parent, attempt, parent_id=identity(parent),
                                       original_id=original_id, candidate_id=candidate_id,
                                       require_disabled=confirm_disabled, verify_intent=confirm_intent)
        assert state_checks == ["intent", "Disabled", "intent", "Disabled", "Disabled", "intent"]
        assert identity(retired) == original_id and (retired / "probe-result.json").read_bytes() == original_report
        root = installation
        output = root / OUTPUT
        assert check("valid") == result
        result.pop("payloadIdentity")
    result.update(host=os.environ["COMPUTERNAME"], archiveSha256=ARCHIVE_PIN, ntfs=True,
                  aclDescriptorsSimulated=True, serviceUsed=False, verifiedBeforeAndAfterTreeMove=True,
                  cases=["missing_output", "old_bundle", *cases])
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    run()

