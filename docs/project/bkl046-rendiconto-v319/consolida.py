"""Reconcile angular-response experiments without changing any closure."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def need(condition,message):
    if not condition:
        raise ValueError(message)


def main(root,out):
    inputs=json.loads((root/"fonti.json").read_text(encoding="utf-8-sig"))
    docs={}
    for name,(_,_,expected) in inputs.items():
        raw=(root/"fonti"/(name+".json")).read_bytes()
        need(digest(raw)==expected,"SOURCE:"+name)
        docs[name]=json.loads(raw)
    parent,previous=docs["knowledge"],docs["ledger"]
    need(previous["knowledgeSha256"]==inputs["knowledge"][2]
         and len(previous["axes"])==25 and len(previous["ownerCriteria"])==19
         and not previous["finalKnowledgeAccepted"],"PARENT_STATE")
    vphas=docs["vphas"]["result"]
    width=docs["width"]["result"]
    kernel=docs["kernel"]["results"]
    strict=docs["strict"]["result"]
    weighted=docs["weighted"]["result"]
    days=list(width["nights"])
    need(days==list(kernel)==list(docs["weighted"]["ztfCoverageByVisit"]) and len(days)==4
         and width["jointStars"]==109 and strict["baseCommonCells"]==weighted["baseCommonCells"]==990
         and strict["cells"]==0 and weighted["cells"]==122 and weighted["nominal5arcsec"]["shassaPixels"]==83
         and weighted["nominal5arcsec"]["status"]=="INSUFFICIENT_COARSE_SUPPORT"
         and all(docs[k]["scientificClosures"]==docs[k]["nativeExecutions"]==0
                 for k in ("vphas","width","kernel","strict","weighted")),"MEASURED_SCOPE")
    models=("planeAndR","planeAndRI")
    sse={kind:{model:sum(x["narrowBandSse"] for x in vphas[kind]["unscaledNarrowBandResidualByQuadrant"][model])
               for model in models} for kind in ("native","commonPsf")}
    findings=dict(
        vphasInternal=dict(cells=vphas["native"]["threeBandCells"],pairedSamples=vphas["sampleCount"],heldSse=sse),
        ps1ZtfStellar=dict(commonStars=width["jointStars"],byVisit={
            day:dict(stars=kernel[day]["paired"],nativeAbsAt2Arcsec=kernel[day]["native"]["medianAbs"][1],
                     constantAbsAt2Arcsec=kernel[day]["constant"]["medianAbs"][1],
                     spatialAbsAt2Arcsec=kernel[day]["plane"]["medianAbs"][1]) for day in days}),
        diffuse=dict(nominalFwhmArcsec=docs["weighted"]["targetFwhmArcsec"],strictCells=strict["cells"],
                     normalizedCells=weighted["cells"],normalizedSamples=weighted["samples"],
                     coarseShassaPixels=weighted["nominal5arcsec"]["shassaPixels"],requiredShassaPixels=250),
        limits=["Stellar convolution reduces aperture-growth residuals on the held quadrants.",
                "An angularly matched diffuse comparison remains unqualified on this sample.",
                "The synthetic guard constrains the sampled spatial modes only."],
        nextTest="Locate the loss of common cells by survey and verify any broadened coverage with held sky regions and pre-convolution injections.")
    knowledge=encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V319",baseVersion=parent["baseVersion"],
                  parentSha256=inputs["knowledge"][2],delivery=parent["delivery"],dependencies=parent["dependencies"],
                  scientificClosures=0,finalKnowledgeAccepted=False,
                  additions=dict(m20AngularResponse=findings)))
    ledger=deepcopy(previous)
    references={"PSF_PIXEL/3":["vphas","width","kernel","strict","weighted"],
                "FILTER_COLOR/3":["vphas","kernel","strict","weighted"],
                "DIFFUSE_BACKGROUND/3":["vphas","strict","weighted"]}
    touched=set()
    for axis in ledger["axes"]:
        name=axis["id"]
        if name in references:
            need("additionalEvidenceV319" not in axis and name not in touched,"AXIS_STATE:"+name)
            axis["additionalEvidenceV319"]=dict(references=references[name],statusChanged=False)
            touched.add(name)
    need(touched==references.keys(),"AXIS_ROSTER")
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V319",previousLedgerSha256=inputs["ledger"][2],
                  knowledgeSha256=digest(knowledge),scientificClosuresAdded=0,
                  reconciliationV319=dict(sources=inputs,criteriaSupplemented=list(references),
                                          dependencies=parent["dependencies"]))
    reverse=deepcopy(ledger)
    for axis in reverse["axes"]:
        if axis["id"] in touched:
            del axis["additionalEvidenceV319"]
    del reverse["reconciliationV319"]
    for key in ("schema","previousLedgerSha256","knowledgeSha256","scientificClosuresAdded"):
        reverse[key]=previous[key]
    need(reverse==previous,"UNSCOPED_CHANGE")
    out.mkdir()
    for name,data in (("conoscenza-v319.json",knowledge),("rendiconto-v319.json",encode(ledger))):
        with (out/name).open("xb") as stream:
            stream.write(data)
        print(name,digest(data))


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
