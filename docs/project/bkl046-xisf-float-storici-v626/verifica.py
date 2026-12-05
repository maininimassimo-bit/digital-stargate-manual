"""Replay the exact archived SPCC and BN native XISF files on DSG-Shared."""
from hashlib import sha256
from math import fsum
import json
from pathlib import Path
import struct
import sys
import tempfile
from types import ModuleType
from xml.etree import ElementTree
from zipfile import ZipFile

SPCC_ARCHIVE="6b9c449057a806699af90734e677889a9d82eac00facf5b61c3a193583909fc0"
SPCC_MANIFEST="f1078090d06f0ba8ac33117cf3a4bf87b617c930ac2939846eb1dd033fdb9c7f"
BN_ARCHIVE="ea291674700203587dddbafc31f726474734e85764ab46fc1ba6c424db924317"
BN_MANIFEST="b475c2d47d816431a5c97878eadc2e41180a942ab7ee82227b779eb033bd4652"
READER="e3ea95e48c4fddb1119adbfed42d496f1e228cc56e61e3339b05b8b7774f4955"

def digest(data):
    return sha256(data).hexdigest()

def verified_zip(path, manifest, archive_pin, manifest_pin, items):
    raw=manifest.read_bytes()
    assert digest(raw)==manifest_pin and digest(path.read_bytes())==archive_pin
    files=items(json.loads(raw))
    result={}
    with ZipFile(path) as archive:
        assert len(archive.namelist())==len(files) and set(archive.namelist())==set(files)
        for key,pin in files.items():
            value=archive.read(key)
            assert digest(value)==pin
            result[key]=value
    return result

def spcc(root, runtime):
    np,XISF=runtime
    folder=root/"spcc-controlled-analysis-v1"
    files=verified_zip(folder/"Prove-SPCC-controllato-v1.zip",folder/"Archivio-SPCC-controllato-v1.json",
                       SPCC_ARCHIVE,SPCC_MANIFEST,lambda m:{r["archivePath"]:r["sha256"] for r in m["artifacts"]})
    receipt=json.loads(files["evidence/012-receipt.json"])
    assert receipt["build"]==1706 and receipt["cases"][0]["executeReturned"] is True
    assert len(files)==33
    summary=[]
    for role,xisf_id,first_channels,stem in (
        ("input",4,20,"pixels"),("output",9,6,"output"),
    ):
        raw=files[f"evidence/{xisf_id:03d}-{role}.xisf"]
        magic,header,_=struct.unpack_from("<8sII",raw)
        assert magic==b"XISF0100"
        xml=ElementTree.fromstring(raw[16:16+header])
        image,=[node for node in xml if node.tag.rsplit("}",1)[-1]=="Image"]
        kind,start,count=image.get("location").split(":")
        start,count=int(start),int(count)
        assert (image.get("sampleFormat"),kind)==("Float32","attachment")
        assert "compression" not in image.attrib and count==3*1024*1024*4 and start+count<=len(raw)
        manual=raw[start:start+count]
        with tempfile.TemporaryDirectory(prefix="spcc-xisf-") as name:
            path=Path(name)/"archived.xisf"
            path.write_bytes(raw)
            decoded=XISF(str(path),verify_checksums=True).read_image(0,data_format="channels_first")
        assert decoded.shape==(3,1024,1024) and decoded.astype("<f4",copy=False).tobytes()==manual
        for chan in range(3):
            values=np.asarray(json.loads(files[f"evidence/{first_channels+chan:03d}-{stem}-channel-{chan}.json"]),dtype="<f4")
            assert values.tobytes()==decoded[chan].astype("<f4",copy=False).tobytes()
        summary.append({"role":role,"pixelCount":decoded.size,"xisfSha256":digest(raw),
                        "sampleSha256":digest(manual)})
    return {"build":receipt["build"],"verifiedArchiveFiles":len(files),"float32Images":summary}

def bn(root, module, runtime):
    folder=root/"background-neutralization-boundary-analysis-v1"
    files=verified_zip(folder/"Prove-BackgroundNeutralization-soglie-v1.zip",
                       folder/"Verifica-BackgroundNeutralization-soglie-v1.json",BN_ARCHIVE,BN_MANIFEST,
                       lambda m:m["files"])
    prefix="pi-background-neutralization-boundaries-20261014-v1/"
    receipt=json.loads(files[prefix+"receipt.json"])
    assert receipt["build"]==1706 and len(receipt["cases"])==6 and len(files)==40
    results=[]
    for case in receipt["cases"]:
        key=case["caseID"]
        assert case["status"]=="OBSERVED" and case["executeReturned"] is True and case["reopenedDifference"]==0
        raw=files[prefix+key+"-output.xisf"]
        verdict=module.verify_saved(raw,{"targetBits":64,"processReturned":True,"reopenedTarget":case["afterPixels"]},runtime)
        packed,_=module.pixel_bytes(raw,64,runtime)
        pixels=struct.unpack("<192d",packed)
        target=case["parameters"]["targetBackground"]
        offset=[fsum(b-a+target for b,a in zip(case["beforePixels"][c],pixels[c*64:(c+1)*64],strict=True))/64
                for c in range(3)]
        expected=0.25 if key in ("wide_gray","upper_above","lower_below") else 0
        assert all(abs(result-expected)<1e-12 for result in offset)
        results.append({"case":key,"meanImpliedBackground":offset,**verdict})
    return {"build":receipt["build"],"verifiedArchiveFiles":len(files),"float64Cases":results}

def main(archive, production):
    root,work=map(Path,(archive,production))
    lib=root/"BKL046-BN-XISF-v606"
    raw=(lib/"verifica-xisf.py").read_bytes()
    assert digest(raw)==READER
    module=ModuleType("bn_readback")
    exec(compile(raw,"bn_readback","exec"),module.__dict__)
    runtime=module.load_runtime(lib/"runtime")
    print(json.dumps({"schema":"BKL046-native-float-XISF-replay-v626","spcc":spcc(work,runtime),
                      "backgroundNeutralization":bn(work,module,runtime),"newNativeRuns":0,
                      "build1719Qualified":False,"scientificClosures":0},indent=2))

if __name__=="__main__":
    main(*sys.argv[1:])
