from hashlib import file_digest,sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

root, dest=map(Path,sys.argv[1:])
capsule=root/"DSG-Shared-BKL046-v1146-report-bytes-0de09c8607a6/BKL046-v1146-report-source-bytes.zip"
with capsule.open("rb") as stream:
    if file_digest(stream,"sha256").hexdigest()!="8f70099108fc3a0ca90341f681eb5d9d763096af7528d4ec6043779a34f1ec60":
        raise ValueError("Capsule checksum mismatch")
pattern=re.compile(r"""(?i)(?:[a-z]:[\\/]|\\\\[\w.]|https?://|[\w.+-]+@[\w-]+\.[\w.-]+|password|passphrase|api.?key|private.?key|authorization:|bearer\s|(?:\b(?:SGR|GH[PORSU]|GITHUB_PAT|SK)-?[A-Za-z0-9_]{20,}\b))""")
wanted=(*range(347,354),355,359,360,*range(363,367),*range(368,372),373,374,377,*range(381,390),391,392,395)
dest.mkdir()
with ZipFile(capsule) as z:
    mapping={row["ordinal"]:row for row in json.loads(z.read("manifest.json"))["reports"]}
    for number in wanted:
        row=mapping[number]
        leaf=row["filename"]
        pin=row["sha256"]
        raw=z.read(f"objects/{pin}.json")
        if sha256(raw).hexdigest()!=pin:
            raise ValueError("Object checksum mismatch")
        if pattern.search(raw.decode("utf-8")):
            raise ValueError(f"Sensitive or external content marker: ordinal {number}")
        value=json.loads(raw)
        print(json.dumps({"ordinal":number,"file":leaf,"keys":list(value),
                          "scope":{key:val for key,val in value.items()
                                   if isinstance(val,(bool,int,float)) or (isinstance(val,str) and len(val)<140 and key not in ("sha256","protocolSha256"))}},
                         ensure_ascii=True)[:1100])
        with (dest/leaf).open("xb") as writer:
            writer.write(raw)
