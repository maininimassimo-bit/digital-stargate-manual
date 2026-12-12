from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys
import tempfile


root,runtime,out=map(Path,sys.argv[1:])
script=Path(__file__).with_name("verifica-cubo.py")
sys.path.insert(0,str(runtime))
from astropy.io import fits


def h(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def write(path,data):
    path.write_text(json.dumps(data,sort_keys=True),encoding="utf-8")


grid=root/"BKL046-30Dor-A826-finestra-combinazione-20261205/griglia-eso-verificata"
bands=root/"BKL046-30Dor-A826-OH-bande-laterali-20261205/riscontro-a.json"
historical=grid/"eso-reference-window.fits"
hist_sha=h(historical)
grid_sha=h(grid/"ricevuta-griglia.json")
with tempfile.TemporaryDirectory(prefix="dsg-a826-window-test-") as directory:
    tmp=Path(directory)
    paths, cases={}, {}
    for key in ("all","without1","without2","without3","without4"):
        folder=tmp/key
        folder.mkdir()
        candidate=folder/"DATACUBE_FINAL.fits"
        with fits.open(historical,memmap=False) as copy:
            data=copy["DATA"].data
            area=(slice(286,291),slice(222,227))
            data[5, *area]+=7
            if key=="without1":
                data[4, *area]+=6
            if key=="without2":
                data[7, *area]+=10
            if key=="without3":
                copy["STAT"].data[5,288,224]=float("nan")
            copy.writeto(candidate,checksum=True)
        proof=folder/"confronto-eso.json"
        candidate_sha=h(candidate)
        write(proof,{"gridReceiptSha256":grid_sha,"historicalWindowSha256":hist_sha,
                     "candidateSha256":candidate_sha})
        omit=None if key=="all" else int(key[-1])
        cases[key]={"tableOrder":[pose for pose in range(1,5) if pose!=omit],
                    "products":{candidate.name:{"sha256":candidate_sha}},"comparisonSha256":h(proof)}
        paths[key]=candidate
    receipt=tmp/"verifica-combinazioni.json"
    write(receipt,{"verifiedMembers":27,"cases":cases})
    proof=tmp/"report.json"
    argv=[sys.executable,"-I","-S","-B",str(script),str(runtime),str(grid),str(bands),
          str(proof),"--archive",str(tmp),"--receipt-sha256",h(receipt)]
    check=subprocess.run(argv,capture_output=True,text=True)
    if check.returncode:
        raise RuntimeError(check.stderr)
    report=json.loads(proof.read_bytes())
    assert report["nativeCombinationsRead"]==5 and report["distinctDetectorWindowKernels"]==3
    expected={"nominal":(-3,-5),"sidebandsFarther":(0,-5),"sidebandsNearer":(-3,0)}
    observed={}
    for mode,(one,two) in expected.items():
        cell=report["results"][mode]["target25"]
        assert cell["fullMinusHistorical"]["n"]==24
        assert abs(cell["fullMinusHistorical"]["median"]-7)<.05
        actual=[cell["omissionDelta"][key]["median"] for key in ("without1","without2")]
        assert abs(actual[0]-one)<.05 and abs(actual[1]-two)<.05
        observed[mode]=actual
    assert report["results"]["nominal"]==report["results"]["narrowerCore"]==report["results"]["widerCore"]
    with paths["without4"].open("ab") as stream:
        stream.write(b"\0")
    argv[8]=str(tmp/"refused.json")
    check=subprocess.run(argv,capture_output=True,text=True)
    assert check.returncode and "DATACUBE_FINAL.fits: digest differs" in check.stderr
    assert not (tmp/"refused.json").exists()
result={"fourSimulatedOmissions":True,"testHistoricalCutout":hist_sha,"targetShared":24,
        "distinctKernels":3,"matchedShifts":observed,"alteredCubeRejected":True,
        "nativeDataMeasured":False,"scientificClosure":False}
with out.open("x", encoding="utf-8", newline="\n") as file:
    print(json.dumps(result,indent=2,sort_keys=True),file=file)
