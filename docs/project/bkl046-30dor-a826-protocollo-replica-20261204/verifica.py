"""Bind the 11 historical MUSE recipe invocations to archived inputs and produced files."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

root, output = map(Path,sys.argv[1:])
log_sha="c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39"
log_path="BKL046-30Dor-A826-origine-e-archivio-20261204/pipeline-A826.log"
cal_dir="BKL046-30Dor-A826-tabelle-effettive-ESO-20261204"
geo_dir="BKL046-30Dor-A826-mappa-calibrazioni-20261204"
big_dir="BKL046-30Dor-A826-master-integrali-20261204"

def pinned(name, digest):
    data=(root/name).read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError(f"Digest mismatch: {name}")
    return data

def streamed(name):
    h=sha256()
    with (root/name).open("rb") as stream:
        for block in iter(lambda:stream.read(8*1024*1024),b""):
            h.update(block)
    return h.hexdigest(),(root/name).stat().st_size

log=pinned(log_path,log_sha).decode()
cal=json.loads(pinned(f"{cal_dir}/riscontro-calibrazioni.json",
                      "b049e64409a36bcbed5cdf27ad536b4b9d192d96066aa06354eaa02abc820499"))
raw=json.loads(pinned("BKL046-30Dor-A826-OH-cielo-lampada-scienza-20261204/sintesi-verificata.json",
                      "ae2eeaa78a99ce6e0f09981d59b7ddb06e335f6df3063afcbcc75603febb98bf"))
assets={}
def bind(key,name,digest,status="ARCHIVED",size=None):
    if key in assets:
        raise ValueError(f"Duplicate input: {key}")
    actual,bytes_read=streamed(name)
    if actual!=digest or size is not None and bytes_read!=size:
        raise ValueError(f"Bad archive object: {name}")
    assets[key]=dict(path=name,sha256=actual,bytes=bytes_read,status=status)

for item in raw["inputExposures"]:
    parent=("BKL046-30Dor-A826-grezzi-IFU24-20261204" if item["label"].startswith("science") else
            "BKL046-30Dor-A826-grezzi-cielo-illuminazione-20261204")
    bind(
         re.sub(r"T(\d\d)-(\d\d)-(\d\d)",r"T\1:\2:\3",item["file"].removesuffix(".fz")),
         f'{parent}/{item["file"]}',item["sha256"])
for item in cal["candidateFiles"]:
    if item["fullArtifact"]:
        bind(item["originalName"],f'{cal_dir}/{item["archivedFile"]}',item["sha256"],size=item["verifiedBytes"])

for kind,arch,digest in (
        ("bias","M.MUSE.2016-05-23T11-44-21.763.fits","417cb290a7a9e8d5436ed3807f294787e934944dfd4f5db5c8bc6638311724c5"),
        ("flat","M.MUSE.2016-05-23T11-56-14.856.fits","b70b5301208ab5270618bc7fce91c6f14ecd51d1027785ad53a1d7a928d2d913")):
    row,=json.loads(pinned(f"{big_dir}/riscontro-{kind}.json",digest))["records"]
    bind(row["originalName"],f"{big_dir}/{arch}",row["sha256"],size=row["bytes"])
geometry=(
    ("MU_GASW_140731A_astrom_wcs_wfm.fits","ASTROMETRY_WCS","06ee9929cbbbb6449730e86edea43253dbdb27488637dff46c3d47c5f543f405"),
    ("MU_GEOT_140729A_geometry_table_wfm.fits","GEOMETRY_TABLE","87c6ed737421285c28f41573af5cc9344e9d797b8eb75b337ae6c2185300ff6c"),
    ("MU_PFTT_140818A_WFM-NOAO-E_Clear_SCI1.0.fits","TRACE_TABLE","6af015d0f238c83cccb0ac8856580d0904f912d369d42b742f570137406d919f"),
    ("MU_PWCT_140818A_WFM-NOAO-E_Clear_SCI1.0.fits","WAVECAL_TABLE","6974a376ee0688bcf9a6b180020906e07434b0912faddf8ee266860e2541fd1c"),
)
for original,category,digest in geometry:
    bind(original,f"{geo_dir}/{category}-calselector.fits",digest)
bind("MU_GLSP_141201A_lsf_profile_slow_wfm-e.fits",
     f"{big_dir}/LSF-WFM-E-kit-1.0.fits",
     "de485d67f8b4ea4c7aca650854b3f819513b049ed93f166f8db1a3e364e57b11",
     "HISTORICAL_CANDIDATE")

stages={}
for line in log.splitlines():
    match=re.match(r"^\[(MUSE\.[^]]+)\.rblog\]\s+(.*)",line)
    if not match:
        continue
    stage,text=match.groups()
    if "SOF_CONTENT" in text:
        m=re.fullmatch(r"SOF_CONTENT(?:\\t|\s)+(\S+?)(?:\\t|\s)+(\w+)\s+(RAW|CALIB)\s*",text)
        if not m:
            raise ValueError(f"Unparsed SOF entry: {text}")
        historical,tag,kind=m.groups()
        stages.setdefault(stage,dict(sof=[],outputs=[]))["sof"].append(
            dict(historical=historical,role=tag,kind=kind))
    invocation = re.search(r"(?:^| )esorex --time (.+)$",text)
    if invocation:
        if "--check-sof-exist" not in invocation[1]:
            raise ValueError(f"Unparsed EsoRex command: {text}")
        stage_cmd=invocation[1].split("--check-sof-exist",1)[1].split()
        if stage_cmd[-1]!="sof" or "recipe" in stages[stage]:
            raise ValueError("Unexpected recipe invocation")
        stages[stage].update(recipe=stage_cmd[0],args=stage_cmd[1:-1])
    product=re.search(r"Created product ([^ ]+\.fits) \(in place\)",text)
    if product and stage in stages:
        stages[stage]["outputs"].append(product[1])

sky="MUSE.2014-08-19T08:39:12.569"
if len(stages)!=11 or sum(len(s["sof"]) for s in stages.values())!=238:
    raise ValueError("Stage or SOF count differs")
expected_recipes = Counter({"muse_scibasic":5, "muse_create_sky":1,
                            "muse_scipost":4, "muse_exp_combine":1})
if Counter(item.get("recipe") for item in stages.values()) != expected_recipes:
    raise ValueError("Missing or unexpected recipe invocations")
def resolve_generated(name,role):
    if role in ("PIXTABLE_OBJECT","PIXTABLE_SKY"):
        m=re.fullmatch(r"r\.(MUSE\..+)_0001-(\d\d)\.fits",name)
        if m and 1<=int(m[2])<=24:
            return m[1],f"{role}_0001-{m[2]}.fits"
    if role in ("SKY_LINES","SKY_CONTINUUM") and name==f"r.{sky}_sky_000{1 if role=='SKY_LINES' else 2}.fits":
        return f"{sky}_sky",f"{role}.fits"
    if role=="PIXTABLE_REDUCED" and name.startswith("r.") and name.endswith("_pst_0002.fits"):
        return name[2:].removesuffix("_0002.fits"),"PIXTABLE_REDUCED_0001.fits"
    raise ValueError(f"Unbound product {role}: {name}")

done=set()
uses=Counter()
for stage,item in stages.items():
    if len(set(item["outputs"]))!=len(item["outputs"]):
        raise ValueError("Ambiguous recipe output")
    for entry in item["sof"]:
        name=entry["historical"].split("/")[-1]
        if name in assets:
            entry["asset"]=name
            uses[assets[name]["status"]]+=1
        else:
            parent,leaf=resolve_generated(name,entry["role"])
            if parent not in done or leaf not in stages[parent]["outputs"]:
                raise ValueError(f"Missing earlier producer for {name}: {parent} / {leaf}")
            entry.update(producer=parent,product=leaf)
            uses["GENERATED"]+=1
    done.add(stage)
if len(assets)!=20 or len([a for a in assets.values() if a["status"]=="HISTORICAL_CANDIDATE"])!=1:
    raise ValueError("Unexpected archive availability")

report=dict(schema="BKL046_A826_REDUCTION_INPUT_GRAPH_V2",historicalLogSha256=log_sha,
            historicalPipeline="1.6.1",historicalEsorex="3.12.3",
            archiveInputs=assets,edgeClasses=dict(uses),orderedStages=[dict(id=k,**v) for k,v in stages.items()],
            exactSkyLsfVerified=False,historicalRuntimeVerified=False,recipeExecuted=False,
            note="Producer links follow observed runtime names and historical SOF filenames. The sky LSF is a separately labelled substitute candidate.")
with output.open("x",encoding="utf-8",newline="\n") as file:
    file.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")


