from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import sys

base=Path(__file__).resolve().parent
names=("BKL-046-CONOSCENZA-SATURAZIONE-ADDENDUM-v7.json","rendiconto-VM-v69.json")


def need(ok,message):
    if not ok:
        raise ValueError(message)


def sources():
    listing=json.loads((base/"fonti.json").read_bytes())
    data={}
    evidence=[]
    for row in listing:
        key=row["id"]
        raw=(base/"fonti-verificate"/f"{key}.json").read_bytes()
        need(sha256(raw).hexdigest()==row["reportSha256"],key)
        data[key]=json.loads(raw)
        evidence.append({name:row[name] for name in ("id","commit","path","reportSha256","archiveSha256")})
    return data,evidence


def numerical(data):
    drizzle=data["tracciaMast"]
    need(drizzle["logFormsAgreeOnExtractedEvidence"],"MAST trace agreement")
    driz_runs=[x["subruns"][-2:] for x in drizzle["associations"].values()]
    need(len(driz_runs)==2 and all(len(r)==2 for r in driz_runs),"MAST final passes")
    need(all(p["drizCREnabled"] and p["resetbits"]=="4096" and p["finalCrbit"]=="4096"
             for rows in driz_runs for p in rows),"MAST final bit settings")
    calacs=data["fltCalacs"]
    need(calacs["guestExit"]==0 and not calacs["cteCorrectionExecuted"] and
         not calacs["astrodrizzleExecuted"],"FLT execution flags")
    rows=[s for r in calacs["exposures"].values() for s in r["samples"]]
    need(len(rows)==24 and all(s["noCTE"]==0 and s["archivedFLT"]==s["archivedFLC"]==4096 for s in rows),
         "FLT calibrated samples")
    photo=data["fltFotometria"]
    chips=[c for e in photo["arrayReadback"].values() for c in e.values()]
    need(len(chips)==4 and all(c[k]["equal"]==c[k]["pixels"] for c in chips for k in ("SCI","ERR")),
         "Science plane and error plane readback")
    need(all(c["DQ"]["exclusively4096"]==c["DQ"]["changed"] and c["DQ"]["otherBitsChanged"]==0 for c in chips),
         "Unexpected DQ differences")
    comparisons=data["caricaSatura"]
    n=Counter()
    visits={}
    extrema=[]
    spans=[]
    for visit,prefix in (("j9l9ab010","j9l9aby"),("j9l9ad010","j9l9ada")):
        exposures=[e for e in comparisons["exposures"] if e["root"].startswith(prefix)]
        need(len(exposures)==4,visit)
        candidates=[(oid,c) for e in exposures for oid,c in e["results"].items()]
        measured=[(oid,c) for oid,c in candidates if c["status"]=="MEASURED"]
        accepted=[(oid,c) for oid,c in measured if c["withinFivePctBothBackgrounds"]]
        rejected=[c for _,c in candidates if c["status"]!="MEASURED"]
        n.update(c["status"] for _,c in candidates)
        visits[visit]=dict(combinations=len(candidates),measured=len(measured),accepted=len(accepted),
                           sources=len({oid for oid,c in accepted}),
                           rejectedWith4096=sum(c.get("cr4096InAperture",0)>0 for c in rejected))
        extrema.extend(v for _,c in measured for m in c["measurements"] for v in m["errorsPct"])
        spans.extend(c["trailSpanY"] for _,c in measured)
    need(n=={"MEASURED":41,"INSUFFICIENT_SUPPORT":23} and len(extrema)==164,"Long trial result")
    need(all(v["measured"]==v["accepted"] and v["sources"]==8 for v in visits.values()),"Visit agreement")
    total=sum(c["DQ"]["changed"] for c in chips)
    return dict(
        lineage=dict(archiveTraceFinalRuns=sum(map(len,driz_runs)), matchedDQPositions=len(rows),
                     equalSCIPixels=sum(c["SCI"]["pixels"] for c in chips),
                     equalERRPixels=sum(c["ERR"]["pixels"] for c in chips), dq4096Only=total),
        shortReference=photo["summary"],
        directCharge=dict(visits=visits, outcomes=dict(n), comparisons=len(extrema),
                          minErrorPct=min(extrema), maxErrorPct=max(extrema),
                          verticalTrailPixels=[min(spans),max(spans)],
                          distinctSources=8))


