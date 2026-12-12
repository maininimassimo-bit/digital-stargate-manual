from hashlib import sha256
import base64
import json
from pathlib import Path
import subprocess
import sys


REFERENCES = """
previous f4972dff9ea2a7cd64a0d393d0fca94b1fa90962 BKL046-conoscenza-baseline-N11B-20261203 BKL-046-CONOSCENZA.json
requirementIndex 6ade9aff82654e0a4bc814c99cd47bcc69e62e71 BKL046-indice-pubblico-requisiti-20261203 indice.json
covariance a5b087159e68e5a7e481035f43583d69ee1ee9d5 BKL046-CFA-IC1805-covarianza-fuori-regione-20261203 riscontro.json
pointInjection 46f65625160604903508d34d4525dcb428f8a259 BKL046-CFA-IC1805-iniezione-prima-ricampionamento-20261203 riscontro.json
pixelInjection e160cdfbacabf2cd33e52419d4851abe177c2ce5 BKL046-CFA-IC1805-integrazione-pixel-20261203 riscontro.json
saturation 3229fa19a173ac530745d95946384262416dfc63 BKL046-CFA-IC1805-iniezione-saturazione-20261203 riscontro.json
spfcPipe bbf8147efc4238a6af2b20f6bef85be9a528a127 BKL046-MARS-DECam-SPFC-replica-integrata-20261203 riscontro.json
mgcInputs ab143f1475876533ba96bd51e3cce8288cc66eae BKL046-MARS-DECam-ingressi-differenziali-MGC-20261203 manifest.json
mgcEvaluator 78b274830394ff5bf0103dc1f934e643ac511366 BKL046-MARS-DECam-valutatore-differenziale-MGC-20261203 riscontro.json
remoteHistory 531e5eeb328dad95865c1b48fddd8d47de9a643f BKL046-consegna-rilettura-residui-20261203 riscontro.json
residualHistory 5e78bd0999bd6d16d814f36a234703c93b00a6ae BKL046-provenienza-residui-storici-20261203 riscontro.json
oldLedger b1c42e902fef96c352e35b9c6b8eed84b228e605 BKL046-recupero-registro-v1-v7-20261203 riscontro.json
"""
NOTES = {
 "CFA_DITHER_DRIZZLE/3": (["pixelInjection","saturation"], "Copertura completa e flusso conservato richiedono misure distinte. Restano da qualificare la risposta reale e i pesi nativi."),
 "CFA_DITHER_DRIZZLE/4": (["pointInjection","pixelInjection","covariance"], "I metodi sono confrontati allo stesso raggio RMS sul campo IC 1805. Restano aperte PSF equivalente, indipendenza della calibrazione e replica nativa."),
 "NOISE_FLUX/2": (["covariance","saturation"], "La stima cambia tra regioni e in presenza di esclusioni. Restano da separare rumore del rivelatore, struttura residua e registrazione."),
 "NOISE_FLUX/3": (["covariance"], "La covarianza attenua l’errore fuori regione in diversi casi, con eccezioni. Il rapporto non copre tutti i regimi di rumore."),
 "PSF_PIXEL/1": (["pointInjection","pixelInjection"], "La misura con sorgenti note riguarda larghezze e supporti selezionati su un campo; la risposta intrapixel reale resta da misurare."),
 "PSF_PIXEL/2": (["pointInjection","pixelInjection"], "La scelta di integrazione del pixel cambia il recupero dei profili più stretti. Restano forme ellittiche e orientamenti su un insieme indipendente."),
 "SATURATION_BLEND/1": (["saturation"], "L’iniezione isola l’esclusione per soglia; mancano blooming, non linearità e un riferimento fotometrico indipendente."),
 "DIFFUSE_BACKGROUND/1": (["mgcInputs","mgcEvaluator"], "Il controllo con verità nota separa fondo e perdita del segnale. Servono prodotti MGC nativi sugli ingressi attesi."),
 "VERSION_BACKEND/1": (["requirementIndex","residualHistory","oldLedger","spfcPipe"], "Gli originali e il collaudo di trasporto sono tracciati. Restano la verifica incrociata nativa e il trasferimento autorizzato del corpus."),
}


