"""Separate source attenuation from background shift with an injection-aware training mask."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile


GRID="BKL046-ZTF-M20-Fondo-Diffuso-Griglia-20261207"
PINS={
    "driver":"962c42568a5c6c62d927e0ee57b7cb5d0e6b4013a1a15e97aaff67f9b2188898",
    "grid":"f728c040128cf75a15e8c7625157b613472c5d81eb0d63a43472ef7ac1487fb6",
    "morphology":"7e6d286cf6124da4d8bb00443478c1619005104b65c740820215f371902fb687",
}
PROFILES=("ellipse30","ellipse120","circle")


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def pinned(path,pin):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==pin,"SOURCE_PIN:"+path.name)
    return raw


def main(root,work):
    reports=json.loads(pinned(root/GRID/"riscontro.json",PINS["grid"]))
    need(reports["baseline64Exact"] and reports["fixedTemplateCentres"],"BASELINE_SCOPE")
    engine=root/"BKL046-ZTF-Filamenti-Trasferimento-Morfologie-20261207"/"morfologie.py"
    source=pinned(engine,PINS["morphology"]).decode("utf-8-sig")
    ops={"__name__":"m20_mask_control"}
    exec(compile(source,str(engine),"exec"),ops)
    pinned(root/GRID/"griglia.py",PINS["driver"])
    names=(
        "BKL046-ZTF-Filamenti-Forma-Maschera-20261207/fonti",
        "BKL046-ZTF-Fondo-Guadagno-Notti-20261207",
        "BKL046-ACS-WFC-runtime-7.2.0",
        "BKL046-ZTF-Filamenti-Iniezione-Pixel-20261207",
        "BKL046-ZTF-Filamenti-Maschera-Da-Altre-Notti-20261207",
        "BKL046-ZTF-Filamenti-Campo-Indipendente-20261207",
        "BKL046-ZTF-Filamenti-Segnale-Spurio-Maschera-20261207",
    )
    paths=[root/name for name in names]
    with tempfile.TemporaryDirectory(dir=work,prefix="m20-known-") as directory:
        env=ops["helpers"](*paths,Path(directory))
        np,tools=env["np"],env["tools"]
        visits=env["load_field"](paths[0],"M20",tools["acquisition"])
        baseline=env["env"]["baseline"]["fields"]["M20"]
        need([row[0] for row in visits]==reports["fixedNightRoster"],"NIGHT_ROSTER")
        residual=env["env"]["residual"]
        result={}
        for size in (32,16):
            tools["protocol"]["cellPx"]=size
            x,y,common,nights,_=tools["maps"](visits)
            frozen=reports["cells"][str(size)]
            need(len(common)==frozen["commonCells"],"CELL_REPLAY")
            xs,ys=x[common],y[common]
            design=tools["plane_basis"](xs,ys)
            original=np.array([[np.median(n[i][1]) for i in common] for n in nights])
            zero=np.zeros(len(common),dtype=bool)
            reference={mode:{(r["positionWidth"],r["amplitude"],r["night"]):r
                             for r in frozen["measurements"]["profiles"][mode]["rows"]
                             if r["state"]=="MEASURED" and r["templateCoverage"]>=.5}
                       for mode in PROFILES}
            shared=set.intersection(*(set(rows) for rows in reference.values()))
            need(len(shared)==frozen["summary"]["coverage"]["0.5"]["cases"],"COMMON_COVERAGE_SCOPE")
            rows=[]
            for mode in PROFILES:
                for pattern,amplitude in sorted({key[:2] for key in shared}):
                    case=baseline["cases"][pattern]
                    center=case["centerXY"]
                    width=int(pattern.split("/")[-1].removesuffix("px"))
                    profile=ops["template"](np,xs,ys,center,width,mode)
                    aperture=profile>=np.exp(-2.)
                    masks={"apertureOnly":aperture,"threeSigma":profile>=np.exp(-4.5)}
                    injected=np.array([[np.median(raw+int(amplitude)*ops["template"](
                        np,*xy,center,width,mode)) for xy,raw in (night[i] for i in common)]
                        for night in nights])
                    for hold,visit in enumerate(visits):
                        key=pattern,amplitude,visit[0]
                        if key not in shared:
                            continue
                        delta=(injected-original)[hold]
                        total=float(delta[aperture].sum())
                        need(total>0,"POSITIVE_APERTURE")
                        blank=residual(original[hold],design,zero)
                        unmasked_delta=residual(delta,design,zero)
                        row=reference[mode][key]["rules"]["unmasked"]
                        need(abs(float(unmasked_delta[aperture].sum())/total-row["flux"])<1e-12
                            and abs(float(np.linalg.norm(unmasked_delta[aperture]-delta[aperture])/
                                          np.linalg.norm(delta[aperture]))-row["l2"])<1e-12,
                            "BASELINE_ENDPOINT_REPLAY")
                        scores={}
                        for mask_name,mask in masks.items():
                            background=residual(original[hold],design,mask)
                            difference=residual(delta,design,mask)
                            changed=residual(injected[hold],design,mask)
                            need(background is not None and difference is not None and changed is not None,
                                 "MASK_TRAINING_SUPPORT")
                            need(float(np.max(np.abs(changed-background-difference)))<=1e-9,
                                 "LINEAR_DECOMPOSITION")
                            flux=float(difference[aperture].sum())/total
                            l2=float(np.linalg.norm(difference[aperture]-delta[aperture])/
                                     np.linalg.norm(delta[aperture]))
                            offset=float((background-blank)[aperture].sum())/total
                            signal=abs(flux-1)<=.05 and l2<=.05
                            scores[mask_name]=dict(trainingCells=int((~mask).sum()),flux=flux,l2=l2,
                                offsetFromUnmasked=offset,recoveredSignal=signal,
                                recoveredAndBaselineStable=signal and abs(offset)<=.05)
                        rows.append(dict(mode=mode,case=pattern,amplitude=amplitude,night=visit[0],
                                         coverage=reference[mode][key]["templateCoverage"],scores=scores))
            need(len(rows)==3*len(shared),"RESULT_SCOPE")
            result[str(size)]=dict(sharedCases=len(shared),rows=rows,summary={
                mask_name:{mode:{endpoint:sum(row["scores"][mask_name][endpoint]
                                    for row in rows if row["mode"]==mode)
                            for endpoint in ("recoveredSignal","recoveredAndBaselineStable")}
                           for mode in PROFILES}
                for mask_name in ("apertureOnly","threeSigma")})
    return dict(schema="BKL046_M20_DIFFUSE_KNOWN_INJECTION_MASK_V1",
                sourcePins=PINS,maskUsesKnownInjection=True,productionRuleQualified=False,
                samples=result,nativeExecutions=0,scientificClosures=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("xb") as stream:
        stream.write((json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode())
    for size,record in report["samples"].items():
        print(size,record["sharedCases"],json.dumps(record["summary"],sort_keys=True))
