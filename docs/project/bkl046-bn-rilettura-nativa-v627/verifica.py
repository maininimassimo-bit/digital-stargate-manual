"""Verify complete saved-pixel readback of four historical BN matrices."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
from zipfile import ZipFile

PACKS = (
    ("rgb","background-neutralization-analysis-v1","RGB",20,112,
     "253430183839c9ab99ea7bebbf6de22dcba6562722edc787039b2b944aef1270",
     "fe31c2081672d83ad935986b3891cefa6fe0d7611f0cdd0cc64034e57ed6733b"),
    ("statistics","background-neutralization-statistics-analysis-v1","statistiche",14,80,
     "19f22739f36e3f1a6c234c7c83c787a54132f2049f7e623c402d8a365932a585",
     "91f747170854af2a300801e09349ccd951ee1d645e97b674087c3ca7c4c020d4"),
    ("channels","background-neutralization-channel-analysis-v1","canali",8,50,
     "f0c3fb0e425f26cf99620f6268ffde76ff7f9d8a7a735dedb029c7e8fad35c51",
     "36e360efdee327c93b50a6c68970a031020ccbd91232a5b5e4e8b7e0e40355d0"),
    ("alpha","background-neutralization-alpha-range-analysis-v1","range-alfa",15,85,
     "d8d08ba2ad8830bfc60a9c0a9dce6a89bae6d6e57064f0f50416817772840dc4",
     "6b8321ca5fa36f7e8da963795e1006391c8925708d88bb4ad6c57832a8ec5573"),
)

def digest(raw):
    return sha256(raw).hexdigest()

def verified(folder, title, zip_pin, manifest_pin):
    suffix=f"BackgroundNeutralization-{title}-v1"
    package=folder/f"Prove-{suffix}.zip"
    manifest=folder/f"Verifica-{suffix}.json"
    assert digest(package.read_bytes())==zip_pin
    raw=manifest.read_bytes()
    assert digest(raw)==manifest_pin
    report=json.loads(raw)
    assert report["archiveSha256"]==zip_pin and report["completeStudy"] is False
    expected=report["files"]
    with ZipFile(package) as archive:
        assert len(archive.namelist())==len(expected) and set(archive.namelist())==set(expected)
        files={}
        for filename,pin in expected.items():
            value=archive.read(filename)
            assert digest(value)==pin
            files[filename]=value
    return files

def replay(files,np,XISF,directory):
    receipt_name,=[filename for filename in files if filename.endswith("/receipt.json")]
    prefix=receipt_name.removesuffix("receipt.json")
    receipt=json.loads(files[receipt_name])
    assert receipt["build"]==1706
    items=[]
    samples_by_case={}
    with tempfile.TemporaryDirectory(prefix="bn-archive-",dir=directory) as tmp:
        snapshot=Path(tmp)/"archived.xisf"
        for row in receipt["cases"]:
            case=row["caseID"]
            assert row["status"]=="OBSERVED" and row["saved"] is True
            assert row.get("reopenedDifference",row.get("reopenedPixelDifference"))==0
            leaf=f"case-{case}" if type(case) is int else case
            raw=files[prefix+leaf+"-output.xisf"]
            snapshot.write_bytes(raw)
            reader=XISF(str(snapshot),verify_checksums=True)
            data=reader.read_image(0,data_format="channels_first")
            assert data.dtype.kind=="f" and data.dtype.itemsize in (4,8)
            dtype="<f"+str(data.dtype.itemsize)
            expected=np.asarray(row["afterPixels"],dtype=dtype)
            assert expected.shape==(data.shape[0],data.shape[1]*data.shape[2])
            packed=data.astype(dtype,copy=False).tobytes()
            assert packed==expected.tobytes()
            before=np.asarray(row["beforePixels"],dtype=dtype)
            assert before.shape==expected.shape
            failed=row.get("executeReturned") is not True
            if failed:
                assert row.get("processException") and before.tobytes()==packed
            items.append({"id":case,"samples":int(data.size),"format":"Float"+str(data.dtype.itemsize*8),
                          "channels":data.shape[0],"returnSuccess":not failed,
                          "imageSha256":digest(raw),"sampleSha256":digest(packed)})
            samples_by_case[case]=(row,expected)
    return items,samples_by_case

def main(package, production):
    root, archive=map(Path,(package,production))
    sys.path.insert(0,str(root/"BKL046-BN-XISF-v606/runtime"))
    import numpy as np
    from xisf import XISF
    output=[]
    for group,folder,title,count,members,zip_pin,manifest in PACKS:
        files=verified(archive/folder,title,zip_pin,manifest)
        items,cases=replay(files,np,XISF,None)
        assert len(items)==count and len(files)==members
        results={"group":group,"archiveSha256":zip_pin,"verifiedArchiveFiles":members,
                 "cases":items,"pixelSamples":sum(row["samples"] for row in items)}
        failures=[row["id"] for row in items if not row["returnSuccess"]]
        assert len(failures)==(4 if group=="channels" else 0)
        results["rejectedUnchanged"]=failures
        if group=="alpha":
            deltas=[]
            for row,data in cases.values():
                _,base=cases["NO_ALPHA_"+row["mode"]]
                if row["kind"]=="NO_ALPHA":
                    continue
                delta=float(np.max(np.abs(data[:3]-base[:3])))
                if delta>1e-12:
                    deltas.append({"id":row["caseID"],"maximumRgbChange":delta})
            assert len(deltas)==4 and abs(max(r["maximumRgbChange"] for r in deltas)-0.18487394686287706)<1e-12
            results["rgbChangedWithMatchingInput"]=deltas
        output.append(results)
    print(json.dumps({"schema":"BKL046-BN-historical-native-replay-v627","historicalBuild":1706,
                      "groups":output,"archiveFiles":sum(r["verifiedArchiveFiles"] for r in output),
                      "caseCount":sum(len(r["cases"]) for r in output),
                      "pixelSamples":sum(r["pixelSamples"] for r in output),
                      "newNativeRuns":0,"scientificClosures":0},indent=2))

if __name__=="__main__":
    main(*sys.argv[1:])
