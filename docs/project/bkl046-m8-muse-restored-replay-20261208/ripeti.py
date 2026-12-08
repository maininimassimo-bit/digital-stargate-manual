"""Replay three M8 measurements from reconstructed Git files and one physical archive."""
from hashlib import file_digest
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

AUDIT="4cdfe67a47816483b44caaa22ded152e522e9530824cc11ecae8a273c7a06e16"
REBUILT="9c40c594e8857a8330a9860743bd99cfa1160b42a9a2c333b14203f615f15376"
PYTHON="c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
CATALOG="c64fd3d3552d63fc43790b55756e857a6318aea737f44211fb59c84ff5d1bd93"
PRODUCTS=(
    "native-grid-perturbation","common-sky","stellar-scale-diffuse","aug19-blind-centroids",
    "aug24-wings","gaia-core-qualification","fixed-gaussian-wings","aug24-width-floor","aug24-reserve-anchor"
)


def hash_file(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def extract(archive,name,output,expected):
    output.parent.mkdir(exist_ok=True,parents=True)
    with zipfile.ZipFile(archive) as source, source.open(name) as stream, output.open("xb") as target:
        shutil.copyfileobj(stream,target)
    if hash_file(output)!=expected:
        raise ValueError(f"DATA_PIN: {output.name}")


def main(runtime,audit_root,archive_root,restored,receipt,work,output):
    if hash_file(Path(sys.executable))!=PYTHON:
        raise ValueError("PYTHON_PIN")
    evidence=audit_root/"riscontro.json"
    assert hash_file(evidence)==AUDIT and hash_file(receipt)==REBUILT
    audit=json.loads(evidence.read_bytes())
    proof=json.loads(receipt.read_bytes())
    assert audit["gitCommit"]==proof["commit"] and proof["blobs"]==219 and len(proof["verifiedTrees"])==40
    work.mkdir()
    packages={}
    for key in PRODUCTS:
        leaf=f"bkl046-m8-muse-{key}-20261208"
        source=restored/"docs"/"project"/leaf
        (contract,)=[row for row in audit["packages"] if row["gitDirectory"].endswith("/"+leaf)]
        target=work/leaf
        target.mkdir()
        for row in contract["blobs"]:
            item=source/row["path"]
            assert hash_file(item)==row["archiveMemberSha256"],item
            destination=target/row["path"]
            destination.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(item,destination)
        packages[key]=target
    payloads={row["zip"]:row["hSha256"] for row in audit["packages"] if row["copiesIdentical"]}
    source_zip="BKL046-M8-MUSE-PSF-Gaia-20261208.zip"
    assert hash_file(archive_root/source_zip)==payloads[source_zip]
    catalog=packages["gaia-core-qualification"]/"sorgenti"/"gaia.csv"
    extract(archive_root/source_zip,"sorgenti/gaia.csv",catalog,CATALOG)
    common=work/"cubi-m8"
    offset=work/"cubi-offset-24"
    reserve=work/"cubi-riserva-24"
    buckets={"BKL046-M8-MUSE-Risposta-Righe-20261208.zip":common,
             "BKL046-M8-MUSE-Gaia-Offset-24Ago-20261208.zip":offset,
             "BKL046-M8-MUSE-Gaia-Ancoraggi-Riserva-24Ago-20261208.zip":reserve}
    for name in buckets:
        assert hash_file(archive_root/name)==payloads[name],name
    fits=[]
    for row in audit["fitsMembers"]:
        bucket=buckets.get(row["zip"])
        if bucket is None:
            continue
        assert row["bothCopiesVerified"] and "/" not in row["entry"]
        extract(archive_root/row["zip"],row["entry"],bucket/row["entry"],row["sha256"])
        fits.append(dict(member=row["entry"],sha256=row["sha256"],archive=row["zip"]))
    assert len(fits)==6
    selected={
        "gaia19":("aug19-blind-centroids",[runtime,common/"MUSE-1-6500-6650.fits",catalog]),
        "ali24":("aug24-wings",[runtime,packages["gaia-core-qualification"],packages["fixed-gaussian-wings"],
                                packages["aug24-width-floor"]/"riscontro.json",packages["aug24-reserve-anchor"]/"riscontro.json",
                                offset,reserve]),
        "ricampionamento":("native-grid-perturbation",[runtime,common,packages["common-sky"],
                                                     packages["stellar-scale-diffuse"]/"riscontro.json"]),
    }
    environment=dict(os.environ,OPENBLAS_NUM_THREADS="1")
    results=[]
    for label,(module,args) in selected.items():
        package=packages[module]
        persisted=work/(label+".json")
        command=[sys.executable,"-I","-S","-B",str(package/"misura.py"),*(str(value) for value in args),str(persisted)]
        subprocess.run(command,check=True,env=environment,timeout=150,cwd=work)
        expected=hash_file(package/"riscontro.json")
        actual=hash_file(persisted)
        if expected!=actual:
            raise ValueError(f"SCIENCE_REPLAY_MISMATCH: {label} {actual} != {expected}")
        results.append(dict(stage=label,package=package.name,expectedSha256=expected,observedSha256=actual))
    report=dict(schema="BKL046_M8_MUSE_RESTORED_REPLAY_V1",snapshotCommit=audit["gitCommit"],
                replayed=results,archiveFits=fits,pythonSha256=PYTHON,gaiaSha256=CATALOG,
                restoredPackageCount=len(packages),replayCompleteForScope=True,
                wholeMilestoneReplayed=False,scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))