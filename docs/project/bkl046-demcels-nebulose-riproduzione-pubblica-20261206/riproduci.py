"""Replay the three-nebula STIS–DeMCELS analysis using a fresh public download."""
from concurrent.futures import ThreadPoolExecutor
import base64
from hashlib import sha1,sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen


REPO="maininimassimo-bit/digital-stargate-manual"
HEAD="efc9b50660694de53175a5100d4cd690ccc5188a"
PROJECT="BKL046-DeMCELS-nebulose-censimento-STIS-20261205"
WIDE="BKL046-SMP27-DeMCELS-larghezze-core-20261205"
SMOOTH="BKL046-SMP27-proiezione-STIS-DeMCELS-20261205"
SMP="BKL046-SMP27-HST-STIS-riferimento-Halpha-20261205"
BAND="BKL046-30Dor-passabande-N662-F656N-20261203"
CRDS="https://hst-crds.stsci.edu/unchecked_get/references/hst/"
KRED="https://raw.githubusercontent.com/kslong/kred/778b8cf133cd39d14e511d53180d4833648cc2d9/data/"
SMP_FILES={"o5bm30010_crj.fits","o5bm30020_crj.fits","o5bm30diq_flt.fits"}
PINNED_OTHER={
    PROJECT:{"95118575o_pht.fits":(CRDS,"5822f0f32019acf0597568e267926f2d358fd125f204c22fa32278296d6a4c2b",388800),
             "y2r1559to_apt.fits":(CRDS,"c4f9b04d14b80e0462a11753f17a5a88239308f6a76e910a10806141d5d3aa94",11580480)},
    BAND:{"n662.txt":(KRED,"5e47fc9e5674e00861e941bd106fab202dd47379f81a84761248e3ef5aa77ee6",10020),
          "orig_n662.txt":(KRED,"74df5f621ef323defacfec46e2ec08c28019682e42496a80055d97244d73b92e",83337)}
}
CHECKS=[
    ("misura-stis.py","profili-stis.json",False,()),
    ("confronta-profili.py","confronto.json",True,()),
    ("estendi-griglia.py","griglia-estesa.json",False,()),
    ("verifica-supporto.py","supporto.json",False,()),
    ("confronta-n662.py","n662.json",True,()),
    ("misura-doppietto.py","doppietto-verificato.json",False,()),
    ("pesa-righe.py","righe-pesate.json",True,()),
    ("trasferisci-righe.py","trasferimento-righe.json",True,()),
    ("verifica-compositi.py","compositi.json",False,("acquire",)),
]


def load(path):
    return json.loads(path.read_bytes())


def science_job(url,dest,digest,size):
    host=urlsplit(url)
    assert host.scheme=="https" and host.hostname in {
        "mast.stsci.edu","datalab.noirlab.edu","hst-crds.stsci.edu","raw.githubusercontent.com"}
    with urlopen(url,timeout=60) as response:
        assert urlsplit(response.geturl()).hostname==host.hostname
        raw=response.read(size+1)
    assert size==len(raw),dest.name
    assert sha256(raw).hexdigest()==digest,dest.name
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("xb") as file:
        file.write(raw)
    return dict(name=dest.name,source=url,sha256=digest,bytes=len(raw))


def git_job(gh,src,dest):
    raw=subprocess.check_output([gh,"api",f"repos/{REPO}/contents/{src}?ref={HEAD}"],timeout=30)
    obj=json.loads(raw)
    content=base64.b64decode(obj["content"])
    blob=sha1(f"blob {len(content)}\0".encode()+content).hexdigest()
    assert (obj["path"],obj["size"],obj["sha"])==(src,len(content),blob)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("xb") as file:
        file.write(content)
    return dict(path=src,sha256=sha256(content).hexdigest(),gitBlob=blob,bytes=len(content))


def get_sources(base):
    for target in load(base/PROJECT/"acquisizione.json")["report"]:
        nest=base/PROJECT/"fits"/target["target"]
        for item in target["hst"]:
            yield item["url"],nest/item["file"],item["sha256"],item["bytes"]
        for items in target["demcelsTiles"].values():
            for item in items:
                yield item["url"],nest/item["file"],item["sha256"],item["bytes"]
    selected=[item for item in load(base/SMP/"riscontro.json")["files"] if item["file"] in SMP_FILES]
    assert len(selected)==3
    for item in selected:
        url="https://mast.stsci.edu/api/v0.1/Download/file?"+urlencode({"uri":item["uri"]})
        yield url,base/SMP/item["file"],item["sha256"],item["bytes"]
    for folder,files in PINNED_OTHER.items():
        for name,(url,digest,size) in files.items():
            yield url+name,base/folder/name,digest,size


def main(gh,output):
    with tempfile.TemporaryDirectory(prefix="demcels-new-",dir=output.parent) as tmp:
        base=Path(tmp)
        queue=[]
        files=tuple(name for script,report,*_ in CHECKS for name in (script,report))
        for folder,names in ((PROJECT,files+("acquisizione.json","riferimenti-2d-v2.json")),
                             (WIDE,("verifica.py",)),(SMOOTH,("verifica.py","riscontro.json")),(SMP,("riscontro.json",))):
            for name in names:
                src=f"docs/project/{folder.lower()}/{name}"
                queue.append((gh,src,base/folder/name))
        with ThreadPoolExecutor(max_workers=3) as pool:
            software=list(pool.map(lambda row:git_job(*row),queue))
        jobs=list(get_sources(base))
        assert len(jobs)==34
        with ThreadPoolExecutor(max_workers=3) as pool:
            science=list(pool.map(lambda row:science_job(*row),jobs))
        (base/PROJECT/"inventario-2d").mkdir()
        replay=[]
        for script,expected,passes_base,extra in CHECKS:
            source=base/PROJECT/script
            generated=base/PROJECT/("test-"+expected)
            first=base if passes_base else base/PROJECT
            command=[sys.executable,"-B",str(source),str(first),str(generated),*extra]
            result=subprocess.run(command,capture_output=True,check=True,timeout=240)
            calculated=generated.read_bytes()
            assert calculated==(base/PROJECT/expected).read_bytes(),(script,result.stdout.decode(errors="replace")[-200:])
            replay.append(dict(report=expected,sha256=sha256(calculated).hexdigest(),bytes=len(calculated)))
            print("EXACT",expected,flush=True)
        science.append(dict(fitsPrimaryHeaderChunks=len(list((base/PROJECT/"inventario-2d").glob("*.header.fits")))))
    record=dict(schema="BKL046_DEMCELS_NEBULAE_PUBLIC_REPLAY_20261206_V1",githubCommit=HEAD,githubFiles=software,
                publicInputs=science,exactReportReplays=replay, usedExistingLocalScientificData=False,
                archiveCensusNetworkResponsesReplayed=False, twoDimensionalPsfQualified=False, scientificClosuresAdded=0)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(record,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(sys.argv[1],Path(sys.argv[2]))
