"""Assemble and verify the immutable reviewer packet for the bounded layout trial."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path,PurePosixPath
import sys
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED

DATA=Path(__file__).with_name("protocollo.json")
O=Path("O:/")
H=Path(r"U:\coordinatore-r4-bkl046")
R4=Path(r"K:\DigitalStarGate\pixinsight-coordination-20261114-r1")
PI=Path(r"C:\Program Files\PixInsight")
CAPSULE="BKL046-Drizzle-layout-fascicolo-revisione-v1.zip"


def require(condition,why):
    if not condition:
        raise ValueError(why)


def digest(raw):
    return sha256(raw).hexdigest()


def pinned(path,pin):
    raw=path.read_bytes()
    require(digest(raw)==pin,"frozen bytes differ: "+path.name)
    return raw


def encode(value):
    return (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()


def keep(path,data):
    with path.open("xb") as out:
        out.write(data)
    require(path.read_bytes()==data,"byte readback: "+path.name)


def safe_leaf(name):
    p=PurePosixPath(name)
    return not p.is_absolute() and p.parts and all(part not in (".","..") and
        ":" not in part and "\\" not in part for part in p.parts) and "/".join(p.parts)==name


def open_pinned_archives(spec):
    artifacts={}
    parents={}
    for role,item in sorted(spec["parents"].items()):
        name=item["archive"]+".zip"
        raw=pinned(O/item["archive"]/name,item["sha256"])
        require(raw==pinned(H/name,item["sha256"]),"parent copy differs")
        with ZipFile(BytesIO(raw)) as history:
            names=history.namelist()
            require(len(names)==len(set(names)) and all(safe_leaf(n) for n in names),"parent member names")
            for name in item["members"]:
                payload=history.read(name)
                require(payload and len(payload)<=262144,"reviewer member size")
                artifacts[f"components/{role}/{name}"]=payload
        parents[role]=item["sha256"]
    return artifacts,parents


def cross_check(files):
    reader=json.loads(files["components/pipe/riepilogo.json"])
    window=json.loads(files["components/window/riepilogo.json"])
    pjsr=json.loads(files["components/pjsr/riepilogo.json"])
    fd=json.loads(files["components/fd3/riepilogo.json"])
    check=json.loads(files["components/endpoint/riepilogo.json"])
    require(reader["scenarios"]["valid"]["files"]==1 and reader["scenarios"]["valid"]["released"]
            and reader["scenarios"]["wrong-digest"]["retained"],"real-pipe claims")
    require(window["scenarios"]["success"]["normalCloseObserved"] and
            window["scenarios"]["success"]["released"] and window["layoutReceiptSynthetic"],"window claims")
    require(len(pjsr["scenarios"])==9 and all(r["drizzleIntegrationCalls"]==0 for r in pjsr["scenarios"].values())
            and pjsr["simulatedPjsr"],"PJSR scope")
    require(sum(c["released"] for c in fd["cases"])==1 and fd["usedLiveWindowsProcessInventory"],
            "FD3 scope")
    require(check["scenarios"]["valid"]["released"] and
            all(r["retained"] for key,r in check["scenarios"].items() if key!="valid"),"endpoint refusals")
    require(all(doc["scientificClosures"]==0 for doc in (reader,window,pjsr,fd,check)),"unchanged closure")


def zip_bytes(files):
    out=BytesIO()
    with ZipFile(out,"w",ZIP_DEFLATED,compresslevel=4) as z:
        for name,raw in sorted(files.items()):
            require(safe_leaf(name),"capsule member path")
            meta=ZipInfo(name,date_time=(2026,11,30,0,0,0))
            meta.compress_type=ZIP_DEFLATED
            z.writestr(meta,raw)
    return out.getvalue()


def verify_capsule(raw, pin):
    require(digest(raw)==pin,"capsule digest")
    with ZipFile(BytesIO(raw)) as z:
        names=z.namelist()
        require(len(names)==len(set(names)) and all(safe_leaf(n) for n in names),"capsule members")
        manifest=json.loads(z.read("review-manifest.json"))
        rows=manifest["memberPins"]
        require(set(names)==set(rows)|{"review-manifest.json"},"unmanifested member")
        for name,expected in rows.items():
            data=z.read(name)
            require(len(data)==expected["bytes"] and digest(data)==expected["sha256"],"member digest")
        require(manifest["canLaunch"] is False and manifest["nativeAdmissionRequested"] is False,
                "review capsule cannot stand in for an authority")
    return manifest


def negative_cases(files,raw,pin):
    changed=dict(files)
    leaf=next(name for name in sorted(changed) if name.endswith("/client.js"))
    changed[leaf]+=b"\n"
    bad=zip_bytes(changed)
    try:
        verify_capsule(bad,pin)
    except ValueError as error:
        require(str(error)=="capsule digest","outer hash rejection")
    else:
        raise RuntimeError("accepted modified outer capsule")
    try:
        verify_capsule(bad,digest(bad))
    except ValueError as error:
        require(str(error)=="member digest","inner hash rejection")
    else:
        raise RuntimeError("accepted modified bytes with valid ZIP")
    mismatch=dict(files)
    mismatch["extra.cjs"]=b" "
    wrong=zip_bytes(mismatch)
    try:
        verify_capsule(wrong,digest(wrong))
    except ValueError as error:
        require(str(error)=="unmanifested member","unexpected code rejection")
    else:
        raise RuntimeError("accepted unidentified source")


def main():
    out=Path(sys.argv[1])
    raw=DATA.read_bytes()
    spec=json.loads(raw)
    files,parents=open_pinned_archives(spec)
    cross_check(files)
    for rel,pin in spec["r4Pins"].items():
        pinned(R4/rel,pin)
    for rel,pin in spec["pixPins"].items():
        pinned(PI/rel,pin)
    steps=spec["openWork"]
    require(len(steps)==len({item["id"] for item in steps})==4,"explicit unresolved work")
    files["review-protocol.json"]=raw
    files["review-notes.md"]=Path(__file__).with_name("README.md").read_bytes()
    manifest=dict(schema="BKL046_DRIZZLE_LAYOUT_REVIEW_CAPSULE_V1",parents=parents,
                  reviewTarget="12-byte PJSR layout and pipe qualification",
                  dispatchDrizzleArms=False,canLaunch=False,approvalReceiptsPresent=False,
                  nativeAdmissionRequested=False,openWork=steps,
                  memberPins={name:dict(bytes=len(raw),sha256=digest(raw))
                              for name,raw in sorted(files.items())})
    files["review-manifest.json"]=encode(manifest)
    bundle=zip_bytes(files)
    pin=digest(bundle)
    verify_capsule(bundle,pin)
    negative_cases(files,bundle,pin)
    keep(out/CAPSULE,bundle)
    summary=dict(schema="BKL046_DRIZZLE_LAYOUT_REVIEW_CAPSULE_READBACK_V1",
                 protocolSha256=digest(raw),reviewArchiveSha256=pin,
                 reviewManifestSha256=digest(files["review-manifest.json"]),
                 parentCapsules=len(parents),reviewMembers=len(files),
                 refusals=["archive-change","member-change","unmanifested-executable"],
                 openWork=[row["id"] for row in steps],nativeLaunchAuthorized=False,
                 nativeExecutions=0,scientificClosures=0,admissionRequested=False)
    keep(out/"riepilogo.json",encode(summary))
    print(json.dumps(summary,sort_keys=True))


if __name__=="__main__":
    main()