def build():
    data,evidence=sources()
    prior=data["conoscenzaV6"]
    ledger=data["residuiV68"]
    need(prior["baselineVersion"]=="1.171" and not prior["finalKnowledge"] and
         prior["scientificClosures"]==prior["nativeExecutions"]==0,"Prior knowledge state")
    expected=dict(axes=25,criteria=14521,families=7,ownerCriteriaOpen=19,requirements=4920,
                  scientificClosures=0,completeGitHubTransfer=False,completeStudy=False,finalKnowledge=False)
    need(ledger["scope"]==expected,"Residual scope changed")
    need(len(ledger["axes"])==25 and all(x["state"]=="OPEN" for x in ledger["axes"].values()),
         "Residual axis status")
    need({x["id"] for x in prior["axes"]}=={f"SATURATION_BLEND/{i}" for i in range(1,5)} and
         all(x["status"]=="OPEN" for x in prior["axes"]),"Inherited saturation axes")
    observed=numerical(data)
    references={e["id"]:e for e in evidence}
    result=dict(protocol="BKL046_KNOWLEDGE_SATURATION_ADDENDUM_V7",
                status="PROVISIONAL_EVIDENCE_APPEND_ONLY",baselineVersion=prior["baselineVersion"],
                previousAddendum=references["conoscenzaV6"],inheritedResidualLedger=references["residuiV68"],
                axes=deepcopy(prior["axes"]),evidence=evidence,findings=observed,
                remaining=[
                    "Estendere il campione oltre un campo ACS/WFC F606W e oltre scie di 3–7 pixel.",
                    "Verificare CTE, altri pattern di saturazione, sorgenti sovrapposte e incertezza di flusso.",
                    "Riprodurre la maschera DrizzlePac ed eseguire i casi PixInsight ammessi dal coordinatore.",
                    "Riconciliare la consegna completa e il file di conoscenza finale."
                ],completeStudy=False,finalKnowledge=False,completeGitHubTransfer=False,
                nativeExecutions=0,scientificClosures=0)
    new=deepcopy(ledger)
    new["schema"]="BKL046_RESIDUAL_LEDGER_V69_APPEND_ONLY"
    new["previous"]=references["residuiV68"]
    new["previousArchiveSha256"]=references["residuiV68"]["archiveSha256"]
    new["evidence"]=evidence
    new["inputsSha256"]={row["id"]:row["reportSha256"] for row in evidence}
    new["newResults"]=observed
    new["axes"]["SATURATION_BLEND/1"]["evidenceV69"]=["tracciaMast","fltCalacs","fltFotometria","caricaSatura"]
    new["axes"]["SATURATION_BLEND/4"]["evidenceV69"]=["caricaSatura"]
    new["operationalInterpretationV69"]={
        "representation":"Somma diretta della carica registrata su scie sub-ADC e isolate",
        "scope":"8 sorgenti NGC288 ACS/WFC F606W, gain 2, 2 pose brevi, 8 pose lunghe",
        "qualification":"Riscontro empirico circoscritto, criteri di chiusura invariati"
    }
    need(ledger["ownerCriteria"]==new["ownerCriteria"] and
         ledger["scope"]==new["scope"] and ledger["scientificClosures"]==new["scientificClosures"]==0,
         "Obligation drift")
    return result,new


def main():
    mode=sys.argv[1:]
    need(mode in ([],["--verify"]),"Unknown argument")
    for name,payload in zip(names,build(),strict=True):
        text=json.dumps(payload,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+"\n"
        path=base/name
        if mode:
            need(path.read_bytes()==text.encode("utf-8"),name)
        else:
            with path.open("x",encoding="utf-8",newline="\n") as f:
                f.write(text)
    print("Verified knowledge v7 and residual ledger v69" if mode else "Generated knowledge v7 and residual ledger v69")


if __name__=="__main__":
    main()
