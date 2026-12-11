"""Use independent SHASSA morphology to vary the modeled VPHAS r line term."""
from hashlib import sha256
import json
from pathlib import Path
import sys


DRIVER="BKL046-M20-ZTF-VPHAS-Confronto-Diffuso-20261207/confronta.py"
BASE="BKL046-M20-ZTF-VPHAS-Confronto-Diffuso-20261207/riscontro.json"
RESPONSE="BKL046-M20-NB659-Segmento-C-20261207/riscontro.json"
PINS={
    DRIVER:"97624863616ff82c8d1a677d89b4988751eeddee766306635b86dad6520b7a05",
    BASE:"2cacc099c2166ff09e66f4514824aee4726dfc3d01a732ce28c20cee5f9a1475",
    RESPONSE:"18f337db1fd984aaa92052220f4f9495a8e0e84c7ee267806295834251b5dd5e",
}


def need(condition,message):
    if not condition:
        raise ValueError(message)


def pinned(root,file):
    raw=(root/file).read_bytes()
    need(sha256(raw).hexdigest()==PINS[file],"SOURCE:"+file)
    return raw


def patch(source,old,new):
    need(source.count(old)==1,"INTERFACE:"+old)
    return source.replace(old,new)


def estimate_line(np,plane,proxies,shassa,training):
    # The line template is from an independent survey, not the held NB image.
    i=proxies[:,2]
    ic=(i-i[training].mean())/i[training].std()
    center=shassa[training].mean()
    design=np.column_stack((plane,ic,shassa-center))
    need(np.linalg.matrix_rank(design[training])==5,"LINE_SLOPE_RANK")
    coef=np.linalg.lstsq(design[training],proxies[training,:2],rcond=None)[0]
    nb,r=coef[-1]
    need(np.isfinite([nb,r]).all(),"LINE_PROJECTION")
    return shassa-center,dict(nbAduPerRayleigh=float(nb),rAduPerRayleigh=float(r),
                              estimatedRPerNb=float(r/nb) if nb!=0 else None)


def main(root,work,assets,archive):
    source=pinned(root,DRIVER).decode("utf-8-sig")
    previous=json.loads(pinned(root,BASE))
    response=json.loads(pinned(root,RESPONSE))["summaries"]["publishedSegmentC"]
    low,high=response["rPerNbLineAdu"]
    need(0.16<low<high<0.21,"LINE_RESPONSE_RANGE")
    ratios=dict(low=low,mid=(low+high)/2,high=high)
    result={}

    def control(evaluator,*args):
        result.update(evaluator(*args,line_ratios=ratios))

    source=patch(source,"def evaluate(np,x,y,cells,coarse,shassa,bands,flux,grey,usable,ids):",
                 "def evaluate(np,x,y,cells,coarse,shassa,bands,flux,grey,usable,ids,line_ratios=None):")
    source=patch(source,'    configs={"plane":(),"planeAndR":(1,),"planeAndRI":(1,2)}',
                 '    configs={"plane":(),"planeAndR":(1,),"planeAndRI":(1,2)}\n'
                 '    if line_ratios is not None:\n'
                 '        configs={key:(1,2) for key in ("planeAndRI",*line_ratios)}')
    source=patch(source,"            for key,indices in configs.items():",
                 "            if line_ratios is not None:\n"
                 "                template,estimate=estimate_line(np,plane,proxies,shassa,training)\n"
                 '                folds[-1]["lineProjection"]=estimate\n'
                 "            for key,indices in configs.items():")
    source=patch(source,"                    values=proxies[:,i]",
                 "                    values=proxies[:,i]\n"
                 "                    if i==1 and line_ratios is not None and key in line_ratios:\n"
                 '                        values=values-line_ratios[key]*estimate["nbAduPerRayleigh"]*template')
    hook="            metrics=evaluate(np,xs,ys,kept,slot,shassa,bands,flux,grey,usable,ids)"
    source=patch(source,hook,hook+"\n"
                 "            control(evaluate,np,xs,ys,kept,slot,shassa,bands,flux,grey,usable,ids)")
    scope=dict(__name__="m20_shassa_line",estimate_line=estimate_line,control=control)
    exec(compile(source,str(root/DRIVER),"exec"),scope)
    actual=scope["main"](root,work,assets,archive)
    need(actual==previous and len(result)==3,"DIFFUSE_REPLAY")
    need(all(result[mode]["models"]["planeAndRI"]==previous["result"]["metrics"][mode]["models"]["planeAndRI"]
             for mode in result),"UNCORRECTED_CONTROL")
    for mode in result.values():
        for comparison in mode["models"].values():
            # Correlation with the injected covariate is not independent evidence.
            comparison["rank"]={key:score for key,score in comparison["rank"].items() if "SHASSA" not in key}
    return dict(schema="BKL046_M20_SHASSA_LINE_LEAKAGE_SENSITIVITY_V1",pins=PINS,
                modeledRPerNbLineAdu=ratios,shassaUsedAsLineTemplate=True,independentLineValidation=False,
                shassaPixels=252,result=result,scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(*(Path(item) for item in sys.argv[1:5]))
    with Path(sys.argv[5]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
