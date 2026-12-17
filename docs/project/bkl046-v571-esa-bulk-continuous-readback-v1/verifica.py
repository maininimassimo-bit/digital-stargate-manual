import csv
from hashlib import file_digest, sha256
import gzip
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

sys.path.insert(0, sys.argv.pop(1))
import numpy as np
from astropy.io.votable import parse_single_table

SID = "4458990005388621952"
CAPSULE = "16276ed6372b09cec3f600cb0a0f77359b95c47c6367b42d98e0dd09d4d345fd"
WRAPPER = "a8851494610614b3fbb5606b2f6795186331466834a2cdc1f0b12fb51b961a03"
XML = "5ce3f1bba76a21f8ea598118506254165c24688551974e7c969e8eaf0c36435a"
AIP = "b96d443262799621f6683ffd3b568de17aac258b7e8cc51a7f0bb5034b27ea93"
SHARD = "XpContinuousMeanSpectrum_506183-507173.csv.gz"
EXPECTED = "d47bde0c9af2d8c99a60e0d1c71b9e6a018a1c35aaa16d4b2cdcacd97406c1f2"


def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def seal(path, result):
    raw=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode("utf-8")
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as f:
            f.write(raw)


def locate(path,source):
    target=source.encode("ascii")+b","
    selected=[]
    rows=0
    with gzip.open(path,"rb") as f:
        for line in f:
            if not line.startswith(b"#"):
                header=next(csv.reader([line.decode("ascii").rstrip()]))
                break
        if len(header)!=26 or header[0]!="source_id":
            raise ValueError("Unexpected ESA CSV columns")
        # Read the entire gzip stream to verify the trailer and source uniqueness.
        for line in f:
            rows+=1
            if line.startswith(target):
                selected.append(line.rstrip(b"\r\n"))
    if len(selected)!=1:
        raise ValueError("Unexpected number of source rows")
    values=next(csv.reader([selected[0].decode("ascii")]))
    return header, dict(zip(header,values,strict=True)), rows, sha256(selected[0]).hexdigest()


def normalized(raw, reference):
    if isinstance(raw,bytes):
        raw=raw.decode("ascii")
    if isinstance(raw,str):
        if reference.ndim:
            array=raw.strip()
            if array[0]=="{" and array[-1]=="}":
                array="["+array[1:-1]+"]"
            raw=json.loads(array)
        elif reference.dtype.kind in "iu":
            # Avoid converting 64-bit identifiers through IEEE binary64.
            raw=int(raw)
    return np.asarray(raw,dtype=reference.dtype)


def compare(raw,reference):
    seen=normalized(raw,reference)
    if seen.shape!=reference.shape:
        raise ValueError(f"Shape differs: {seen.shape} vs {reference.shape}")
    bad=~(seen==reference)
    if reference.dtype.kind=="f":
        bad &= ~(np.isnan(seen)&np.isnan(reference))
    result=dict(elements=int(reference.size),dtype=str(reference.dtype),
                exactValueMatch=not bool(np.any(bad)),differentElements=int(np.count_nonzero(bad)))
    if np.any(bad) and reference.dtype.kind=="f":
        diff=np.abs(seen[bad].astype(float)-reference[bad].astype(float))
        result["maxFiniteAbsoluteDifference"]=float(diff.max()) if np.isfinite(diff).all() else None
    return result


def main():
    base,capsule,aip=map(Path,sys.argv[1:])
    for path,pin in ((base/SHARD,EXPECTED),(capsule,CAPSULE),(aip,AIP)):
        if sha(path)!=pin:
            raise ValueError(f"Pinned file changed: {path}")
    partitions=json.loads((base/"partizioni.json").read_bytes())
    entry=partitions["files"]["xp_continuous_mean_spectrum"]
    hp=int(SID)>>43
    if (partitions["sourceId"]!=SID or partitions["healpix8"]!=hp or not 506183<=hp<=507173
            or not entry["key"].endswith("/"+SHARD) or (base/SHARD).stat().st_size!=entry["bytes"]):
        raise ValueError("ESA partition identity changed")
    with ZipFile(capsule) as outer:
        with ZipFile(BytesIO(outer.read("objects/Prove-GaiaXPy-campionamento-reale-v3.zip"))) as stored:
            historical=stored.read(f"real/Source-ESA-XP_CONTINUOUS-{SID}-v1.zip")
    if sha256(historical).hexdigest()!=WRAPPER:
        raise ValueError("Historical ESA wrapper differs")
    with ZipFile(BytesIO(historical)) as z:
        key=f"XP_CONTINUOUS_Gaia_DR3_{SID}.xml"
        if z.namelist()!=[key]:
            raise ValueError("Historical XML inventory differs")
        xml=z.read(key)
    if sha256(xml).hexdigest()!=XML:
        raise ValueError("Historical XML differs")
    original=parse_single_table(BytesIO(xml)).to_table(use_names_over_ids=True)
    mirror=parse_single_table(aip).to_table(use_names_over_ids=True)
    for table in (original,mirror):
        if len(table)!=1 or int(table["source_id"][0])!=int(SID):
            raise ValueError("Reference source differs")
    fields,target,count,row_hash=locate(base/SHARD,SID)
    if fields!=original.colnames or set(fields)-set(mirror.colnames):
        raise ValueError("Numerical field roster differs")
    results={}
    for name in fields:
        reference=np.asarray(original[name][0])
        results[name]=dict(esaBulk=compare(target[name],reference),aip=compare(mirror[name][0],reference))
    report=dict(schema="BKL046_V571_ESA_BULK_CONTINUOUS_READBACK_V1",sourceId=SID,healpix8=hp,
        historicalCapsuleSha256=CAPSULE,historicalWrapperSha256=WRAPPER,historicalXmlSha256=XML,
        aipEvidenceSha256=AIP,officialPartition=dict(entry,sha256=EXPECTED,rows=count,
                                                   sourceOccurrences=1,sourceRowSha256=row_hash),
        fieldComparisons=results,observedFields=len(fields),
        exactEsaFields=sum(row["esaBulk"]["exactValueMatch"] for row in results.values()),
        exactAipFields=sum(row["aip"]["exactValueMatch"] for row in results.values()),
        numericalElementsCompared=sum(row["esaBulk"]["elements"] for row in results.values()),
        newDataLinkWrapperVerified=False,fullCapsuleRemoteReadback=False,
        nativeExecutions=0,scientificClosures=0)
    seal(base/"riscontro.json",report)
    print(json.dumps({k:report[k] for k in ("observedFields","exactEsaFields","exactAipFields",
                                            "numericalElementsCompared","officialPartition")}))
    print(json.dumps({k:v for k,v in results.items() if not v["esaBulk"]["exactValueMatch"]}))


if __name__=="__main__":
    main()
