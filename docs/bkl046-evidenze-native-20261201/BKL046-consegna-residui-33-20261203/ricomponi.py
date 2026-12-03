from hashlib import sha256, sha1
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

source, dest, readback = map(Path, sys.argv[1:4])
expected_inventory = "3c7341bc63de070c7ea285b24c8ea708eb858b47370259723934424a4e4297bb"
inventory_raw = (source/"inventario-residui.json").read_bytes()
if sha256(inventory_raw).hexdigest() != expected_inventory:
    raise ValueError("Wrong source inventory")
items = json.loads(inventory_raw)["originals"]
receipt = json.loads(readback.read_bytes())
published = [r for r in items if r["ordinal"] == receipt["ordinal"]]
if (len(items) != 34 or len(published) != 1 or receipt["ordinal"] != 460
    or published[0]["sha256"] != receipt["sha256"] or published[0]["gitBlob"] != receipt["gitBlob"]
    or receipt["verifiedAfter"] != 675 or receipt["remaining"] != 33):
    raise ValueError("Wrong verified delta")
remaining = [r for r in items if r["ordinal"] != 460]
manifest = dict(schema="BKL046_HISTORICAL_RESIDUALS_33_V1", formerInventorySha256=expected_inventory,
                previousPublishedOriginal=receipt, originals=remaining)
manifest_bytes = (json.dumps(manifest,indent=2,ensure_ascii=False)+"\n").encode()
output = dest/"BKL046-originali-residui-33.zip"
temp = output.with_suffix(".partial")

def transfer(row, reader, writer=None):
    total = 0
    digest = sha256()
    blob = sha1(f"blob {row['bytes']}\0".encode())
    for block in iter(lambda:reader.read(1024*1024),b""):
        total += len(block)
        if total > row["bytes"]:
            raise ValueError("Member exceeds archived length")
        digest.update(block)
        blob.update(block)
        if writer is not None:
            writer.write(block)
    if total!=row["bytes"] or digest.hexdigest()!=row["sha256"] or blob.hexdigest()!=row["gitBlob"]:
        raise ValueError("Member differs from exact original")

def zip_info(name):
    item=ZipInfo(name,(1980,1,1,0,0,0))
    item.compress_type=ZIP_DEFLATED
    item.create_system=0
    return item

with ZipFile(source/"BKL046-originali-residui-34.zip") as original, ZipFile(temp,"x") as new:
    for row in remaining:
        with original.open(row["member"]) as reader, new.open(zip_info(row["member"]),"w") as writer:
            transfer(row,reader,writer)
    new.writestr(zip_info("inventario-residui-33.json"),manifest_bytes)
with ZipFile(temp) as reread:
    ids=[r["member"] for r in remaining]+["inventario-residui-33.json"]
    if reread.namelist()!=ids or reread.read(ids[-1])!=manifest_bytes:
        raise ValueError("Exact inventory changed on readback")
    for row in remaining:
        with reread.open(row["member"]) as reader:
            transfer(row,reader)
temp.rename(output)
with output.open("rb") as file:
    from hashlib import file_digest
    digest=file_digest(file,"sha256").hexdigest()
(dest/"inventario-residui-33.json").write_bytes(manifest_bytes)
print(json.dumps(dict(zipSha256=digest,zipBytes=output.stat().st_size,
                      membersReread=len(remaining),originalBytes=sum(r["bytes"] for r in remaining),
                      verifiedFromGitHub=675,scope=708,unverifiedFromGitHub=33),indent=2))
