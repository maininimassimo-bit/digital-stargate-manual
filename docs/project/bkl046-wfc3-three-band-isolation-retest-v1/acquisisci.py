from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest,sha256
import json
from pathlib import Path
from runpy import run_path
import sys

EXTRA={
    "NGC-7318B-UVIS1":{"F438W":("iacr51o0q","iacr51nhq","iacr51oaq"),"F814W":("iacr51nzq","iacr51ngq","iacr51oeq")},
    "NGC-7318B-UVIS3":{"F438W":("iacr03xcq","iacr03x3q","iacr03xfq"),"F814W":("iacr03xbq","iacr03x2q","iacr03xjq")},
    "NGC-7318B-UVIS4":{"F438W":("iacr04b3q","iacr04asq","iacr04bbq"),"F814W":("iacr04b2q","iacr04arq","iacr04bfq")},
}
PINS={
    "repeatMeasurement":"9ac931e6b84045db62f9f9d320161e49e06544f7a8c3e2d9e351208eed476c98",
    "repeatReport":"220c634ad43f141ebd7a54f97e2588447e79050bc22742e3fe7203653d5f937e",
    "anchorMeasurement":"f3cc24ddb65cb634e0d4b76e7a0745e043185e0d30e420a956b318897a95e264",
    "anchorReport":"0cd48a479f89ba8d4cc657fae090972232d76da2488a24b90fc9d4eb59b73dd7",
    "standard":"4404d50a999f7d7c2e0e18c9496cacee734267d4b6e88dce7434abde4b270cbe",
}

def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def main():
    root,base,repeat=map(Path,sys.argv[1:])
    catalog=base/"catalogo.json"
    rows={x["obs_id"]:x for x in json.loads(catalog.read_bytes())["data"]}
    base_rec=base/"acquisizione.json"
    repeat_rec=repeat/"acquisizione.json"
    repeats_protocol=repeat/"protocollo.json"
    repeat_protocol=json.loads(repeats_protocol.read_bytes())
    assert set(EXTRA)==set(repeat_protocol["pairs"])
    observed={
        "repeatMeasurement":repeat/"analizza.py","repeatReport":repeat/"riscontro.json",
        "anchorMeasurement":base/"misura.py","anchorReport":base/"riscontro.json",
    }
    for name,path in observed.items():
        assert sha(path)==PINS[name],name
    fetch=run_path(str(repeat/"acquisisci.py"))["fetch"]
    dump=run_path(str(repeat/"acquisisci.py"))["dump"]
    spec=dict(schema="BKL046_WFC3_THREE_BAND_ISOLATION_REPEAT_V1",pairs={},maxDiagnosticSpanDays=0.16,
              originalThreeBandLimitDays=0.05,repeatParametersSha256=sha(repeats_protocol),
              repeatControlSha256=sha(repeat/"protocollo-controlli.json"),catalogSha256=sha(catalog),
              anchorAcquisitionSha256=sha(base_rec),existingRepeatAcquisitionSha256=sha(repeat_rec),pins=PINS,
              allowOnlyIfAllOriginalNeighborMaximaObservedBelowThresholdInBothRepeats=True,
              flaggedNeighborRemainsVeto=True,comparisonScope="Exploratory, permit a single continuation through the neighbor stage; all other photometric metrics and masks remain frozen.")
    to_fetch=[]
    for target, bands in sorted(EXTRA.items()):
        spec["pairs"][target]=dict(bands, F606W=repeat_protocol["pairs"][target])
        for band, obs_ids in spec["pairs"][target].items():
            duration={"F438W":1100,"F606W":450,"F814W":600}[band]
            for obs in obs_ids:
                row=rows[obs]
                assert (row["target_name"],row["filters"],row["t_exptime"],row["proposal_id"],row["dataRights"])==(
                    target,band,duration,"11502","PUBLIC")
            if band!="F606W":
                to_fetch.extend(obs_ids[1:])
    assert len(set(to_fetch))==12
    protocol_sha=dump(root/"protocollo.json",spec)
    (root/"source").mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        products=[]
        for n, record in enumerate(pool.map(lambda obs: fetch(root,obs),sorted(to_fetch)),1):
            products.append(record)
            print(f"{n}/12 repeat products pinned",flush=True)
    dump(root/"acquisizione.json",dict(protocolSha256=protocol_sha,records=products))
if __name__=="__main__":
    main()

