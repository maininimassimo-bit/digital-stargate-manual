"""Read the installed F06 subject and separate bounded payloads from runtime disk use."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil


SUBJECT="3a8e3c275a9f63f0fbcda3f1952e90a6b3ccdd52ff916818edb814b871970fd3"
STAGE=Path("O:/BKL051-M51-F06-candidata-ingresso-operativo-20261204")
MATERIAL=Path("O:/BKL051-M51-F06-materiale-20261204/output")
PINS={
    "review-subject.json":SUBJECT,
    "launcher/graphical-evidence.cjs":"84e287457aca960b04eb3c0a2a852a12b4c49ae4e74875a345cc5ff2debbfd09",
    "launcher/original-parent-transport.cjs":"d1d4b6e35d3ac1ebf9345f8b89c06ede733b1c877b92964246946dd3eee2a425",
    "package/tools/scientific_transients/dark_batch_storage.py":"ac7f49d6f60df0db486b0dde038efb0519685d608d1bfc0773ccb85a64cf312a",
}


def pinned(relative,digest):
    raw=(STAGE/relative).read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"{relative}: installed source differs")
    return raw.decode("utf-8")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    source={path:pinned(path,digest) for path,digest in PINS.items()}
    text=source["launcher/graphical-evidence.cjs"]
    objects=re.search(r"const files={(.*?)};\s*const fileLimits={(.*?)};",text,re.S)
    groups=dict(re.findall(r"(\w+):\[([^\]]+)\]",objects[1]))
    limits={key:int(value) for key,value in re.findall(r"(\w+):(\d+)",objects[2])}
    sizes={group:sum(limits[k] for k in re.findall(r"'(\w+)'",body)+["request"])
           for group,body in groups.items()}
    if set(sizes)!={"capture","close"} or sum(sizes.values())!=35127296:
        raise ValueError("Unexpected graphical payload envelope")
    transport=source["launcher/original-parent-transport.cjs"]
    if not all(token in transport for token in ("fs.promises.appendFile",
                "append('parent-stdout.bin',data)", "append('parent-stderr.bin',data)")):
        raise ValueError("Transport journal structure differs")
    storage=source["package/tools/scientific_transients/dark_batch_storage.py"]
    if "nativeScratchAndUnboundedLogsCovered=False" not in storage:
        raise ValueError("Storage estimate scope differs")
    mib=1024**2
    events,slots=26,8
    protocol=(800+768+4+8)*1024
    estimate=2*(2*512*mib+(events+slots)*protocol)+80*mib+1024*mib
    if estimate!=3415130112:
        raise ValueError("Unexpected flat storage estimate")
    path=MATERIAL.resolve(strict=True)
    if path!=MATERIAL:
        raise ValueError("Candidate output path differs")
    usable=shutil.disk_usage(path).free
    bounded=estimate+sum(sizes.values())
    report=dict(schema="BKL051_F06_STORAGE_SCOPE_INSTALLED_SUBJECT_V1",subjectSha256=SUBJECT,
                installedSources=PINS,operationRef="05664aa9514d4debb235d72284e00693",
                freeBytesFromBoundOutput=usable,flatEstimateBytes=estimate,
                graphicalPayloadCapsBytes=sizes,graphicPayloadBytes=sum(sizes.values()),
                remainingAfterFlatEstimateAndGraphPayloadBytes=usable-bounded,
                graphicalManifestAllocationIncludedInPayloadCaps=False,
                transportLogsHaveTotalBoundInInspectedCode=False,nativePixInsightScratchMeasured=False,
                noWritesAtBoundOutput=True,noAdmissionsRequested=True)
    with args.out.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2)
        out.write("\n")
    print(json.dumps(report))


if __name__=="__main__":
    main()
