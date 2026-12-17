"""Run the frozen inference budget with deterministic comparisons added to each datum."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


HERE=Path(__file__).resolve().parent
BASE=HERE.parent/"BKL046-IA-Regole-Ripetibilita-20261209"
RUNNER_PIN="7635e8b65f86bb0a3f57dabc37c3ceede210980b01719b103df7602babbac73c"
PLAN_PIN="5666b851fef43b0596c3944784efd3318e093ecdf75f5360d8f3d5e0188ad3a6"


def short_status(row):
    value=row["value"]
    return "MISSING" if value is None else ("BELOW_MINIMUM" if value<row["minimum"] else "AT_OR_ABOVE_MINIMUM")


def load():
    runner=BASE/"esegui.py"
    if sha256(runner.read_bytes()).hexdigest()!=RUNNER_PIN or sha256((BASE/"piano.json").read_bytes()).hexdigest()!=PLAN_PIN:
        raise ValueError("Frozen plan or inference runner differs")
    api=runpy.run_path(str(runner))
    original=api["prompt"]

    def rendered(unit,layout):
        text=original(unit,layout)
        prefix, body = text.split("<|im_start|>user\n",1)
        evidence, tail=body.split("<|im_end|>",1)
        rows=unit["fields"] if layout=="sentences" else list(reversed(unit["fields"]))
        lines=evidence.splitlines()
        if len(lines)!=len(rows):
            raise ValueError("Unexpected frozen prompt grammar")
        annotated=[f"{line} [computed comparison: {short_status(row)}]" for line,row in zip(lines,rows,strict=True)]
        return prefix+"<|im_start|>user\n"+"\n".join(annotated)+"\n<|im_end|>"+tail
    return api,rendered


def main(output):
    api,rendered=load()
    api["main"].__globals__["prompt"]=rendered
    api["main"](output)
    scope=dict(schema="BKL046_LOCAL_RULE_ANNOTATED_VARIANT_V1",basePlanSha256=PLAN_PIN,baseRunnerSha256=RUNNER_PIN,
               annotationsOnly=True,oracleRead=False,seedAndInferenceSettingsUnchanged=True)
    (output/"annotazioni.json").write_text(json.dumps(scope,sort_keys=True)+"\n",encoding="utf-8")


if __name__=="__main__":
    main(Path(sys.argv[1]))
