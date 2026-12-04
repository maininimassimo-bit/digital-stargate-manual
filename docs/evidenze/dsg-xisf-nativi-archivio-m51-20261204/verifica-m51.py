from hashlib import file_digest,sha256
from io import BytesIO
import json
from pathlib import Path
import struct
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile

GATE, ARCHIVE, MATERIAL, DEPS = map(Path,sys.argv[1:])
NS="{http://www.pixinsight.com/xisf}"
W,H=2752,2160

def digest(raw):
    return sha256(raw).hexdigest()

def verified(path,pin,length=None):
    raw=path.read_bytes()
    if digest(raw)!=pin or (length is not None and len(raw)!=length):
        raise ValueError(f"Pin differs for {path.name}")
    return raw

def reading(data, kind, np):
    if data[:8]!=b"XISF0100":
        raise ValueError("Invalid XISF magic")
    length,reserved=struct.unpack_from("<II",data,8)
    if reserved or not 1<=length<=2**21:
        raise ValueError("Invalid XISF header")
    root=ET.fromstring(data[16:16+length])
    children=root.findall(NS+"Image")
    if len(children)!=1 or root.tag!=NS+"xisf":
        raise ValueError("Unexpected XISF image count")
    image=children[0]
    if (image.get("geometry")!=f"{W}:{H}:1" or image.get("sampleFormat")!=kind or
            image.get("byteOrder","little")!="little" or image.get("compression") or
            image.get("colorSpace")!="Gray"):
        raise ValueError("XISF image profile differs")
    mode,offset,count=image.get("location").split(":")
    offset,count=int(offset),int(count)
    dtype=np.dtype("<f8" if kind=="Float64" else "<u2")
    if mode!="attachment" or offset<16+length or offset+count>len(data) or count!=W*H*dtype.itemsize:
        raise ValueError("XISF attachment bounds differ")
    end=offset+count
    thumbnails=list(image.findall(NS+"Thumbnail"))
    tail=len(data)-end
    if tail:
        if len(thumbnails)!=1 or thumbnails[0].get("sampleFormat","UInt8")!="UInt8" or thumbnails[0].get("compression") or thumbnails[0].get("location")!=f"attachment:{end}:{tail}":
            raise ValueError("Unexpected XISF tail")
        w,h,c=map(int,thumbnails[0].attrib["geometry"].split(":"))
        if min(w,h,c)<1 or w*h*c!=tail:
            raise ValueError("Thumbnail byte count differs")
    elif thumbnails:
        raise ValueError("Unexpected thumbnail")
    properties=list(root.iter(NS+"Property"))
    creator=next((node.get("value",node.text or "") for node in properties
                  if node.get("id")=="XISF:CreatorApplication"),"")
    return np.frombuffer(data,dtype=dtype,offset=offset,count=W*H),dict(
        sampleFormat=kind,geometry=image.get("geometry"),byteOrder=image.get("byteOrder","little"),
        attachmentOffset=offset,thumbnailBytes=tail,compressed=False,creatorMentionsPixInsight="pixinsight" in creator.lower(),
        spfcProperties=sum(node.get("id","").startswith("PCL:SPFC:") for node in properties))


def main():
    sys.path.insert(0,str(DEPS))
    import numpy as np
    gate_raw=verified(GATE/"GATE-OUTCOME.json","ef0110eadcdee843d26b56248442b9af454f60c2bc44352930ce84c042c43e29")
    gate=json.loads(gate_raw)
    if gate["selectedGroupRef"]!="CAL-SERIES-04" or gate["sourceFrames"]!=10 or not gate["commonLeaseReleased"] or gate["scientificAcceptance"]:
        raise ValueError("Not the historical M51 descriptive operation")
    reports=json.loads(verified(GATE/"ARCHIVE-VERIFIED.json","03997e5ffd17fed2d793a0fd61c659f86390a631b088a61d6227d87f4d9251ee"))
    archive_pin=reports["archive"]
    archive_raw=verified(ARCHIVE,archive_pin["sha256"],archive_pin["byteLength"])
    manifest=json.loads(verified(GATE/"ARCHIVE-MEMBERS.json","82f8a90cb754b823be295154a6ed624eb0d3bc6bbfc962d5a45ddaa819f252ec"))
    operation=gate["operationRef"]
    maps={}
    candidates={}
    with ZipFile(BytesIO(archive_raw)) as bundle:
        for role in ("mean","variance"):
            path=f"native-bundle/run/native-retained/{operation}/work/group-0-{role}.xisf"
            row,=[row["source"] for row in manifest if row["member"]==path]
            data=bundle.read(path)
            if len(data)!=row["byteLength"] or digest(data)!=row["sha256"]:
                raise ValueError("Archived native map differs")
            maps[role],layout=reading(data,"Float64",np)
            candidates[role]=dict(sha256=digest(data),byteLength=len(data),layout=layout)
    mat=json.loads(verified(MATERIAL/"material.json","c4a89d5fa979de38ac264d8cf619c44204cc35fdfc6fe7bd353d73a1bc1e8120"))
    pin=mat["f06Storage"]["custody"]
    records=json.loads(verified(Path(pin["path"]),pin["sha256"],pin["byteLength"]))
    copies=records["copies"]
    if [row["inputRef"] for row in copies]!=[f"CAL-{k:03d}" for k in range(10,20)]:
        raise ValueError("Wrong set of native reference input refs")
    total=np.zeros(W*H,dtype=np.uint64)
    squares=np.zeros(W*H,dtype=np.uint64)
    metrics={}
    for row in copies:
        frame,layout=reading(verified(Path(row["path"]),row["sha256"],row["byteLength"]),"UInt16",np)
        integer=frame.astype(np.uint64)
        total+=integer
        squares+=integer*integer
        metrics[row["inputRef"]]=dict(sha256=row["sha256"],layout=layout)
    n=len(copies)
    mean=total.astype(np.float64)/(n*65535)
    variance=(n*squares-total*total).astype(np.float64)/(n*(n-1)*65535**2)
    for role,expected in (("mean",mean),("variance",variance)):
        observed=maps[role]
        maximum=float(np.max(abs(expected-observed)))
        if not np.isfinite(observed).all() or maximum>2e-15:
            raise ValueError(f"Archived map differs numerically: {role} {maximum}")
        candidates[role].update(maxAbsError=maximum, comparedSamples=int(observed.size),
                                exactMatches=int(np.count_nonzero(expected==observed)))
    print(json.dumps(dict(group=gate["selectedGroupRef"],archivedOperationRef=operation,
                          archiveSha256=digest(archive_raw),candidateMaterialSha256="c4a89d5fa979de38ac264d8cf619c44204cc35fdfc6fe7bd353d73a1bc1e8120",
                          nativeMaps=candidates,stagedInputFrames=metrics,integerAccumulation=True,
                          nativeLegacyBuild="1.9.5 build 1706",
                          qualifiedForSpfcSerialization=False,nativeExecutions=0,admissionRequested=False,
                          scientificClosures=0),sort_keys=True,indent=2))

if __name__=="__main__":
    main()
