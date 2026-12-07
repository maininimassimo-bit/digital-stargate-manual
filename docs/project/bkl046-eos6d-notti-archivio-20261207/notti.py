"""Read the Canon capture time from bounded ZIP member prefixes."""
import ast
from collections import Counter
import concurrent.futures
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import struct
import sys
import time
from urllib.request import Request, urlopen
from zipfile import ZipFile
import zlib

root = Path(__file__).parent
scope = {"__file__": str(root/"inventario.py")}
source = (root/"inventario.py").read_text(encoding="utf-8")
exec(compile(source[:source.index("\nreport = {}")], scope["__file__"], "exec"), scope)
base, output = scope["base"], scope["output"]
exif_file = base/"BKL046-CFA-IC1805-v1/audit_raw.py"
exif_source = exif_file.read_bytes()
if sha256(exif_source).hexdigest() != "b8d75d6cad057ebe33539f52df3a408184706f9a5d45ec55c491133df87d3ee2":
    raise ValueError("Frozen EXIF parser differs")


def require(ok, message):
    if not ok:
        raise ValueError(message)


env = dict(struct=struct, require=require)
nodes = [node for node in ast.parse(exif_source).body
         if isinstance(node, ast.FunctionDef) and node.name=="exif"]
require(len(nodes)==1, "Missing EXIF function")
exec(compile(ast.Module(body=nodes, type_ignores=[]), str(exif_file), "exec"), env)
exif = env["exif"]
prefix_size = 8192
sources = {
    "M51": ("WhirlpoolGalaxy.zip", '"10796a5de-5df0ec3d12b22"', "BKL046-CFA-Whirlpool-EOS6D-v1"),
    "Leo": ("LeoTriplett.zip", '"c9a94fb7-5df0ef0baeb0b"', "BKL046-Leo-RAW-indipendente-20261203"),
}
evidence = root/"prefissi"
evidence.mkdir(exist_ok=True)


def decode(raw, member):
    sig, ver, flags, method, _, _, crc, packed, unpacked, name_len, extra_len = struct.unpack_from("<4s5H3I2H", raw)
    require(sig==b"PK\x03\x04" and method==member.compress_type and flags==member.flag_bits and not flags&1,
            "ZIP local header mismatch")
    require(raw[30:30+name_len].decode("utf-8" if flags&2048 else "cp437")==member.filename,
            "ZIP local name mismatch")
    if not flags&8:
        require(crc==member.CRC and packed in (member.compress_size,0xffffffff)
                and unpacked in (member.file_size,0xffffffff), "ZIP local sizes or CRC mismatch")
    start = 30+name_len+extra_len
    require(start < len(raw), "No compressed prefix")
    body = raw[start:min(start+member.compress_size,len(raw))]
    if method==8:
        blob = zlib.decompressobj(-15).decompress(body,32768)
    elif method==0:
        blob = body
    else:
        raise ValueError("Unsupported ZIP compression")
    obs = exif(blob)
    require(obs["model"]=="Canon EOS 6D" and obs["secondsDenominator"]>0,
            "Unexpected exposure metadata")
    datetime.strptime(obs["dateTimeOriginal"],"%Y:%m:%d %H:%M:%S")
    return obs


def read_member(url, etag, size, member, stash):
    start = member.header_offset
    end = start+prefix_size-1
    existing = stash.is_file()
    if existing:
        raw = stash.read_bytes()
    else:
        for retry in range(3):
            try:
                request = Request(url, headers={"If-Match":etag, "Range":f"bytes={start}-{end}",
                    "Accept-Encoding":"identity", "User-Agent":"BKL046 archive metadata research"})
                with urlopen(request,timeout=12) as response:
                    require(response.status==206 and response.headers["ETag"]==etag
                            and response.headers["Content-Range"]==f"bytes {start}-{end}/{size}"
                            and response.headers["Content-Length"]==str(prefix_size), "Range or origin differs")
                    raw = response.read(prefix_size+1)
                break
            except OSError:
                if retry==2:
                    raise
                time.sleep(2**retry)
    require(len(raw)==prefix_size, "Invalid range length")
    obs = decode(raw,member)
    if not existing:
        with stash.open("xb") as target:
            target.write(raw)
    return dict(member=member.filename, offset=start, prefixBytes=prefix_size,
                prefixSha256=sha256(raw).hexdigest(), **obs)


report = {}
for field, (leaf, etag, bank) in sources.items():
    tail, size, digest = scope["config"][field]
    raw = tail.read_bytes()
    require(len(raw)==65536 and sha256(raw).hexdigest()==digest,"Frozen ZIP tail changed")
    with ZipFile(scope["Tail"](raw,size)) as archive:
        members = sorted((m for m in archive.infolist() if PurePosixPath(m.filename).suffix.casefold()==".cr2"
                          and "lights" in tuple(p.casefold() for p in PurePosixPath(m.filename).parts[:-1])),
                         key=lambda item:item.filename)
    require(len(members)==len({m.filename for m in members})=={"M51":159,"Leo":105}[field],"Light roster changed")
    url = "https://amor.cms.hu-berlin.de/~rodrigus/Resources/"+leaf
    original = base/bank/"originali"
    prior = json.loads((original/"acquisizione.json").read_bytes())
    by_member = {m.filename:m for m in members}
    checks = {}
    for item in prior["samples"]:
        archived = (original/item["file"]).read_bytes()
        require(sha256(archived).hexdigest()==item["sha256"],"Archived exposure differs")
        key = item["member"]
        observed = read_member(url,etag,size,by_member[key],evidence/(field+"-"+PurePosixPath(key).stem+".bin"))
        require(all(observed[tag]==value for tag,value in exif(archived).items()),"Range EXIF differs from full CR2")
        checks[key] = observed
    print(field, "three known full-file controls verified", flush=True)

    def visit(member):
        if member.filename in checks:
            return checks[member.filename]
        name = field+"-"+PurePosixPath(member.filename).stem+".bin"
        return read_member(url,etag,size,member,evidence/name)

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        observations = []
        for i, record in enumerate(pool.map(visit,members),1):
            observations.append(record)
            if i%32==0:
                print(field, f"{i}/{len(members)}", flush=True)
    parsed = [datetime.strptime(r["dateTimeOriginal"],"%Y:%m:%d %H:%M:%S") for r in observations]
    report[field] = dict(originUrl=url, originETag=etag, originBytes=size, tailSha256=digest,
                         exposures=len(parsed), exactFullRawControls=len(checks),
                         localExifDates=dict(Counter(t.date().isoformat() for t in parsed)),
                         firstLocalExif=min(parsed).isoformat(), lastLocalExif=max(parsed).isoformat(),
                         observations=observations)
result = dict(schema="BKL046_6D_ARCHIVED_EXIF_NIGHT_CENSUS_V1", fields=report, nativeExecutions=0,
              scientificClosures=0, prefixBytesPerMember=prefix_size, fullImageTransfer=False,
              sensorIdentityIndependentlyCertified=False)
with output.open("x", encoding="utf-8", newline="\n") as out:
    json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")