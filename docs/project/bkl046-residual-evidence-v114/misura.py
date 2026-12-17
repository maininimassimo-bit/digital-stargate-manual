"""Score the fixed opposed-order cohort with the same stellar-aperture selection."""
from hashlib import sha256
from math import comb, exp, log
import json
from pathlib import Path
from statistics import median
import sys

PLAN="07d40915002977eda7463d1cdf90c4f36755338d4e6de15ac8e8649abfff9de1"
ROLES=("nominalFirst","offsetFirst")


def pin(raw):
    return sha256(raw).hexdigest()


def read(path,expected):
    raw=path.read_bytes()
    assert pin(raw)==expected,path
    return raw


def obj(path,expected):
    return json.loads(read(path,expected))


def load(path,expected,replacements=()):
    source=read(path,expected).decode()
    for old,new in replacements:
        assert source.count(old)==1,(path,old)
        source=source.replace(old,new)
    scope={"__name__":"locked_helper"}
    exec(compile(source,str(path),"exec"),scope)
    return scope


def write(path,data):
    raw=(json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
    assert path.read_bytes()==raw
    return pin(raw)


def score(stars):
    positive=[row for row in stars if min(row["fluxA"],row["fluxB"])>0]
    baseline=[row for row in positive if 2 not in (row["ccd"],row["partnerCCD"])]
    selected=[row for row in positive if row["ccd"]==row["partnerCCD"]==2]
    ref_ccds=sorted({row["ccd"] for row in baseline})
    peer_ccds=sorted({row["partnerCCD"] for row in baseline})
    calibration_ok=len(baseline)>=12 and min(len(ref_ccds),len(peer_ccds))>=2
    estimate=None
    scale=None
    if calibration_ok and selected:
        center=median(log(row["fluxA"]/row["fluxB"]) for row in baseline)
        scale=exp(center)
        estimate=median(log(row["fluxA"]/row["fluxB"])-center for row in selected)
    return dict(acceptedApertures=len(stars),nonpositive=len(stars)-len(positive),ccd2Both=len(selected),
                calibratorStars=len(baseline),calibratorReferenceCCDs=ref_ccds,
                calibratorPartnerCCDs=peer_ccds,commonScale=scale,medianSignedLogResidual=estimate,
                eligible=calibration_ok and len(selected)>=12)


def main(root,survey,deps,base,tiles_pin,catalog_pin):
    plan=obj(root/"protocollo-misura.json",PLAN)
    cohort=obj(survey/"coorte.json",plan["cohortSha256"])
    design=obj(survey/"protocollo.json",plan["prospectivePlanSha256"])
    assert cohort["protocolSha256"]==plan["prospectivePlanSha256"]
    assert design["schema"]=="BKL046_IGAPS_TEMPORAL_ORDER_MATCHED_NIGHTS_V1"
    acquisition=obj(survey/"acquisizione.json",plan["acquisitionSha256"])
    assert acquisition["cohortSha256"]==plan["cohortSha256"]
    headers=obj(survey/"verifica-header.json",plan["headerSha256"])
    assert headers["acquisitionSha256"]==plan["acquisitionSha256"]
    chronology={tuple(row["runs"]):row["type"] for row in headers["verifiedChronology"]}
    assert len(chronology)==22
    historical=base/"BKL046-IGAPS-fotometria-trasferita-2003-v1"
    protocol=obj(historical/"protocollo.json",plan["historicMeasurementPlanSha256"])
    sys.path.insert(0,str(deps))
    from astropy.utils import iers
    iers.conf.auto_download=False
    program=load(base/"BKL046-IGAPS-applicazione-fotometria-v1"/"misura.py",plan["photometryProgramSha256"],(
        ('ref["data"][gy,gx],rolled)','ref["data"][gy,gx],rolled,peer["ccd"])'),))
    reuse=load(base/"BKL046-IGAPS-CCD2-misure-v1"/"misura.py",plan["reuseMeasurementProgramSha256"],(
        ("ccd,x,y,p,q=obs","ccd,x,y,p,q,partner=obs"),
        ('sourceId=star["source_id"],ccd=ccd,x=x,y=y,bin=bucket,',
         'sourceId=star["source_id"],ccd=ccd,partnerCCD=partner,x=x,y=y,bin=bucket,')))
    mask=load(base/"BKL046-IGAPS-sensibilita-Gaia-v1"/"misura.py",plan["maskProgramSha256"])
    helpers=program["load_helpers"](base,plan["pairMeasureSha256"],deps)
    helpers["MAP"]=survey
    backgrounds=obj(root/"finestre.json",tiles_pin)["fieldMeasurements"]
    catalogues={row["field"]:row for row in obj(root/"cataloghi.json",catalog_pin)}
    assert set(backgrounds)==set(catalogues)=={night[role]["family"] for night in cohort["nights"] for role in ROLES}
    nights=[]
    details={}
    for entry in cohort["nights"]:
        night=entry["nominalFirst"]["night"]
        contrasts={}
        for role in ROLES:
            field=entry[role]
            name=field["family"]
            assert field["night"]==night and chronology[tuple(field["runs"])]==role
            cat=catalogues[name]
            if not backgrounds[name]["tiles"]:
                assert cat==dict(field=name,rows=0,reason="NO_BACKGROUND_WINDOWS")
                stars=[]
                selection=dict(reason="NO_BACKGROUND_WINDOWS",windowSelection=backgrounds[name]["selection"])
            else:
                raw=read(root/(name+".csv"),cat["sha256"])
                if "partitionedRectangles" in cat:
                    assert cat["partitionedRectangles"]
                    for part in cat["partitionedRectangles"]:
                        read(root/part["adql"],part["querySha256"])
                        read(root/part["votable"],part["votableSha256"])
                else:
                    read(root/(name+".vot"),cat["votableSha256"])
                read(root/(name+".adql"),cat["querySha256"])
                stars,_,selection=reuse["measure"](field,acquisition,survey,helpers,program,mask,
                                                    backgrounds[name],raw,protocol)
            assert all(1<=row["partnerCCD"]<=4 for row in stars)
            contrasts[role]=dict(field=name,runs=field["runs"],selection=selection,**score(stars))
            details[name]=stars
        a,b=(contrasts[r] for r in ROLES)
        ok=a["eligible"] and b["eligible"]
        difference=b["medianSignedLogResidual"]-a["medianSignedLogResidual"] if ok else None
        nights.append(dict(night=night,**contrasts,eligible=ok,orderContrast=difference))
        print(night,a["ccd2Both"],b["ccd2Both"],difference,flush=True)
    assert len(nights)==11 and len(details)==22
    assert len({r["night"] for r in nights})==11
    n=len(nights)
    positives=sum(r["eligible"] and r["orderContrast"]>0 for r in nights)
    passed=sum(r["eligible"] for r in nights)
    exact=sum(comb(n,k) for k in range(positives,n+1))/2**n if passed==n else None
    detail_pin=write(root/"misure.json",details)
    report=dict(schema=plan["schema"],axis="NOISE_FLUX/3",cohortSha256=plan["cohortSha256"],
                designSha256=plan["prospectivePlanSha256"],measurementPlanSha256=PLAN,
                detailsSha256=detail_pin,windowsSha256=tiles_pin,catalogueSha256=catalog_pin,
                nights=nights,eligibleNights=passed,positiveEligibleNights=positives,
                oneSidedExactP=exact,promoteDirectionalContrast=exact is not None and exact<=.05,
                scientificClosure=False,pixInsightStarted=False)
    print(write(root/"riepilogo.json",report))


if __name__=="__main__":
    *paths,tiles,catalog=sys.argv[1:]
    main(*map(Path,paths),tiles,catalog)
