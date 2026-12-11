"""Replay the frozen aperture analysis using two disjoint dome-flat pairs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path


HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/"BKL046-DECam-S12-Bias-Flat-Cielo-20261210"
SCRIPT_SHA="10ecec74c7c3eecd802ad9dcf9b36ba34a4881c202f92df7afbd3c41bf1c5944"
REPORT_SHA="658bd3366b7439f85578c4a7f72ae71b4f6d2d8a7660e0255afc9d47925d779e"
PROTOCOL_SHA="1a6cf097831ab9aee35622240da4a987572e81f9929f3b9a2e286d8bcbfe348c"
MODELS=("overscan","bias","flatFull","biasFull","flatPair13","biasPair13","flatPair24","biasPair24")
NAMES=("full","pair13","pair24")


def patch(source,start,stop):
    if source.count(start)!=1:
        raise ValueError(f"Frozen source interface changed: {start}")
    return source.replace(start,stop)


def calculate(np, positions, flux, original_count):
    brightness=np.median(flux[:,:,0],axis=1)
    memberships={"all":np.ones(len(flux),dtype=bool),"upTo10000":brightness<=10000,"above10000":brightness>10000}
    block=(positions[:,0]//512).astype(int)

    def dispersion(mask):
        selected=flux[mask]
        reference=selected[:,:,0]
        scales=np.median(reference/reference[:,[0]],axis=0)
        return np.expm1(np.ptp(np.log(selected/scales[None,:,None]),axis=1))

    def differences(p95):
        return {name:{"flatMinusOverscan":float(p95[2+2*i]-p95[0]),
                      "biasWithFlatMinusFlat":float(p95[3+2*i]-p95[2+2*i])} for i,name in enumerate(NAMES)}

    result={}
    keep=memberships["all"]
    values=dispersion(keep)
    for label, selection in memberships.items():
        count=int(selection.sum())
        row={"sources":count}
        if count>=12:
            delta=differences(np.quantile(values[selection],.95,axis=0))
            repeats=[]
            for omitted in np.unique(block):
                remain=block!=omitted
                included=selection[remain]
                if int(included.sum())>=12:
                    repeats.append(differences(np.quantile(dispersion(remain)[included],.95,axis=0)))
            row.update(p95Spread=dict(zip(MODELS,np.quantile(values[selection],.95,axis=0).tolist(),strict=True)),
                       medianSpread=dict(zip(MODELS,np.median(values[selection],axis=0).tolist(),strict=True)),
                       changes=delta,leaveOneBlockOutCount=len(repeats),
                       leaveOneBlockOutRange=({
                           method:{name:[min(item[method][name] for item in repeats),
                                         max(item[method][name] for item in repeats)] for name in metrics}
                           for method,metrics in delta.items()} if repeats else None))
        result[label]=row
    return {"v461Sources":original_count,"excludedComparedToV461":original_count-len(flux),"groups":result}


def main(sky,zeros,flats,output):
    protocol=(HERE/"PROTOCOLLO.md").read_bytes()
    source_path=PARENT/"misura.py"
    source=source_path.read_bytes()
    report=(PARENT/"riscontro.json").read_bytes()
    if [sha256(raw).hexdigest() for raw in (protocol,source,report)]!=[PROTOCOL_SHA,SCRIPT_SHA,REPORT_SHA]:
        raise ValueError("Frozen dependency differs")
    baseline=json.loads(report)["comparisons"]
    context={"__name__":"pinned_decam_flat","__file__":str(source_path),"calculate":calculate,"baseline":baseline,
             "increment_protocol":PROTOCOL_SHA,"increment_models":MODELS}
    code=source.decode("utf-8")
    code=patch(code,"def master_flats(np, fits, bias, folder, selected, stored, expected, amp, zero_map):",
                    "def master_flats(np, fits, bias, folder, selected, stored, expected, amp, zero_map, minimum=3):")
    code=patch(code,">= 3\n    cube[:, :, ~support]",">= minimum\n    cube[:, :, ~support]")
    edge="            maps = [(same_map, None), (None, flat_pair[0]), (same_map, flat_pair[1])]"
    code=patch(code,edge,edge+"""
            supports = {"full": available}
            for half,indices in (("pair13",(0,2)),("pair24",(1,3))):
                pair,support,_=master_flats(np,fits,bias,flat_folder,[flat_selection[group][i] for i in indices],
                    [flat_acquired["records"][group][i] for i in indices],expected,amp,same_map,minimum=2)
                maps.extend([(None,pair[0]),(same_map,pair[1])])
                supports[half]=support""")
    start=code.index('            summary = triplets["evaluate"]')
    end=code.index('            rows[f"{amp}-{group}"] = summary',start)
    code=code[:start]+'''            summary=calculate(np,pos,flux,baseline[f"{amp}-{group}"]["sources"])
            summary["flatMapValidFraction"]=supports
            if summary["excludedComparedToV461"]<0:
                raise ValueError("Common sample unexpectedly exceeds its parent")
'''+code[end:]
    code=patch(code,'"BKL046_DECAM_S12_BIAS_WITH_NIGHTLY_FLAT_V1", "protocolSha256": PLAN_PIN,',
        '"BKL046_DECAM_S12_DISJOINT_DOME_FLATS_V1", "protocolSha256": increment_protocol, "referenceProtocolSha256": PLAN_PIN,')
    exec(compile(code,str(source_path),"exec"),context)
    context["main"](sky,zeros,flats,output)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("sky","zeros","flats","output"):
        cli.add_argument(name,type=Path)
    p=cli.parse_args()
    main(p.sky,p.zeros,p.flats,p.output)