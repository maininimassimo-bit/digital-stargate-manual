"""Restore the original v571 ZIP bytes from pinned Git blobs and a local supplement."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest,sha1,sha256
import json
from pathlib import Path
import struct
import sys
import zipfile
import zlib

base, root, mode, destination = sys.argv[1:]
base, root, destination = map(Path,(base,root,destination))
old = base/"BKL046-v571-local-capsule-v1/BKL046-v571-v1146-capsula-locale.zip"
bank = base/"BKL046-v571-Rilettura-Remota-Combinata-20261206"
pins = {
    "original": "16276ed6372b09cec3f600cb0a0f77359b95c47c6367b42d98e0dd09d4d345fd",
    "remoteResult": "60ddee2ed6899d30960a5c05d5bd4ee0c712e55127ceeb1017ed060fb955dabe",
    "remoteVerifier": "99761376b91446aaa85c86ff4a69516f3a1d69bbad705b03900a0079a2022560",
    "index": "d7c61dbebc334275eb52be3476bbf06bf2b2b3b521d1c79659d5d48e1055a76b",
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(value):
    return sha256(value).hexdigest()


def read(path,key):
    raw = path.read_bytes()
    require(digest(raw)==pins[key],f"Frozen source differs: {key}")
    return raw


def encode(obj):
    return (json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def pin_stream(path):
    with path.open("rb") as src:
        return file_digest(src,"sha256").hexdigest()


def framed_write(z,name,data):
    entry = zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
    entry.compress_type = zipfile.ZIP_STORED
    z.writestr(entry,data)


def write_supplement():
    read(bank/"riscontro.json","remoteResult")
    remote = json.loads(read(bank/"riscontro.json","remoteResult"))
    index = json.loads(read(base/"BKL046-v571-Catena-Git-Membri-8660589a6167/riscontro.json","index"))["members"]
    roles = {row["member"]:(key,row) for key,row in index.items() if key.startswith("capsule/")}
    require(pin_stream(old)==pins["original"] and len(roles)==32,"Original capsule differs")
    rows = []
    with old.open("rb") as source,zipfile.ZipFile(old) as capsule,zipfile.ZipFile(destination,"x") as supplement:
        infos = sorted(capsule.infolist(),key=lambda m:m.header_offset)
        require(len(infos)==len(roles) and {m.filename for m in infos}==set(roles),"Member roster differs")
        cursor = 0
        for i, member in enumerate(infos):
            key, row = roles[member.filename]
            source.seek(member.header_offset)
            header = source.read(30)
            sig,_,flags,method,_,_,_,_,_,name_len,extra_len = struct.unpack("<4s5H3I2H",header)
            require(sig==b"PK\x03\x04" and method==8==member.compress_type and flags==member.flag_bits,
                    "Unexpected ZIP framing")
            data_start = member.header_offset+30+name_len+extra_len
            source.seek(cursor)
            framing = source.read(data_start-cursor)
            packed = source.read(member.compress_size)
            require(len(packed)==member.compress_size,"Truncated compressed stream")
            cursor = data_start+len(packed)
            prefix = f"{i:02d}"
            framed_write(supplement,f"framing/{prefix}.bin",framing)
            location = remote["available"].get(key)
            if location is None:
                saved = f"streams/{prefix}.bin"
                with capsule.open(member) as uncompressed:
                    witness = file_digest(uncompressed,"sha256").hexdigest()
                    require(witness==row["sha256"] and uncompressed.tell()==row["size"],
                            "Uncompressed residual digest differs")
                framed_write(supplement,saved,packed)
                role = dict(representation="localCompressedStream",entry=saved)
            else:
                require(location["carrier"]=="gitBlob" and location["blob"]==row["gitBlobOid"]
                        and location["bytes"]==row["size"] and location["sha256"]==row["sha256"],
                        "Remote member link differs")
                role = dict(representation="remoteGitBlob",oid=location["blob"])
            rows.append(dict(member=member.filename,id=key,bytes=row["size"],sha256=row["sha256"],
                             compressedBytes=len(packed),compressedSha256=digest(packed),
                             framing=f"framing/{prefix}.bin",framingSha256=digest(framing),**role))
        source.seek(cursor)
        terminal = source.read()
        require(len(rows)==32 and Counter(r["representation"] for r in rows)==
                {"remoteGitBlob":22,"localCompressedStream":10},"Recovery scope differs")
        framed_write(supplement,"framing/terminal.bin",terminal)
        framed_write(supplement,"plan.json",encode(dict(pins=pins,sourceCommit=remote["commit"],
            originalBytes=old.stat().st_size,terminalSha256=digest(terminal),rows=rows)))
    print("supplement",destination.stat().st_size,pin_stream(destination))


def verify(filename):
    source_script = read(bank/"verifica-remoto.py","remoteVerifier")
    context = {"__name__":"read_only_v571"}
    exec(compile(source_script,"pinned_github_readback.py","exec"),context)
    proof = json.loads(read(bank/"riscontro.json","remoteResult"))
    index = json.loads(read(base/"BKL046-v571-Catena-Git-Membri-8660589a6167/riscontro.json","index"))["members"]
    with zipfile.ZipFile(filename) as supplement:
        plan = json.loads(supplement.read("plan.json"))
        require(plan["pins"]==pins and plan["sourceCommit"]==proof["commit"],"Plan differs")
        uses = [row for row in plan["rows"] if row["representation"]=="remoteGitBlob"]
        locals_ = [row for row in plan["rows"] if row["representation"]=="localCompressedStream"]
        require(len(uses)==22 and len(locals_)==10 and len(plan["rows"])==32,"Plan count differs")
        require(set(r["id"] for r in locals_)=={k for k in proof["unresolved"] if k.startswith("capsule/")},
                "Residual roster differs")
        for r in plan["rows"]:
            actual = index[r["id"]]
            require((r["member"],r["sha256"],r["bytes"])==(actual["member"],actual["sha256"],actual["size"]),
                    "Member identity differs")
            if r in uses:
                require(r["oid"]==proof["available"][r["id"]]["blob"]==actual["gitBlobOid"],"Git OID differs")
        git = context["api"](f"repos/{proof['repo']}/git/trees/{proof['commit']}?recursive=1")
        require(not git["truncated"],"Historical tree is truncated")
        oids = {r["sha"] for r in git["tree"] if r["type"]=="blob"}
        require({r["oid"] for r in uses}<=oids,"Git object is missing from the frozen tree")
        with ThreadPoolExecutor(max_workers=5) as pool:
            rr = list(pool.map(context["fetch"],(r["oid"] for r in uses)))
        blobs = dict(zip((r["id"] for r in uses),rr,strict=True))
        result_zip = destination/"v571-ricostruito.zip"
        with result_zip.open("xb") as target:
            for row in plan["rows"]:
                prefix = supplement.read(row["framing"])
                require(digest(prefix)==row["framingSha256"],"ZIP framing differs")
                if row["representation"]=="remoteGitBlob":
                    raw = blobs[row["id"]]
                    require(digest(raw)==row["sha256"] and len(raw)==row["bytes"],"Remote member differs")
                    compressor = zlib.compressobj(6,zlib.DEFLATED,-15)
                    packed = b"".join([compressor.compress(raw[offset:offset+1024**2])
                                      for offset in range(0,len(raw),1024**2)]+[compressor.flush()])
                else:
                    packed = supplement.read(row["entry"])
                require(len(packed)==row["compressedBytes"] and digest(packed)==row["compressedSha256"],
                        "Compressed member identity differs")
                target.write(prefix)
                target.write(packed)
            terminal = supplement.read("framing/terminal.bin")
            require(digest(terminal)==plan["terminalSha256"],"Central directory bytes differ")
            target.write(terminal)
    actual = pin_stream(result_zip)
    require(actual==pins["original"] and result_zip.stat().st_size==plan["originalBytes"],
            "Reconstructed archive differs bytewise")
    report = dict(schema="BKL046_V571_EXACT_CONTAINER_RECOVERY_V1",originalCapsuleSha256=actual,
                  reconstructedZipBytes=result_zip.stat().st_size,sourceCommit=proof["commit"],
                  remoteDirectMembers=22,localCompressedStreams=10,memberFramingRecovered=True,
                  supplementBytes=filename.stat().st_size,supplementSha256=pin_stream(filename),
                  completeFromRemoteOnly=False,publisherInvoked=False,uploadPerformed=False,
                  scientificClosures=0)
    with (destination/"riscontro.json").open("xb") as receipt:
        receipt.write(encode(report))
    print(json.dumps(report),flush=True)


if mode=="supplement":
    write_supplement()
elif mode=="verify":
    supplement = root/"supplemento-locale.zip"
    destination.mkdir()
    verify(supplement)
else:
    raise ValueError("Unexpected mode")