def main():
    directory,archive,physical=map(Path,sys.argv[1:])
    repo="maininimassimo-bit/digital-stargate-manual"
    branch="docs/bkl046-evidenze-native-20261201"
    loaded,sources={},{}
    for row in REFERENCES.strip().splitlines():
        key,commit,folder,name=row.split()
        path=f"{branch}/{folder}/{name}"
        first=(archive/folder/name).read_bytes()
        remote=subprocess.check_output(["gh","api",f"repos/{repo}/contents/{path}","--method","GET",
                                        "-f",f"ref={commit}","--jq",".content"])
        if first!=(physical/folder/name).read_bytes() or first!=base64.b64decode(b"".join(remote.split()),validate=True):
            raise ValueError(f"Evidence differs: {key}")
        loaded[key]=json.loads(first)
        sources[key]=dict(commit=commit,path=path,sha256=sha256(first).hexdigest(),bytes=len(first))
    previous=loaded["previous"]
    if len(previous["axes"])!=25 or len(previous["ownerCriteria"])!=19 or previous["scientificClosures"]!=0:
        raise ValueError("Unexpected baseline status")
    axes=[]
    for axis in previous["axes"]:
        row={**axis,"previousEvidence":axis["recentEvidence"],"recentEvidence":None}
        if axis["id"] in NOTES:
            proof,limit=NOTES[axis["id"]]
            if any(key not in sources for key in proof):
                raise ValueError("Unbound evidence reference")
            row["recentEvidence"]=dict(sources=proof,scopeAndLimit=limit)
        axes.append(row)
    r4=json.loads((directory/"r4-locale.json").read_bytes())
    if not r4["hostLockExclusivelyOpened"] or r4["completedReleasePresent"] or r4["registryWritten"] or r4["windowInputSent"]:
        raise ValueError("Unexpected coordinator status")
    noise,=[r for r in loaded["covariance"]["summary"] if r["method"]=="bilinear" and r["side"]==3]
    flux,=[r for r in loaded["pixelInjection"]["pairedPointComparison"]["rows"]
           if r["method"]=="bilinear" and r["radiusPixels"]==8 and r["sigmaPixels"]==.7]
    sat,=[r for r in loaded["saturation"]["summary"] if r["peak"]==30000]
    history=loaded["remoteHistory"]
    links=loaded["residualHistory"]["verifiedExactParentLinks"]+loaded["oldLedger"]["sha256LinksVerifiedV2ThroughV8"]
    if loaded["requirementIndex"]["requirements"]!=4920 or links!=20:
        raise ValueError("Requirement or ledger coverage differs")
    output=dict(schema="BKL046_KNOWLEDGE_RECONCILIATION_CFA_MARS_TRANSFER_V1",sources=sources,scientificClosures=0,
        axes=axes,ownerCriteria=previous["ownerCriteria"],exactRequirementCount=4920,n11b=previous["acs"],
        cfa=dict(trainingCovarianceImprovedFolds=round(noise["models"]["trainingCovariance"][
                 "fractionOfFoldsWithLowerScaleErrorThanDiagonal"]*noise["measuredFolds"]),
                 measuredFolds=noise["measuredFolds"],integratedVsPointP90ErrorPct=flux["p90AbsoluteFluxErrorPercentagePoints"],
                 saturationMeasuredCases=sat["measured"],newlyMaskedCases=sat["newlyMaskedCases"],
                 saturationRecoveredMedian=sat["methods"]),
        mars=dict(historicalBootstrap=previous["mars"],liveReadback={k:r4[k] for k in (
            "observedUtc","reservation","pixInsightPid","recordHashes","hostLockExclusivelyOpened",
            "completedReleasePresent","registryWritten")},
            candidateTransportUsesNativePixInsight=loaded["spfcPipe"]["nativePixInsight"],
            differentialModelsObserved=loaded["mgcInputs"]["nativeModelsObserved"],
            differentialEvaluatorNativeExecutions=loaded["mgcEvaluator"]["nativeExecutions"]),
        delivery=dict(priorGitReadbackObjects=history["priorGitReadbackObjects"],residualObjects=history["residualObjects"],
                      verifiedLedgerLinks=links,v8ParentRecovered=loaded["oldLedger"]["predecessorFoundForV8"],
                      gitHubOnlyFullDeliveryVerified=history["gitHubOnlyFullDeliveryVerified"]))
    with (directory/"BKL-046-CONOSCENZA.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(output,out,ensure_ascii=False,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()

