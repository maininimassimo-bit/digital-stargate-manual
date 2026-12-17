from hashlib import file_digest
import json
from pathlib import Path
import shutil
import stat
import sys

root=Path(sys.argv[1])
rows=[json.loads(line) for line in (root/"compressione.jsonl").read_text().splitlines()]
expected=json.loads((root/"intento.json").read_bytes())
summary=rows[-1]
assert summary["files"]==20==expected["count"]==len(rows)-1
assert {row["path"] for row in rows[:-1]}=={row["path"] for row in expected["files"]}
for row in rows[:-1]:
    p=Path(row["path"])
    st=p.lstat()
    assert row["identityUnchanged"] and st.st_size==row["logicalBytes"] and st.st_nlink==1
    assert st.st_file_attributes&stat.FILE_ATTRIBUTE_COMPRESSED
    with p.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==row["sha256"]
available=shutil.disk_usage("O:/").free
comparison=dict(freeBefore=summary["freeBefore"],freeAfter=available,
                reclaimedFileBytes=summary["reclaimedFileBytes"],replicasReread=20,
                marsTrackedMinimumBytes=698503168,marsTrackedHeadroomBytes=available-698503168,
                nativePeakMeasured=False,canonicalRecordsModified=False,pixInsightStarted=False)
out=Path(sys.argv[2])
with out.open("x",encoding="utf-8",newline="\n") as file:
    json.dump(comparison,file,sort_keys=True,indent=2)
    file.write("\n")
print(json.dumps(comparison))
