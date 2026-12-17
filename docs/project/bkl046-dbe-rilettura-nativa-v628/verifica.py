"""Recompute historical DBE metrics from decoded native arrays."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
from zipfile import ZipFile

PACKS=(
    ("constant","dbe-weight-contamination-analysis-v1","pesi-contaminazione",
     "0f1f46d25f79ab0fcd03d6d141d09256eb6a7fe3fc72fda4405c20cf91a0627e",
     "983c646726073a4a170eac8faca25630c9afa74cdd83ee41e52b0fa0e1e2f993",
     "199d5e88cf63dee327a166aae0db177a549419e04b8bb809e341886a81e639e6",82),
    ("curved","dbe-curvature-analysis-v1","curvatura",
     "c1412963bdd4949c056dc6bd484431b57471a6f1a50dcaff7e7601ffcb931d83",
     "8c9b33d3625a7f2624109dc8af3ce9864941fbdc8af17c5d1f6eeaa1b1ba6249",
     "883c51356771462bd1385f9ac52297f3bdafed5660f28300c16385d0e955bd7d",82),
    ("uniform","dbe-uniform-weight-analysis-v1","pesi-uniformi",
     "d0fd71073ad5abb6874eaaabb846bb32f6065a132dbb761e8281917764a47e6a",
     "f6d2957be5572ff8c8c34055a7e2ddd0aa978f1e469bfe3dd7bacc9481a1fd4b",
     "d695aca4a7e4c183e61c97d1e0396c95fa8c390996932a1ed9fb20004380364a",58),
)

def digest(value):
    return sha256(value).hexdigest()

def verified(folder,title,archive_pin,manifest_pin,expected_count):
    package=folder/f"Prove-DBE-{title}-v1.zip"
    manifest=folder/f"Archivio-DBE-{title}-v1.json"
    assert digest(package.read_bytes())==archive_pin and digest(manifest.read_bytes())==manifest_pin
    entries=json.loads(manifest.read_bytes())["artifacts"]
    assert len(entries)==expected_count
    files={}
    with ZipFile(package) as archive:
        assert len(archive.namelist())==len(entries)+1
        assert set(archive.namelist())=={r["archivePath"] for r in entries}|{manifest.name}
        assert archive.read(manifest.name)==manifest.read_bytes()
        for entry in entries:
            name=entry["archivePath"]
            raw=archive.read(name)
            assert len(raw)==entry.get("bytes",archive.getinfo(name).file_size) and digest(raw)==entry["sha256"]
            files[name]=raw
    return files

def lookup(files,suffix):
    value, = [raw for name,raw in files.items() if name.endswith(suffix)]
    return value

def images(np,XISF,archives):
    receipt=json.loads(lookup(archives,"-receipt.json"))
    assert receipt["build"]==1706
    models,targets={},{}
    with tempfile.TemporaryDirectory(prefix="bkl046-dbe-") as work:
        temporary=Path(work)/"snapshot.xisf"
        for row in receipt["cases"]:
            ident=row["caseID"]
            assert row["modelExists"] is True and row["executeReturned"] is True
            for role,expected in (("model","modelPixels"),("target","afterPixels")):
                temporary.write_bytes(lookup(archives,f"-{ident}-{role}.xisf"))
                array=XISF(str(temporary),verify_checksums=True).read_image(0,data_format="channels_first")
                assert array.shape==(1,64,64) and array.dtype.kind=="f" and array.dtype.itemsize==8
                array=array.reshape(-1)
                assert array.tobytes()==np.asarray(row[expected],dtype="<f8").reshape(-1).tobytes()
                (models if role=="model" else targets)[ident]=array
    return models,targets

def main(package, production):
    root,work=map(Path,(package,production))
    sys.path.insert(0,str(root/"BKL046-BN-XISF-v606/runtime"))
    import numpy as np
    from xisf import XISF
    groups=[]
    for group,folder,title,archive_pin,manifest_pin,study_pin,count in PACKS:
        path=work/folder
        archive=verified(path,title,archive_pin,manifest_pin,count)
        local=(path/f"Studio-DBE-{title}-v1.json").read_bytes()
        assert digest(local)==study_pin
        study=json.loads(local)
        models,targets=images(np,XISF,archive)
        summary={"group":group,"archiveSha256":archive_pin,"archiveFiles":count,
                 "nativeBuild":1706,"models":len(models),"targets":len(targets)}
        if group!="uniform":
            y,x=np.indices((64,64))
            sky=(np.full((64,64),.12) if group=="constant" else
                 .12+.08*((x/64-.5)**2+(y/64-.5)**2)).reshape(-1)
            numerical={key:float(np.sqrt(np.mean((pixels-sky)**2))) for key,pixels in models.items()}
            for record in study["checks"]:
                assert abs(numerical[record["caseID"]]-record["skyRMSE"])<1e-14
            summary["ignoredToWeightedContaminatedRmse"]={
                smoothing:numerical[f"contaminated_s{smoothing}_ignored"]/numerical[f"contaminated_s{smoothing}_weighted"]
                for smoothing in ("0","025","1")}
        else:
            comparisons=[]
            def difference(a,b):
                return float(np.max(np.abs(models[a]-models[b])))
            for pair in study["comparisons"]:
                key=pair["weightLabel"]
                obs={"weightLabel":key,"ignoredVsIgnoredWeightOne":difference(key+"_ignored","w1_ignored"),
                    "weightedVsWeightedWeightOne":difference(key+"_weighted","w1_weighted"),
                    "weightedVsIgnored":difference(key+"_weighted",key+"_ignored")}
                assert obs==pair
                comparisons.append(obs)
            summary["uniformWeights"]=comparisons
        groups.append(summary)
    print(json.dumps({"schema":"BKL046-DBE-historical-native-pixel-replay-v628",
                      "groups":groups,"archiveFiles":sum(r["archiveFiles"] for r in groups),
                      "imagesDecoded":sum(r["models"]+r["targets"] for r in groups),
                      "newNativeRuns":0,"independentSkyFieldsAdded":0,"scientificClosures":0},indent=2))

if __name__=="__main__":
    main(*sys.argv[1:])
