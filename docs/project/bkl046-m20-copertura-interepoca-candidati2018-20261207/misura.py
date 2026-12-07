"""Inspect a distinct 2018 night at the frozen M20 inter-epoch target coordinates."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


BASE="BKL046-M20-Copertura-Interepoca-Tetto-20261207"
REF="20180508431725"
SCIENCE="d4782b0fc9e227c781c9de55337dcc62c6bc17bdd3ffc950584a4352e44ca339"
MASK="51841ffbe255eb63a7c4ff22b6c88c3c9c064f0414ba69a03d237825d3b2d6a5"
METADATA="997b8e7bfee28f9d883aa6555855eaaa5c4861395e0890f71c978f27c126c383"


def pinned(path, digest):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Different input: {path}")
    return raw


def execute(program, *args):
    wrapper="import sys;src=sys.stdin.buffer.read();exec(compile(src,'<pinned test>','exec'),{'__name__':'__main__'})"
    run=subprocess.run([sys.executable,"-I","-S","-B","-c",wrapper,*map(str,args)],
                       input=program.encode(),capture_output=True,timeout=40,check=False)
    if run.returncode!=0:
        raise RuntimeError(run.stderr.decode("utf8",errors="replace"))
    return json.loads(run.stdout)


def main(root, folder):
    prior=root/BASE
    qualified=pinned(prior/"qualifica-2019.py",
        "dec1ae16506e280c43b088611f7f63d53616055fe71b92f71733a05e9bc119c2").decode("utf8")
    swaps={
        "20190828201470":REF,
        "79d8bb71b1ef088f9039224037ce1473a2c5afa90552cb4c3aa6b7e4c2be7e8c":SCIENCE,
        "9f298b6ddc3c60ebf3dbf3714a4800d22437c3835d9d7f9ee1dbd2a7122c8a6b":MASK,
        "metadati-2019.csv":"metadati-2018.csv",
        "a5e6e83b93853b10cd0814db1711d36102524f3c247aff71a78cc3cff2ff2c39":METADATA,
        "/2019/0828/201470/":"/2018/0508/431725/",
    }
    for old,new in swaps.items():
        if old not in qualified:
            raise ValueError("Unexpected qualification interface")
        qualified=qualified.replace(old,new)
    report=execute(qualified,root,folder)
    if not report["eligibleNominalFourArcsec"]:
        raise ValueError("FWHM exceeds nominal 4 arcsec")
    source=pinned(prior/"valuta-candidata.py",
        "cfa8f461e5d265ec6a7cbf83581246fed02a1de2de634cb60c08dcafe2a6d6b5").decode("utf8")
    # Keep the original sampler and coverage check, rebinding only the inputs.
    source=source.replace('folder/"riscontro.json"','root/"'+BASE+'/riscontro.json"')
    source=source.replace('report=json.loads(pinned(folder/"qualifica-2019.json",\n'
        '        "339cc961a2f56ad19161f827c8620c1f6f4e9114dc707e36304186b25aaf6da0"))',
        'report='+repr(report))
    source=source.replace('["0+1"]','["1+0"]')
    if 'qualifica-2019.json' in source or '["0+1"]' in source:
        raise ValueError("Unexpected coverage interface")
    visit=execute(source,root,folder)
    later=json.loads(pinned(prior/"valuta-candidata.json",
        "50426f2487714d634591a88c2655fdb63fad82ee04878a6a98a3f2b90b1b69bf"))
    left={tuple(row["pixel"]) for row in visit["pixels"] if row["gained"]}
    right={tuple(row["pixel"]) for row in later["pixels"] if row["gained"]}
    if visit["baselineShassaPixels"]!=later["baselineShassaPixels"] or visit["targetPixels"]!=22:
        raise ValueError("Different support baseline")
    lower=visit["baselineShassaPixels"]+len(left|right)
    return dict(schema="BKL046_M20_2018_DISTINCT_NIGHT_TARGET_V1", qualification=report,visit=visit,
                previous2019Ref=later["ref"], lowerBoundShassaPixelsWithBoth=lower,
                overlapPixels=sorted(left&right),thresholdMetOnLowerBound=lower>=250,
                exhaustiveMultiVisitCoverage=False, photometricComparisonRun=False,
                scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    print(json.dumps(main(*(Path(arg) for arg in sys.argv[1:])),indent=2,sort_keys=True))