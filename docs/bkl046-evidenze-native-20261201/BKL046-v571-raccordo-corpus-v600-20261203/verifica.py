from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


PINS={
    "piano-completo.json":"cb30745073d1a69003e41b78da1948ef3093508b9a7ed5f97d3cf01b2827e90a",
    "indice.json":"337de0761a1e104da130c1bdef0300b5855789e32e3e745a240fe9cb0091d090",
    "inventario-trasporto.json":"48262824c9472647d47218c77e0fccc579ce04a9436e8219be42623bbf8b31e6",
    "capsuleReceipt":"84bc996369006169a53ce6fcdefcbe471435e82694aa03aafcd03f9829b625e6",
    "publisherReceipt":"40e7de3d1f24fe39e3b44f5db3e3c8bfbd276beb0a2ce7fffe7590f3998fac39",
    "publisherArchive":"d3b9fcd16232ad0fd3b03a987b3e691c46d1ba18da477cbacc9d0832c6f1dd53",
}
NAME="BKL046-v571-residui-consegna-locale.zip"


def check(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    raw=Path(path).read_bytes()
    check(digest(raw)==pin,f"Frozen source differs: {Path(path).name}")
    return raw


def hash_file(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def json_bytes(data):
    return (json.dumps(data,ensure_ascii=True,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def zip_member(name):
    meta=ZipInfo(name,date_time=(2026,12,3,0,0,0))
    meta.compress_type=ZIP_DEFLATED
    return meta


def main():
    directory,physical,archive,codex=map(Path,sys.argv[1:])
    corpus=physical/"BKL046-consegna-ripristino-logico-v1"
    metadata=corpus/"metadati-custodia"
    plan,index,transport=(json.loads(read(metadata/name,PINS[name]))
                          for name in ("piano-completo.json","indice.json","inventario-trasporto.json"))
    check(transport["planSha256"]==index["fullPlanSha256"]==PINS["piano-completo.json"]
          and transport["indexSha256"]==PINS["indice.json"],"Transport metadata differs")
    v571=json.loads(read(physical/"BKL046-v571-verifica-integrata-v1"/"rilettura-H.json",PINS["capsuleReceipt"]))
    terminal=json.loads(read(physical/"BKL046-v571-ricevuta-publisher-v1"/"riscontro.json",PINS["publisherReceipt"]))
    objects=defaultdict(list)
    for name,row in v571["verifiedMembers"].items():
        objects[row["sha256"]].append(("publicationCapsule",name,row["bytes"]))
    for name,pin in terminal["evidenceSha256"].items():
        objects[pin].append(("publisherReceiptSupplement",name,None))
    present={pin for pin in objects if pin in plan["contents"]}
    missing=set(objects)-present
    check(len(objects)==35 and len(present)==29 and len(missing)==6,"Historical reconciliation scope differs")

    by_job=defaultdict(set)
    for job in plan["jobs"]:
        intersection=present.intersection(job["items"])
        if intersection:
            check(job["kind"]=="zip","Unexpected split carrier for historical target")
            by_job[job["id"]].update(intersection)
    check(sum(map(len,by_job.values()))==29 and set.union(*by_job.values())==present,"Corpus membership differs")
    assets={record["name"]:record for record in transport["assets"]}
    transport_jobs={row["job"]:row for row in transport["jobs"]}
    index_jobs={row["job"]:row for row in index["carriers"]}

    def carrier(item):
        job,hashes=item
        asset_name,=transport_jobs[job]["assetOrder"]
        filemeta,=index_jobs[job]["files"]
        asset=assets[asset_name]
        check(asset["bytes"]==filemeta["bytes"] and asset["sha256"]==filemeta["sha256"]
              and Path(asset_name).name==asset_name,"Carrier binding mismatch")
        path=corpus/"release-assets"/asset_name
        before=path.stat()
        check(before.st_size==asset["bytes"] and hash_file(path)==asset["sha256"],"Carrier file changed")
        verified={}
        with ZipFile(path) as box:
            for pin in sorted(hashes):
                name="objects/"+pin
                size=plan["contents"][pin]["bytes"]
                check(sum(info.filename==name for info in box.infolist())==1 and box.getinfo(name).file_size==size,
                      "Carrier object inventory differs")
                for _,_,expected in objects[pin]:
                    check(expected is None or expected==size,"Known v571 object size differs")
                with box.open(name) as stream:
                    check(file_digest(stream,"sha256").hexdigest()==pin,"Corpus object bytes differ")
                verified[pin]=size
        after=path.stat()
        check((before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns),"Carrier read drift")
        return job,asset,verified

    verified={}
    proof=[]
    with ThreadPoolExecutor(max_workers=2) as pool:
        for job,asset,found in pool.map(carrier,sorted(by_job.items())):
            verified.update(found)
            proof.append(dict(job=job,assetSha256=asset["sha256"],assetBytes=asset["bytes"],objects=len(found)))
    check(set(verified)==present,"Targeted corpus readback incomplete")

    caps=physical/"BKL046-v571-local-capsule-v1"/"BKL046-v571-v1146-capsula-locale.zip"
    supplement=archive/"BKL046-v571-ricevuta-publisher-v1.zip"
    check(hash_file(caps)==v571["zipSha256"] and hash_file(supplement)==PINS["publisherArchive"],
          "Source capsule or original receipt supplement differs")
    recovered={}
    with ZipFile(caps) as publication,ZipFile(supplement) as process:
        launch=json.loads(process.read("fonti/work/Lancio-publisher-v571-v1.json"))
        for pin in sorted(missing):
            catalogue,source,size=objects[pin][0]
            if catalogue=="publicationCapsule":
                blob=publication.read(source)
            elif source.endswith(".ps1"):
                from pathlib import PureWindowsPath
                wrapper=PureWindowsPath(launch["wrapper"])
                check(wrapper.parts[1].casefold()=="codex" and wrapper.name==Path(source).name and
                      all(part not in ("..",".","") for part in wrapper.parts[2:]),"Unexpected anchored wrapper")
                original=codex.joinpath(*wrapper.parts[2:]).resolve(strict=True)
                check(original.is_relative_to(codex.resolve(strict=True)),"Wrapper outside physical archive")
                blob=read(original,pin)
            else:
                blob=process.read("fonti/"+source)
            check(digest(blob)==pin and (size is None or size==len(blob)),"Missing v571 member differs")
            recovered[pin]=blob

    manifest=dict(schema="BKL046_V571_CORPUS_RESIDUALS_V1",pins=PINS,
        objects=[dict(sha256=pin,bytes=len(raw),member="objects/"+pin,
                      aliases=[list(pair[:2]) for pair in objects[pin]]) for pin,raw in sorted(recovered.items())])
    path=directory/NAME
    with ZipFile(path,"x") as box:
        box.writestr(zip_member("manifest.json"),json_bytes(manifest))
        for pin,raw in sorted(recovered.items()):
            box.writestr(zip_member("objects/"+pin),raw)
    with ZipFile(path) as box:
        check(box.namelist()==["manifest.json",*("objects/"+pin for pin in sorted(missing))]
              and box.read("manifest.json")==json_bytes(manifest),"Supplement member set differs")
        check(all(box.read("objects/"+pin)==raw for pin,raw in recovered.items()),"Supplement bytes differ")
    report=dict(schema="BKL046_V571_V600_TARGETED_READBACK_V1",totalDistinctObjects=len(objects),
                exactCorpusObjects=len(verified),exactSupplementObjects=len(recovered),
                corpusCarrierReadback=proof,sourceCapsuleSha256=v571["zipSha256"],
                supplement=dict(name=NAME,sha256=hash_file(path),bytes=path.stat().st_size),supplementObjects=[
                    dict(sha256=pin,bytes=len(raw)) for pin,raw in sorted(recovered.items())],
                v1146JsonSize=verified[v571["knowledgeSha256"]],v1146JsonSha256=v571["knowledgeSha256"],
                publisherInvoked=False,remoteUpload=False,scientificClosures=0)
    with (directory/"riscontro.json").open("xb") as out:
        out.write(json_bytes(report))


if __name__=="__main__":
    main()


