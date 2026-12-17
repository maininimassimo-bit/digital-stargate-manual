"""Reconcile the WFI measured-gain and detector-mask evidence into knowledge v71."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "d22e9be110fcafa19241ef57f86419a8acbad497"
DOC = "docs/project/"
MATRIX = DOC+"bkl046-matrice-chiusura-riscontri-v32-20261206/matrice.json"
PRIOR = "docs/dsg-conoscenza-bkl046-bkl051-v70-20261206/conoscenza.json"
SOURCES = {
    "gain": (DOC+"bkl046-ngc1850-wfi-guadagno-calibrazioni-20261206/riscontro-conferma.json",
             "d4e76e5c2d0b145f4e1b0f703311c48ff8d74420fbfbd837bd3337cfa1446113"),
    "sensitivity": (DOC+"bkl046-ngc1850-wfi-guadagno-calibrazioni-20261206/riscontro-iniezioni.json",
                    "16d8ef07b50ddb4fe754100757857a6c9b716c756513cc0e4c406d4593dc8e8d"),
    "mask": (DOC+"bkl046-ngc1850-wfi-clip-iniezioni-20261206/riscontro-finale.json",
             "366e6394d7221cbd87f6103c5f3757c6c98371c112f16161e2d2cfbae0871949"),
}


def pin(path, raw):
    blob = hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
    return dict(path=path, gitBlob=blob, length=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def remote(path, digest):
    item = json.loads(subprocess.check_output(
        ["gh", "api", f"repos/{REPO}/contents/{path}?ref={HEAD}"], timeout=25))
    raw = base64.b64decode(item["content"])
    record = pin(path, raw)
    if (item["path"], item["size"], item["sha"], record["sha256"]) != (
            path, record["length"], record["gitBlob"], digest):
        raise ValueError(f"{path}: remote fingerprint differs")
    return record, json.loads(raw)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode()


def main(directory):
    previous, knowledge = remote(PRIOR, "a9bae861063fdf65f7ea8cd2d8355338446b8b9640974d22d00dacb453bdeee9")
    matrix_pin, matrix = remote(knowledge["annexedClosureMatrix"]["path"],
                                "17f88bc93124a63673c8362a7dd054793ec2dc0e8bd5885506b0cef421cc3ce5")
    assert matrix_pin == knowledge["annexedClosureMatrix"]
    assert matrix["schema"] == "BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V31"
    assert (len(matrix["families"]), len(matrix["openAxes"]), len(matrix["openOwnerCriteria"]),
            matrix["criteriaPromoted"], matrix["scientificClosures"]) == (7,25,19,0,0)
    assert all(axis["open"] for axis in matrix["openAxes"])
    assert knowledge["establishedScientificClosuresByTheseRecords"] == 0
    assert not knowledge["BKL051"]["canonicalAdmission"]
    data = {key:remote(*source) for key,source in SOURCES.items()}
    at = {key:pair[0] for key,pair in data.items()}
    gain, sensitivity, mask = [data[k][1] for k in ("gain","sensitivity","mask")]
    assert sensitivity["calibrationReportSha256"] == at["gain"]["sha256"]
    assert mask["archivedInputPins"]["riscontro-iniezioni.json"] == at["sensitivity"]["sha256"]
    expected_pairs = [(25,1),(25,4),(26,1),(26,4)]
    gains = []
    for night,chip in expected_pairs:
        records = [row for row in gain["results"]
                   if row["night"] == f"night{night}" and row["chip"] == chip and row["usableTiles"]]
        medians = [row["gainQuartilesElectronPerADU"][1] for row in records]
        assert len(medians)==2 and all(1.88<g<1.91 for g in medians)
        gains.append(dict(nightSeptember2002=night,chip=chip,pairMediansElectronPerADU=medians))
    assert mask["includedPixelsByPose"] == [1519]*4 and mask["maskedPixelsByPose"] == [0]*4
    assert len(mask["scenarios"]) == 270 and {"2048","4096","8192","16384","32768"} == set(mask["summary"])
    assert all(row["scenarios"]==54 for row in mask["summary"].values())
    assert [mask["summary"][str(k)]["atLeast95"] for k in (2048,4096,8192,16384,32768)] == [0,3,24,54,54]
    assert not mask["physicalNonlinearityQualified"] and not mask["independentSpectrumQualified"]
    assert sensitivity["excludesCalibrationOfAbsoluteFlux"] and not sensitivity["independentSpectrumQualified"]
    assert -291 < mask["summary"]["16384"]["worstCombinedFailureLogBound"] < -290

    history = [row for row in matrix["evidenceByAxis"] if row["axis"]=="NOISE_FLUX/2"]
    assert history and "Calibrare il guadagno" in history[-1]["remaining"]
    matrix["evidenceByAxis"].append(dict(
        axis="NOISE_FLUX/2", reviewedEvidence=list(at.values()),
        measuredDomain="Quattro pose WFI di NGC 1850, sorgente 617, due coppie di flat utilizzabili per ogni combinazione notte/chip testata e maschera locale della sorgente.",
        supported="Guadagni dai flat contemporanei e verifica condizionale del taglio software. A 16.384 ADU tutti i 54 scenari superano il requisito condizionale del 95%.",
        remaining="Qualificare linearità, risposta assoluta, dipendenza dal fondo e recupero su dati indipendenti.",
        reviewScope="Riconciliazione delle misure riprodotte e degli hash. Nessuna approvazione scientifica del criterio."
    ))
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V32",
                  previousClosureMatrix=matrix_pin,githubReadBackTip=HEAD,
                  latestKnowledgeReconciliation=previous)
    mbytes = encode(matrix)
    knowledge["annexedClosureMatrix"] = pin(MATRIX,mbytes)
    knowledge["BKL046"]["ngc1850WfiMeasuredGainAndMaskCut"] = dict(
        evidence=list(at.values()), gains=gains, fixedTargetThresholdAndBackground=True,
        maskCutADU=mask["maskCutAdU"], conditionalRecovery=mask["summary"],
        physicalNonlinearityQualified=False, absoluteFluxQualified=False,
        independentTargetSpectrumQualified=False)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V71",inputHeadCommit=HEAD,
                     evidence=[knowledge["annexedClosureMatrix"],previous,*at.values()])
    directory.mkdir()
    for name,raw in (("matrice.json",mbytes),("conoscenza.json",encode(knowledge))):
        with (directory/name).open("xb") as f:
            f.write(raw)
        print(name,hashlib.sha256(raw).hexdigest(),flush=True)


if __name__=="__main__":
    main(Path(sys.argv[1]))
