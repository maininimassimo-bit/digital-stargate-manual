import csv
from decimal import Decimal
from hashlib import file_digest,sha256
import gzip
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

sys.path.insert(0,sys.argv.pop(1))
import numpy as np
from astropy.io.votable import parse_single_table

SID="4458990005388621952"
HISTORICAL="16276ed6372b09cec3f600cb0a0f77359b95c47c6367b42d98e0dd09d4d345fd"
HISTORICAL_SAMPLE_ZIP="e189c2332c157891702c40c213dc7bc60ed73cb5e9f8fc6e37f6a4bac25a35b3"
HISTORICAL_SAMPLE_XML="16730c30c7a9d4bba6ec75792ac440abf1b02b55d707da18058cd6f44fc79675"
SAMPLE="XpSampledMeanSpectrum_506183-507173.csv.gz"
PINS={
    SAMPLE:"baaeb66ebeb2286e4efdb2f5566df5bd46235a149b494ce8c02189b6bc5d5455",
    "XPmergeXPsample.zip":"d5e9ab601f70bdfb5e1669c4d544cd16458fe65981ea2fd87c36c043a8eb32f3",
    "termini-esdc.html":"e42e36f4fe18ca4827f04fe2b20b324e6ff09af755190dcf08d3e7d4f8fe9bcf",
}


def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def seal(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"Reproduction differs: {path}")
    else:
        with path.open("xb") as f:
            f.write(raw)


def main():
    base,capsule=map(Path,sys.argv[1:])
    for name,pin in PINS.items():
        if sha(base/name)!=pin:
            raise ValueError(f"ESA response changed: {name}")
    if sha(capsule)!=HISTORICAL:
        raise ValueError("Historical capsule changed")
    partitions=json.loads((base/"partizioni.json").read_bytes())
    if (partitions["sourceId"]!=SID or partitions["healpix8"]!=int(SID)>>43
            or not 506183<=partitions["healpix8"]<=507173
            or not partitions["files"]["xp_sampled_mean_spectrum"]["key"].endswith("/"+SAMPLE)
            or (base/SAMPLE).stat().st_size!=partitions["files"]["xp_sampled_mean_spectrum"]["bytes"]):
        raise ValueError("ESA partition identity changed")
    with ZipFile(capsule) as original:
        with ZipFile(BytesIO(original.read("objects/Prove-GaiaXPy-campionamento-reale-v3.zip"))) as experiment:
            product=experiment.read(f"real/Source-ESA-XP_SAMPLED-{SID}-v1.zip")
    if sha256(product).hexdigest()!=HISTORICAL_SAMPLE_ZIP:
        raise ValueError("Original product wrapper differs")
    with ZipFile(BytesIO(product)) as z:
        expected_name=f"XP_SAMPLED_Gaia_DR3_{SID}.xml"
        if z.namelist()!=[expected_name]:
            raise ValueError("Unexpected DataLink member")
        xml=z.read(expected_name)
    if sha256(xml).hexdigest()!=HISTORICAL_SAMPLE_XML:
        raise ValueError("Original DataLink XML differs")
    voc=parse_single_table(BytesIO(xml))
    expected=voc.to_table(use_names_over_ids=True)
    with ZipFile(base/"XPmergeXPsample.zip") as aux:
        member="XpMerge_v375wiv142r.csv"
        grid_file=aux.read(member)
        doc=aux.read("README.txt")
    rows=list(csv.reader(grid_file.decode("ascii").splitlines()))
    if rows[0][1]!="343" or len(rows[1])!=343:
        raise ValueError("Unexpected ESA wavelength grid")
    wave=[Decimal(v) for v in rows[1]]
    if wave!=[Decimal(336+2*i) for i in range(343)]:
        raise ValueError("ESA grid differs from declared wavelength series")
    if not np.array_equal(np.asarray(expected["wavelength"]),np.array(wave,dtype=expected["wavelength"].dtype)):
        raise ValueError("Historical XML grid differs from ESA XpMerge")
    with gzip.open(base/SAMPLE,"rt",encoding="utf-8",newline="") as f:
        table=csv.DictReader(line for line in f if not line.startswith("#"))
        if table.fieldnames!=["source_id","solution_id","ra","dec","flux","flux_error"]:
            raise ValueError("Unexpected ESA bulk columns")
        count=0
        selected=[]
        for row in table:
            count+=1
            if row["source_id"]==SID:
                selected.append(row)
    if len(selected)!=1:
        raise ValueError("Source is not unique in official partition")
    target=selected[0]
    comparisons={}
    for name in ("flux","flux_error"):
        ref=np.asarray(expected[name])
        candidate=np.asarray(json.loads(target[name]),dtype=ref.dtype)
        if candidate.shape!=ref.shape or ref.size!=343:
            raise ValueError(f"Unexpected spectral sample count: {name}")
        comparisons[name]=dict(samples=ref.size,exactAtHistoricalDtype=bool(np.array_equal(ref,candidate)),
            dtype=str(ref.dtype),maxAbsDifference=float(np.max(np.abs(candidate.astype(float)-ref.astype(float)))))
    terms=(base/"termini-esdc.html").read_text(encoding="utf-8")
    required=("Prior to any commercial use","proper acknowledgment","Gaia DPAC")
    if not all(value in terms for value in required):
        raise ValueError("ESA policy evidence changed")
    report=dict(schema="BKL046_V571_ESA_BULK_SAMPLED_GRID_READBACK_V1",
        sourceId=SID,healpix8=partitions["healpix8"],knownHistoricalCapsuleSha256=HISTORICAL,
        originalSampleWrapperSha256=HISTORICAL_SAMPLE_ZIP,originalSampleXmlSha256=HISTORICAL_SAMPLE_XML,
        bulkPartition=dict(partitions["files"]["xp_sampled_mean_spectrum"],
                           sha256=PINS[SAMPLE],rows=count,sourceOccurrences=1),
        wavelength=dict(samples=343,minNm=336,maxNm=1020,stepNm=2,exactMatchWithHistoricalXml=True,
                        officialAuxTable=member,auxArchiveSha256=PINS["XPmergeXPsample.zip"],
                        memberSha256=sha256(grid_file).hexdigest(),auxDocumentationSha256=sha256(doc).hexdigest(),
                        source="https://www.cosmos.esa.int/web/gaia/dr3-xpmergexpsampling"),
        fieldComparison=comparisons,
        terms=dict(verifiedPageSha256=PINS["termini-esdc.html"],
              source="https://www.cosmos.esa.int/web/esdc/terms-and-conditions",
              creditRequired=True,commercialUseRequiresContactForAuthorization=True,
              scopeDecisionForMixedCorpusPresent=False),
        scope="ESA bulk numerical and auxiliary grid readback. This does not read a new DataLink ZIP.",
        fullCapsuleRemoteReadback=False,nativeExecutions=0,scientificClosures=0)
    seal(base/"riscontro.json",report)
    print(json.dumps(dict(rows=count,comparisons=comparisons,wavelength=report["wavelength"])))


if __name__=="__main__":
    main()
