"""Reconcile multi-exposure SMP31 systematics and NGC 6888 archived masks."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1,sha256
import json
from pathlib import Path
import sys
from urllib.request import build_opener,ProxyHandler,Request

HEAD="70fac4c35c420db3dcf5c412d47553d51d8252b4"
RAW="https://raw.githubusercontent.com/maininimassimo-bit/digital-stargate-manual"
PROJECT="docs/project/"
MATRIX=PROJECT+"bkl046-matrice-chiusura-riscontri-v45-20261206/matrice.json"
INPUTS={
    "previous":("docs/dsg-conoscenza-bkl046-bkl051-v83-20261206/conoscenza.json","d9941754d85b57d2ed080d802a6c1fc58cfa2911bb42a195e2485eade3898913"),
    "matrix":(PROJECT+"bkl046-matrice-chiusura-riscontri-v44-20261206/matrice.json","bdcaf7da89994c26fd76cdea60e5edc35f5e923765fd80859646485cf3c51900"),
    "readback":(PROJECT+"bkl046-rilettura-dipendenze-v83-20261206/riscontro.json","fa3950239c7cda7a1502570e488fe08387a82dfad00bc94b5f55f7380b82ac56"),
}
MEASURES=(
    ("gaia","demcels-smp31-n6-gaia","4ec237f291e96caa1dade9d8d10224ab994ba21474c28799113efae984e68669"),
    ("psf","demcels-smp31-n6-psf","91e135e28c097836283a579788b4405fb3f76785a89e7938a2c4f7fbf034c753"),
    ("radial","demcels-smp31-n6-fondo-aperture","1c76562e9a1df1a699fcd526368cdf4766d4b0b750c07dc1b9d3bcc6f27f5eb3"),
    ("angular","demcels-smp31-n6-fondo-settori","e9b48e1ac950f37d386dc186153e63a3740344e816e9d08b821dccaeea7faac5"),
    ("dq","f656n-ngc6888-topologia-dq","958f4f856a0894dc248d1b3a4539279fa269c0ee2e6e41030eed60a4de7145ea"),
    ("sky","f656n-ngc6888-dq4096-cielo","1ad5f715e0d514d7f9096d5eca1d6e8d7d5c4e715e5c1a2ec6d13d4f52edfabf"),
)
for key,slug,digest in MEASURES:
    base=PROJECT+f"bkl046-{slug}-20261206/"
    INPUTS[key]=(base+"riscontro.json",digest)
    INPUTS[key+"Replica"]=(base+"replica.json",digest)


def pin(path, raw):
    return dict(path=path, gitBlob=sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest(),
                length=len(raw), sha256=sha256(raw).hexdigest())


def load(item):
    path, expected = item
    request = Request(f"{RAW}/{HEAD}/{path}", headers={"User-Agent": "DigitalStarGate-knowledge-v84"})
    with build_opener(ProxyHandler({})).open(request, timeout=20) as response:
        payload = response.read(4_194_305)
    info = pin(path, payload)
    if len(payload) > 4_194_304 or info["sha256"] != expected:
        raise ValueError(f"{path}: exact snapshot differs")
    return info, json.loads(payload)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode()


def axis(key, evidence, domain, observed, remaining):
    return dict(axis=key, reviewedEvidence=evidence, measuredDomain=domain, supported=observed,
                remaining=remaining, reviewScope="Riscontro riproducibile nel dominio dichiarato. Criterio ancora aperto.")



def main(directory):
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources=dict(zip(INPUTS,pool.map(load,INPUTS.values()),strict=True))
    pins={k:v[0] for k,v in sources.items()}
    content={k:v[1] for k,v in sources.items()}
    knowledge,matrix,readback=(content[k] for k in ("previous","matrix","readback"))
    assert knowledge["annexedClosureMatrix"]==pins["matrix"]
    assert matrix["schema"].endswith("_V44") and knowledge["schema"].endswith("_V83")
    assert [len(matrix[k]) for k in ("families","openAxes","openOwnerCriteria")]==[7,25,19]
    assert all(c["open"] for c in matrix["openAxes"])
    assert matrix["criteriaPromoted"]==matrix["scientificClosures"]==knowledge["establishedScientificClosuresByTheseRecords"]==0
    assert not knowledge["BKL051"]["canonicalAdmission"]
    assert readback["dependencies"]==readback["exactVerified"]==readback["publicSnapshotMatches"]==273
    for key,_,_ in MEASURES:
        assert content[key]==content[key+"Replica"]
        assert content[key]["scientificClosure"] is False
    gaia,psf,radial,angular,dq,sky=(content[key] for key,_,_ in MEASURES)
    assert gaia["matchedMirrorRows"]==130 and gaia["uniqueMatches"]["sources"]==24
    assert gaia["screenedSample"]["sources"]==9 and not gaia["neighborFluxInN662Quantified"]
    assert psf["pins"]["gaia"]==pins["gaia"]["sha256"] and not psf["physicalPsfEqualityProven"]
    assert radial["pins"]["riscontro.json"]==angular["pins"]["riscontro.json"]==pins["psf"]["sha256"]
    assert radial["originalPhotometricSummaryReproduced"] and angular["originalPhotometricSummaryReproduced"]
    assert len(psf["heldStarsOverlappingBrightnessTestExcludedFromHeldSummary"])==1
    assert not psf["absoluteLinearityQualified"] and not radial["detectorLinearityQualified"]
    radial_groups={ap:entry["cohorts"]["bright"] for ap,entry in radial["summary"].items()}
    radial_medians={ap:{name:r["median"] for name,r in entry["statistics"].items()} for ap,entry in radial_groups.items()}
    assert [radial_groups[ap]["statistics"]["5–7"]["n"] for ap in ("2.5","3.5")]==[23,21]
    assert [radial_groups[ap]["statistics"]["4–5.5"]["negative"] for ap in ("2.5","3.5")]==[14,19]
    assert psf["summary"]["2.5"]["bright"]["commonPsf"]["median"]==radial_medians["2.5"]["5–7"]
    angular_groups={ap:entry["groups"]["bright"] for ap,entry in angular["summary"].items()}
    assert [angular_groups[ap]["sameNegativeDirectionInAllSectors"] for ap in ("2.5","3.5")]==[23,21]
    angular_spans={ap:row["sectorSpanMedian"] for ap,row in angular_groups.items()}

    assert dq["inputFilesVerified"]==10 and dq["pairedDetectorPositions"]==84008960
    assert dq["previouslyCountedChipPairsReproduced"]==4 and not dq["astroDrizzleReplayCompleted"]
    assert sky["pins"]["topology"]==pins["dq"]["sha256"] and not sky["truthOfIndividualFlagsEstablished"]
    flags=dq["rows"]["ifiv01leq"]["byChip"]
    max_frac={chip:box["flcAll"]["connected"]["8"]["largestSizes"][0]/box["flcAll"]["pixels"]
              for chip,box in flags.items()}
    assert min(max_frac.values())>.70
    selected={row["chip"]:row["groups"]["largestShared4096Component"] for row in sky["results"]}
    both={chip:cell["twoVisits"]["n"] for chip,cell in selected.items()}
    corr={chip:cell["twoVisits"]["referencesComparedToEachOther"]["spearman"] for chip,cell in selected.items()}
    assert both=={"1":7761,"2":5002} and max(corr.values())<.09
    assert all(row["perExposure"]["ifiv02ifq"]["spearman"]>.59 for row in selected.values())

    def evidence(keys):
        return [pins[which] for key in keys for which in (key,key+"Replica")]

    axes={row["id"] for row in matrix["openAxes"]}
    assert {"SATURATION_BLEND/1","FILTER_COLOR/3"} <= axes
    matrix["evidenceByAxis"].extend([
        axis("SATURATION_BLEND/1",evidence(("gaia","psf","radial","angular")),
             "Ventiquattro controlli luminosi DeMCELS, due pose, amplificatore A di N6 e PSF gaussiana comune verificata nel modello.",
             "Con apertura 2,5″ e 23 sorgenti, il cambio di anello di fondo modifica la mediana da −3,79% a −0,74%. La mediana dell'escursione direzionale a raggio fissato è 1,60 punti percentuali.",
             "Validare il fondo con misure indipendenti e qualificare risposta fisica, contaminazione in N662 e popolazione del nucleo saturo."),
        axis("FILTER_COLOR/3",evidence(("dq","sky")),
             "Dieci prodotti FLT e FLC di cinque esposizioni NGC 6888 F656N, regione DQ condivisa nel cielo di due visite.",
             "La componente maggiore comprende il 71,9% e il 79,1% dei pixel FLC marcati nei due chip della posa problematica. I riferimenti coprono 7.761 e 5.002 punti ma la correlazione fra visite resta inferiore a 0,09.",
             "Rieseguire AstroDrizzle e qualificare gli effetti di allineamento, fondo e PSF. Il supporto disponibile non stabilisce la correttezza dei flag."),
    ])
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V45",
                  previousClosureMatrix=pins["matrix"], githubReadBackTip=HEAD, latestKnowledgeReconciliation=pins["previous"])
    matrix_bytes=encode(matrix)
    knowledge["annexedClosureMatrix"]=pin(MATRIX,matrix_bytes)
    k46=knowledge["BKL046"]
    k46["publicReadbackAnonymousV83"]=dict(evidence=pins["readback"],verifiedPins=273)
    k46["smp31N6PhotometricSystematics"]=dict(evidence=evidence(("gaia","psf","radial","angular")),
        sourcesGaia=24,gaiaScreened=9,commonPsfFwhmArcsec=psf["singleTargetFwhmArcsec"],
        radialAnnulusMedians=radial_medians,medianDirectionalSpans=angular_spans,
        sampleUsesSameTwoExposures=True,physicalDetectorLinearityQualified=False,scientificClosure=False)
    k46["ngc6888ArchivedDqTopologyAndSkyComparison"]=dict(evidence=evidence(("dq","sky")),
        pairedDetectorPositions=dq["pairedDetectorPositions"],largestFLCFractionByChip=max_frac,
        twoVisitReferenceSamples=both,referenceVisitRankCorrelation=corr,
        perPixelTruthEstablished=False,astroDrizzleReplayCompleted=False,scientificClosure=False)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V84",inputHeadCommit=HEAD,
                     evidence=[knowledge["annexedClosureMatrix"],*pins.values()])
    directory.mkdir()
    for name,payload in (("matrice.json",matrix_bytes),("conoscenza.json",encode(knowledge))):
        with (directory/name).open("xb") as file:
            file.write(payload)
        print(name,sha256(payload).hexdigest(),flush=True)


if __name__=="__main__":
    main(Path(sys.argv[1]))
