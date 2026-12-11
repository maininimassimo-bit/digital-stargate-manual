from hashlib import sha256
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory


root = Path(__file__).parent
api = runpy.run_path(str(root / "replica.py"))
selection_raw = (root / "selezione.json").read_bytes()
selection = json.loads(selection_raw)["records"]
with TemporaryDirectory() as work:
    work = Path(work)
    input_folder = work / "source"
    input_folder.mkdir()
    rows = {group: [] for group in selection}
    for group, members in selection.items():
        for member in members:
            oid = member["md5sum"]
            file = oid + ".fits"
            value = oid.encode("ascii")
            (input_folder / file).write_bytes(value)
            rows[group].append({"archiveMd5": oid, "file": file, "sha256": sha256(value).hexdigest()})
    input_receipt = input_folder / "acquisizione.json"
    receipt = {"selectionSha256": sha256(selection_raw).hexdigest(), "records": rows}
    input_receipt.write_text(json.dumps(receipt), encoding="utf-8")
    target = work / "verified"
    assert api["replicate"](input_folder, target) == 8
    for leaf in target.iterdir():
        assert leaf.read_bytes() == (input_folder / leaf.name).read_bytes()

    (input_folder / rows["after"][0]["file"]).write_bytes(b"modified")
    try:
        api["replicate"](input_folder, work / "modified")
    except ValueError as error:
        assert str(error) == "Source flat digest differs"
    else:
        raise AssertionError("Corruption accepted")
    assert not (work / "modified" / "acquisizione.json").exists()
    del receipt["records"]["after"]
    input_receipt.write_text(json.dumps(receipt), encoding="utf-8")
    try:
        api["replicate"](input_folder, work / "missing")
    except ValueError as error:
        assert str(error) == "Flat receipt does not cover both frozen groups"
    else:
        raise AssertionError("Incomplete receipt accepted")
    assert not (work / "missing").exists()
print(json.dumps({"frozenRosterReplicated": 8, "alteredContentRefused": True,
                  "incompleteReceiptRefused": True, "usesSyntheticPayloads": True}, indent=2))
