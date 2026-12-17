"""Run the pinned v67 verifier with equivalent archive data stored on H."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def main(old, root, output):
    mapping=json.loads((root/"fonti.json").read_bytes())
    locations={row["name"]:Path(row["path"]) for row in mapping["archiveFiles"]}
    assert len(locations)==8 and all(path.stat().st_size==row["bytes"]
                                    for row in mapping["archiveFiles"]
                                    for path in (locations[row["name"]],))
    source=old/"verifica.py"
    raw=source.read_bytes()
    assert sha256(raw).hexdigest()==mapping["verifierSha256"]
    script=raw.decode()
    original='    path=archive_root/("BKL046-"+suffix)'
    assert script.count(original)==1
    script=script.replace(original,'    path=archive_location("BKL046-"+suffix)')
    saved=sys.argv
    try:
        sys.argv=[str(source),str(old),str(root),str(output)]
        exec(compile(script,str(source),"exec"),dict(__name__="v67_replay",archive_location=locations.__getitem__))
    finally:
        sys.argv=saved
    assert sha256(output.read_bytes()).hexdigest()==mapping["expectedLedgerSha256"]


if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))