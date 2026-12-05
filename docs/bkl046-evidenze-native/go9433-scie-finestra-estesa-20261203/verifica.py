import hashlib
import json
from pathlib import Path
import sys


SOURCE="823b4d65f2495b30b55ada5a48bc2f5e86de023abc869ac6be0f6a5d9e5e5783"
LEDGER="20a3701dde7c3c507bd387912db3b4e718fe17c53100210fd277e454bc9350b3"
LABELS=("visit01","visit95")


def pinned(path,wanted):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=wanted:
        raise ValueError(f"Frozen file differs: {path.name}")
    return raw


def main():
    directory,archive,dependencies=map(Path,sys.argv[1:])
    dossier=archive/"bkl046-ngc104-go9433-aperture-v762"
    source=dossier/"flux-aperture.py"
    source_text=pinned(source,SOURCE).decode()
    parent=json.loads(pinned(dossier/"flux-ledger.json",LEDGER))
    long_targets=[row for row in parent["sources"] if any(row[label]["status"]=="TRAIL_TOUCHES_WINDOW" for label in LABELS)]
    controls=[row for row in parent["sources"] if all(row[label]["status"]=="SATURATED_CORE" for label in LABELS)][::5]
    if len(long_targets)!=4 or len(controls)!=13:
        raise ValueError("Frozen cohort differs")
    subset={r["sourceOrdinal"]:r for r in long_targets+controls}
    prefix,separator,_=source_text.partition('one,reg1=visit(')
    trigger="            status[i]=compare(p1,p2,a,adq,b,bdq,pams[chip],ae,be)"
    if not separator or prefix.count(trigger)!=1:
        raise ValueError("Frozen visitation boundary differs")
    prefix=prefix.replace(trigger,"            status[i]=series(i,p1,p2,a,adq,b,bdq,pams[chip],ae,be)")
    ns={"__name__":"pinned_aperture","__file__":str(source)}
    args=sys.argv
    try:
        sys.argv=[str(source),str(archive/"bkl046-ngc104-go9433-fits-v756"),
                  str(archive/"bkl046-ngc104-go9433-short-matches-v757"/"short-matches.json"),
                  str(directory/"unused-original-output.json"),str(dependencies),
                  str(archive/"bkl046-ngc104-go9433-pam-v759")]
        exec(compile(prefix,str(source),"exec"),ns)
    finally:
        sys.argv=args

    np=ns["np"]
    defaults={key:ns[key] for key in ("side","yy","xx","rsq","disk","central","annulus","tiny","sector")}
    default_sky=ns["sky"].__defaults__
    def series(i,*inputs):
        if i not in subset:
            return None
        response={}
        for side in (40,56,72):
            yy,xx=np.mgrid[-side:side+1,-side:side+1]
            rsq=xx*xx+yy*yy
            ns.update(side=side,yy=yy,xx=xx,rsq=rsq,disk=rsq<=25,central=rsq<=9,
                      annulus=(rsq>=100)&(rsq<=225),tiny=rsq<=4,
                      sector=np.floor((np.arctan2(yy,xx)+np.pi)*(8/(2*np.pi))).astype(int)%8)
            ns["sky"].__defaults__=(ns["annulus"],)
            row=ns["compare"](*inputs)
            keep=("status","trailPixels","shortFlags","longFlags","aperturePixels","ratioNormalized")
            response[str(side)]={key:row[key] for key in keep if key in row}
        ns.update(defaults)
        ns["sky"].__defaults__=default_sky
        return response

    ns["series"]=series
    rows={}
    for label,parms in zip(LABELS,(("j6mf01b0q","j6mf01b1q","first","sourceExtension"),
                                  ("j6mf95l3q","j6mf95l4q","second","targetExtension")),strict=True):
        values,_=ns["visit"](*parms)
        rows[label]=values
    outputs=[]
    for i,record in subset.items():
        arms={}
        for label in LABELS:
            result=rows[label][i]
            previous=record[label]
            if result["40"]["status"]!=previous["status"]:
                raise ValueError("Baseline status differs")
            if "ratioNormalized" in previous:
                np.testing.assert_allclose(result["40"]["ratioNormalized"],previous["ratioNormalized"],rtol=1e-10,atol=0.)
            arms[label]=result
        outputs.append(dict(ordinal=i,windowCensored=record in long_targets,visits=arms))
    report=dict(schema="BKL046_GO9433_EXTENDED_TRAIL_WINDOW_V1",sourceSha256=SOURCE,ledgerSha256=LEDGER,
                baselineReproduced=2*len(subset),rows=outputs,absoluteFluxVerified=False,
                nativeExecutions=0,scientificClosures=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
