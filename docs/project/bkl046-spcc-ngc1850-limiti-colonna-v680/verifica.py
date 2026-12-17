"""Check CRDS selectors and vary the missing-row boundary on the archival CTE control."""
from contextlib import redirect_stdout
import hashlib
from io import StringIO
import json
from pathlib import Path
import re
import sys
import types

CONTROL_SHA = "bc49f1ffdbfe9f0cffb9ed8742d21925262997fbe594ca1b1a4f622dd96adb87"
V679_REPORT = "2b115222152bc1c26960473a7738af1c9040f5baa4a5dd8054c6de64f40d70d0"
MAPS = {
    "hst_1377.pmap": "aeab7b80b1aef6aff2974174a7420fce04dd28985111614a9fda8a6dc8a0b41e",
    "hst_wfc3_0667.imap": "623f992933477ec81f8afa36556be75623a7ee6ea22f6240464c1f3831536904",
    "hst_wfc3_biacfile_0003.rmap": "4afe1d1d9a4dd57c959627e6126eae69d76d6b3e39b52743784c14e36670099a",
    "hst_wfc3_pctetab_0004.rmap": "bc4c614e71ac7ae9cc32f6a50de16c62d19c3d58044bbcb5192ae47c81a6bf68",
}


def checked(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def crds(root, work):
    pins = json.loads((work/"ingressi.json").read_text(encoding="utf-8"))
    names = {**MAPS, "hst_wfc3_drkcfile_0222.rmap": pins["drkcRmapSha"]}
    tables = {name:checked(work/name,pin).decode("ascii") for name,pin in names.items()}
    if not re.search(r"'WFC3'\s*:\s*'hst_wfc3_0667[.]imap'",tables["hst_1377.pmap"]):
        raise ValueError("Wrong WFC3 instrument mapping")
    imap = tables["hst_wfc3_0667.imap"]
    refs = {tag:next(n for n in tables if "_"+tag+"_" in n) for tag in ("biacfile","pctetab","drkcfile")}
    for tag, name in refs.items():
        if not re.search(rf"'{tag}'\s*:\s*'{re.escape(name)}'",imap):
            raise ValueError("Wrong reference mapping")
    rawdir=root/"BKL046-SPCC-NGC1850-ibrido-cte-v674"
    expected=json.loads(checked(rawdir/"ingressi.json",
        "11147a1c0857531601531e843d3606b5037024b25123856ec9ac8929f7369295"))["sha256"]
    result=[]
    for rootname in ("ibch01ttq","ibch01tvq","ibch01u9q"):
        name=f"{rootname}-raw.fits"
        checked(rawdir/name,expected[name])
        h=fits.getheader(rawdir/name)
        assert h["DETECTOR"]=="UVIS" and h["PCTECORR"]=="OMIT" and h["SUBARRAY"]
        when=f'{h["DATE-OBS"]} {h["TIME-OBS"]}'
        hypothetical={}
        for tag,name in refs.items():
            body=tables[name]
            cond=re.search(r"rmap_relevance.*",body)[0]
            if not all(token in cond for token in ("DETECTOR","UVIS","PCTECORR","PERFORM")):
                raise ValueError("Unexpected relevance expression")
            opts=re.findall(r"'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)'\s*:\s*'([a-z0-9_]+[.]fits)'",body)
            epoch, ref=max((epoch,ref) for epoch,ref in opts if epoch<=when)
            hypothetical[tag]=dict(file=ref,useAfter=epoch)
        result.append(dict(root=rootname,observed=when,archiveSwitch=h["PCTECORR"],
                           hypotheticalPerformReferences=hypothetical))
    return result


def run_control(root, work, dll_dir, padding):
    original=Path(root)/"BKL046-SPCC-NGC1850-controllo-cte-v679"
    source=checked(original/"verifica.py",CONTROL_SHA).decode("utf-8")
    selector='        restored=model.restore(original,factors,h2["PCTERNOI"])'
    replacement='        original=replace_missing_rows(original)\n'+selector
    if source.count(selector)!=1:
        raise ValueError("Kernel input binding changed")
    if padding is not None:
        source=source.replace(selector,replacement)
    helper=types.ModuleType("control_adapter")
    def replace_missing_rows(incoming):
        isolated=incoming.copy()
        isolated[:1027,:]=padding
        isolated[2051:,:]=padding
        if not np.array_equal(incoming[1027:2051,:],isolated[1027:2051,:]):
            raise ValueError("Measured input pixels changed")
        return isolated
    helper.np,helper.fits,helper.replace_missing_rows=np,fits,replace_missing_rows
    exec(compile(source,"v679","exec"),helper.__dict__)
    with redirect_stdout(StringIO()) as buffer:
        helper.main(root,original,dll_dir)
    return json.loads(buffer.getvalue())


def main(root, work, dll_dir):
    selectors=crds(root,work)
    known=json.loads(checked(root/"BKL046-SPCC-NGC1850-controllo-cte-v679/riscontro.json",V679_REPORT))
    control=run_control(root,work,dll_dir,None)
    if control!=known:
        raise ValueError("Unmodified archival control differs")
    real={a["sourceId"]:a["modelCorrectionFraction"] for a in control["sourceApertures"] if a["apertureClean"]}
    alternatives=[]
    for fill in (0,1,12,25):
        report=run_control(root,work,dll_dir,fill)
        cases=[]
        for row in report["sourceApertures"]:
            sid=row["sourceId"]
            if sid in real:
                val=row["modelCorrectionFraction"]
                cases.append(dict(sourceId=sid,correctionFraction=val,
                                  changeFromFullColumnFraction=val-real[sid]))
        if len(cases)!=len(real):
            raise ValueError("Missing aperture comparison")
        alternatives.append(dict(fillElectrons=fill,apertures=cases))
    print(json.dumps(dict(schema="BKL046-WFC3-YCTE-missing-rows-v680",
                          context="hst_1377.pmap",selectors=selectors,
                          testedControlDataset=control["dataset"], retainedRowsZeroBased=[1027,2050],
                          fullColumnCorrectionFraction=real,boundaryScenarios=alternatives,
                          original2010ImagesCorrected=False,scientificClosures=0),
                     indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[4])
    import numpy as np
    from astropy.io import fits
    main(*(Path(x) for x in sys.argv[1:4]))
