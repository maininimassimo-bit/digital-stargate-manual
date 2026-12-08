"""Exercise the pinned MARS orientation controller against the R18 R2 candidate."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

BRIDGE = Path("O:/BKL046-MARS-ZTF-V9-Orientation-Plan-Bridge-20261207")
CANDIDATE = Path("O:/BKL046-API-probe-R4-Soggetto-Comune-R18-R2-20261208/coordinator.py")
NODE = Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
BRIDGE_SHA = "ee2792a831a099b284217baa3d0d9a1f354ae7805142e6010bf7cec02dcd4eea"
R18_SHA = "d8ebb704adc6bcfe72adfcc856b8a12231abd24bbb8de81e67c815a6fe3776df"
PYTHON_SHA = "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
NODE_SHA = "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
OLD_SHA = "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
CHECK = '    assert installation(sys.executable)[-3:]==[OPERATION,"--guardian","--identity-v2"]'
TAIL = '''
    with tempfile.TemporaryDirectory(prefix="orientation-r18-",dir=HERE) as name:
        work=Path(name)
        (work/"coordinator-pinned.py").write_bytes((HERE/"r18-candidate.py").read_bytes())
        fixture=work/"fixture.json"
        made=subprocess.run([sys.executable,"-I","-S","-B",str(HERE/"collauda.py"),sys.argv[1],str(fixture)],
            capture_output=True,check=True,timeout=15)
        assert not made.stderr
        data=json.loads(fixture.read_bytes())
        combined=combined_controller(work,data)
        signed=test(work,data,"signed")
        rejected=test(work,data,"changedFrame")
    print(json.dumps(dict(combined=combined,signed=signed,rejected=rejected)))
'''


def require(condition, label):
    if not condition:
        raise ValueError(label)


def pinned(path,want):
    raw=path.read_bytes()
    require(sha256(raw).hexdigest()==want,f"SOURCE_HASH:{path.name}")
    return raw


def once(base, all_rows, candidate):
    with tempfile.TemporaryDirectory(prefix="r18-mars-orientation-",dir=base) as place:
        stage=Path(place)
        require(stage.resolve().parent==base and stage.name.startswith("r18-mars-orientation-"),"STAGE_ROOT")
        for entry in all_rows:
            rel=Path(entry["file"])
            if not rel.parts or rel.parts[0]!="probe":
                continue
            require(not rel.is_absolute() and ".." not in rel.parts,"MANIFEST_PATH")
            target=stage.joinpath(*rel.parts[1:])
            target.parent.mkdir(exist_ok=True,parents=True)
            blob=pinned(BRIDGE/rel,entry["sha256"])
            require(len(blob)==entry["bytes"],"MANIFEST_SIZE")
            target.write_bytes(blob)
        (stage/"r18-candidate.py").write_bytes(candidate)
        adapter=stage/"guardiano-replica.py"
        driver=stage/"collauda-uscita.py"
        src=adapter.read_text(encoding="utf-8")
        require(src.count(OLD_SHA)==1 and src.count('str(coordinator)')==2,"GUARDIAN_FIXTURE_PREIMAGE")
        # This invocation requires the explicit candidate selected in the test. No installed-path fallback.
        src=src.replace('source=Path(sys.argv[3]) if len(sys.argv)>3 else coordinator',
                        'source=Path(sys.argv[3]); assert source.is_relative_to(Path(__file__).parent)')
        src=src.replace(OLD_SHA,R18_SHA).replace('str(coordinator)','str(source)')
        adapter.write_text(src,encoding="utf-8")
        src=driver.read_text(encoding="utf-8")
        marker='else:\n    with tempfile.TemporaryDirectory(prefix="orientation-exit-",dir=HERE) as name:'
        require(src.count(CHECK)==1 and src.count(marker)==1,"ORIENTATION_FIXTURE_PREIMAGE")
        src=src.replace(CHECK,'    assert OPERATION=="BKL046_MARS_ZTF_ORIENTATION_ONLY"')
        src=src[:src.index(marker)]+'else:'+TAIL
        driver.write_text(src,encoding="utf-8")
        completed=subprocess.run([sys.executable,"-I","-S","-B",str(driver),str(NODE)],
                                 capture_output=True,check=False,timeout=100)
        if completed.returncode:
            sys.stderr.buffer.write(completed.stderr)
            raise RuntimeError(f"ORIENTATION_EXIT_{completed.returncode}")
        require(not completed.stderr,"ORIENTATION_STDERR")
        result=json.loads(completed.stdout)
        combined,rejected=result["combined"],result["rejected"]
        require(combined["released"] and combined["exactController"] and combined["scopedParentEntry"] and
                len(combined["receiptSha256"])==64,"COMBINED_RELEASE")
        require(rejected["reason"]=="ZTF_ORIENTATION_RELEASE_FRAME" and
                not rejected["releaseVerified"] and rejected["exitEvidence"] and rejected["closeIntent"],
                "ALTERED_FRAME_RELEASE")
        signed=result["signed"]
        require(signed["releaseVerified"] and signed["retainedSignatureVerified"] and
                signed["observerSignedLive"] and signed["exitEvidence"] and signed["closeIntent"] and
                signed["derivedLayout"]["replicaOnly"] and len(signed["derivedLayout"]["rejected"])==5,
                "SIGNED_ORIENTATION_SCOPE")
        return result


def main(base,output):
    require(os.environ["COMPUTERNAME"].upper()=="DSG-SHARED" and base.drive=="O:" and
            base.resolve(strict=True)==base,"LAB_SCOPE")
    pinned(Path(sys.executable),PYTHON_SHA)
    pinned(NODE,NODE_SHA)
    inputs=json.loads(pinned(BRIDGE/"manifest.json",BRIDGE_SHA))
    candidate=pinned(CANDIDATE,R18_SHA)
    require(not inputs["nativeAdmission"],"BRIDGE_SCOPE")
    result=once(base,inputs["files"],candidate)
    result.update(schema="BKL046_MARS_ORIENTATION_WITH_R18_R2_REPLICA_V1",bridgeManifestSha256=BRIDGE_SHA,
                  coordinatorSha256=R18_SHA,realQtWindow=True,canonicalRegistryAccessed=False,
                  nativeAdmission=False,pixInsightStarted=False,scientificClosures=0)
    with output.open("x",encoding="utf-8") as writer:
        writer.write(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))